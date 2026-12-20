#!/usr/bin/env python3
"""Cross-language decode/encode benchmark for XUN across all 6 implementations."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build_payload(target_bytes: int = 100 * 1024) -> str:
    blocks: list[str] = []
    block_idx = 0
    size = 0
    while size < target_bytes:
        i = block_idx
        block = (
            f"service_{i}:\n"
            f"  host: svc-{i}.internal.example.com # primary endpoint\n"
            f"  port: !n {8000 + (i % 1000)}\n"
            f"  ratio: !f {1.25 + (i % 10) * 0.1:.2f}\n"
            f"  enabled: !b {'true' if i % 2 == 0 else 'false'}\n"
            f"  mode: !o 755\n"
            f"  mask: !x DEAD_BEEF\n"
            f"  color: !xb FF00AA\n"
            f"  created: !dt 2026-08-14T16:54:00+08:00\n"
            f"  tz: !tz Asia/Shanghai\n"
            f"  timeout: !du 15s500ms\n"
            f"  limit: !sz 10MiB\n"
            f"  version: !ver 3.10.{i % 20}\n"
            f"  id: !uuid 12345678-1234-5678-1234-567812345678\n"
            f"  bind: !ip 127.0.0.1\n"
            f"  code_str: !s \"{8080 + i} \"\n"
            f"  note: \"say \\\"hi\\\" # {i}\"\n"
            f"  ports: !n[80, 443, {8080 + (i % 100)}]\n"
            f"  peers: [{{host: a, port: 80}}, {{host: b, port: 81}}]\n"
            f"  script: |\n"
            f"    SELECT id, name\n"
            f"    FROM svc_{i}\n"
            f"    WHERE active = true\n"
            f"  |\n"
        )
        blocks.append(block)
        size += len(block.encode("utf-8"))
        block_idx += 1
    return "\n".join(blocks)


def parse_result(out: str, payload_bytes: int) -> tuple[float, float]:
    m = re.search(r"DECODE_MS=([0-9.]+)\s+ENCODE_MS=([0-9.]+)\s+ITERS=(\d+)", out)
    if not m:
        raise RuntimeError(f"Unexpected benchmark output:\n{out}")
    dec_ms = float(m.group(1))
    enc_ms = float(m.group(2))
    iters = int(m.group(3))
    mb = (payload_bytes * iters) / (1024 * 1024)
    return mb / (dec_ms / 1000.0), mb / (enc_ms / 1000.0)


def bench_c(tmp: Path, payload: Path, iters: int = 80) -> tuple[float, float]:
    src = tmp / "bench.c"
    bin_path = tmp / "bench_c"
    src.write_text(
        f"""
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include "xun.h"

static double now_ms(void) {{
  struct timespec ts;
  clock_gettime(CLOCK_MONOTONIC, &ts);
  return ts.tv_sec * 1000.0 + ts.tv_nsec / 1e6;
}}

int main(int argc, char **argv) {{
  FILE *f = fopen(argv[1], "rb");
  fseek(f, 0, SEEK_END);
  long sz = ftell(f);
  fseek(f, 0, SEEK_SET);
  char *buf = malloc(sz + 1);
  size_t rd = fread(buf, 1, sz, f);
  buf[rd] = 0;
  fclose(f);

  xun_value *doc = NULL;
  xun_error err;
  for (int i = 0; i < 5; i++) {{
    if (xun_decode(buf, &doc, &err) != 0) {{ fprintf(stderr, "%s\\n", err.message); return 1; }}
    char *enc = NULL; size_t elen = 0;
    if (xun_encode(doc, &enc, &elen) != 0) return 1;
    free(enc);
    xun_free(doc);
  }}
  int iters = {iters};
  double t0 = now_ms();
  for (int i = 0; i < iters; i++) {{
    if (xun_decode(buf, &doc, &err) != 0) return 1;
    xun_free(doc);
  }}
  double dec_ms = now_ms() - t0;

  if (xun_decode(buf, &doc, &err) != 0) return 1;
  t0 = now_ms();
  for (int i = 0; i < iters; i++) {{
    char *enc = NULL; size_t elen = 0;
    if (xun_encode(doc, &enc, &elen) != 0) return 1;
    free(enc);
  }}
  double enc_ms = now_ms() - t0;
  xun_free(doc);
  free(buf);
  printf("DECODE_MS=%.3f ENCODE_MS=%.3f ITERS=%d\\n", dec_ms, enc_ms, iters);
  return 0;
}}
""",
        encoding="utf-8",
    )
    subprocess.run(
        ["cc", "-std=c11", "-O2", f"-I{ROOT / 'c'}", str(src), str(ROOT / "c" / "xun.c"), "-o", str(bin_path)],
        check=True,
    )
    res = subprocess.run([str(bin_path), str(payload)], check=True, capture_output=True, text=True)
    return parse_result(res.stdout, payload.stat().st_size)


def bench_rust(tmp: Path, payload: Path, iters: int = 80) -> tuple[float, float]:
    crate_dir = tmp / "rust_bench"
    (crate_dir / "src").mkdir(parents=True)
    (crate_dir / "Cargo.toml").write_text(
        f"""
[package]
name = "xun_bench"
version = "0.1.0"
edition = "2021"

[dependencies]
xun = {{ path = "{ROOT / 'rust'}" }}
""",
        encoding="utf-8",
    )
    (crate_dir / "src" / "main.rs").write_text(
        f"""
use std::time::Instant;
fn main() {{
    let path = std::env::args().nth(1).unwrap();
    let src = std::fs::read_to_string(path).unwrap();
    for _ in 0..5 {{
        let doc = xun::decode(&src).unwrap();
        let _ = xun::encode(&doc).unwrap();
    }}
    let iters = {iters};
    let t0 = Instant::now();
    for _ in 0..iters {{
        let doc = xun::decode(&src).unwrap();
        std::hint::black_box(doc);
    }}
    let dec_ms = t0.elapsed().as_secs_f64() * 1000.0;
    let doc = xun::decode(&src).unwrap();
    let t1 = Instant::now();
    for _ in 0..iters {{
        let enc = xun::encode(&doc).unwrap();
        std::hint::black_box(enc);
    }}
    let enc_ms = t1.elapsed().as_secs_f64() * 1000.0;
    println!("DECODE_MS={{:.3}} ENCODE_MS={{:.3}} ITERS={{}}", dec_ms, enc_ms, iters);
}}
""",
        encoding="utf-8",
    )
    subprocess.run(["cargo", "build", "--release"], cwd=crate_dir, check=True, capture_output=True)
    res = subprocess.run(
        [str(crate_dir / "target" / "release" / "xun_bench"), str(payload)],
        check=True,
        capture_output=True,
        text=True,
    )
    return parse_result(res.stdout, payload.stat().st_size)


def bench_go(tmp: Path, payload: Path, iters: int = 80) -> tuple[float, float]:
    go_dir = ROOT / "go"
    src = go_dir / "bench_tmp_main_test_ignore.go"
    bin_path = tmp / "bench_go"
    # Build inside go module using a temporary main package file in a subdirectory
    sub = tmp / "go_bench"
    sub.mkdir()
    (sub / "go.mod").write_text(
        f"module bench\ngo 1.21\nrequire github.com/xulang-org/xun/go v0.0.0\nreplace github.com/xulang-org/xun/go => {go_dir}\n",
        encoding="utf-8",
    )
    (sub / "main.go").write_text(
        f"""package main

import (
	"fmt"
	"os"
	"time"
	xun "github.com/xulang-org/xun/go"
)

func main() {{
	b, err := os.ReadFile(os.Args[1])
	if err != nil {{ panic(err) }}
	src := string(b)
	for i := 0; i < 5; i++ {{
		doc, err := xun.Decode(src)
		if err != nil {{ panic(err) }}
		if _, err := xun.Encode(doc); err != nil {{ panic(err) }}
	}}
	iters := {iters}
	t0 := time.Now()
	for i := 0; i < iters; i++ {{
		if _, err := xun.Decode(src); err != nil {{ panic(err) }}
	}}
	decMs := float64(time.Since(t0).Nanoseconds()) / 1e6
	doc, _ := xun.Decode(src)
	t1 := time.Now()
	for i := 0; i < iters; i++ {{
		if _, err := xun.Encode(doc); err != nil {{ panic(err) }}
	}}
	encMs := float64(time.Since(t1).Nanoseconds()) / 1e6
	fmt.Printf("DECODE_MS=%.3f ENCODE_MS=%.3f ITERS=%d\\n", decMs, encMs, iters)
}}
""",
        encoding="utf-8",
    )
    if src.exists():
        src.unlink()
    subprocess.run(["go", "build", "-o", str(bin_path), "."], cwd=sub, check=True)
    res = subprocess.run([str(bin_path), str(payload)], check=True, capture_output=True, text=True)
    return parse_result(res.stdout, payload.stat().st_size)


def bench_java(tmp: Path, payload: Path, iters: int = 80) -> tuple[float, float]:
    jdir = tmp / "java_bench"
    jdir.mkdir()
    (jdir / "Bench.java").write_text(
        f"""
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import org.xulang.xun.Xun;

public class Bench {{
  public static void main(String[] args) throws Exception {{
    String src = Files.readString(Path.of(args[0]));
    for (int i = 0; i < 15; i++) {{
      Map<String, Object> doc = Xun.decode(src);
      Xun.encode(doc);
    }}
    int iters = {iters};
    long t0 = System.nanoTime();
    for (int i = 0; i < iters; i++) {{
      Xun.decode(src);
    }}
    double decMs = (System.nanoTime() - t0) / 1e6;
    Map<String, Object> doc = Xun.decode(src);
    long t1 = System.nanoTime();
    for (int i = 0; i < iters; i++) {{
      Xun.encode(doc);
    }}
    double encMs = (System.nanoTime() - t1) / 1e6;
    System.out.printf("DECODE_MS=%.3f ENCODE_MS=%.3f ITERS=%d%n", decMs, encMs, iters);
  }}
}}
""",
        encoding="utf-8",
    )
    subprocess.run(
        ["javac", "-d", str(jdir), str(ROOT / "java/src/org/xulang/xun/Xun.java"), str(jdir / "Bench.java")],
        check=True,
    )
    res = subprocess.run(["java", "-cp", str(jdir), "Bench", str(payload)], check=True, capture_output=True, text=True)
    return parse_result(res.stdout, payload.stat().st_size)


def bench_js(tmp: Path, payload: Path, iters: int = 80) -> tuple[float, float]:
    script = tmp / "bench.mjs"
    script.write_text(
        f"""
import {{ readFileSync }} from "node:fs";
import {{ decode, encode }} from "{(ROOT / 'javascript/src/xun.js').as_uri()}";

const src = readFileSync(process.argv[2], "utf8");
for (let i = 0; i < 10; i++) {{
  const doc = decode(src);
  encode(doc);
}}
const iters = {iters};
const t0 = performance.now();
for (let i = 0; i < iters; i++) decode(src);
const decMs = performance.now() - t0;
const doc = decode(src);
const t1 = performance.now();
for (let i = 0; i < iters; i++) encode(doc);
const encMs = performance.now() - t1;
console.log(`DECODE_MS=${{decMs.toFixed(3)}} ENCODE_MS=${{encMs.toFixed(3)}} ITERS=${{iters}}`);
""",
        encoding="utf-8",
    )
    res = subprocess.run(["node", str(script), str(payload)], check=True, capture_output=True, text=True)
    return parse_result(res.stdout, payload.stat().st_size)


def bench_python(tmp: Path, payload: Path, iters: int = 20) -> tuple[float, float]:
    script = tmp / "bench.py"
    script.write_text(
        f"""
import sys, time
from pathlib import Path
sys.path.insert(0, "{ROOT / 'python/src'}")
from xun import decode, encode

src = Path(sys.argv[1]).read_text(encoding="utf-8")
for _ in range(3):
    doc = decode(src)
    encode(doc)
iters = {iters}
t0 = time.perf_counter()
for _ in range(iters):
    decode(src)
dec_ms = (time.perf_counter() - t0) * 1000.0
doc = decode(src)
t1 = time.perf_counter()
for _ in range(iters):
    encode(doc)
enc_ms = (time.perf_counter() - t1) * 1000.0
print(f"DECODE_MS={{dec_ms:.3f}} ENCODE_MS={{enc_ms:.3f}} ITERS={{iters}}")
""",
        encoding="utf-8",
    )
    res = subprocess.run(["python3", str(script), str(payload)], check=True, capture_output=True, text=True)
    return parse_result(res.stdout, payload.stat().st_size)


def bench_xu(tmp: Path, payload: Path, iters: int = 80) -> tuple[float, float]:
    xu_bin = shutil.which("xu")
    if not xu_bin:
        candidate = ROOT.parent / "xu" / "bin" / "xu"
        if candidate.exists():
            xu_bin = str(candidate)
    if not xu_bin:
        raise RuntimeError("xu compiler not found")
    xdir = tmp / "xu_bench"
    xdir.mkdir()
    (xdir / "xu.xun").write_text(
        f'module: xun_bench\nversion: !ver 0.1.0\nrequire:\n  "github.com/xulang-org/xun/xu": file:{ROOT / "xu"}\n',
        encoding="utf-8",
    )
    (xdir / "main.xu").write_text(
        f"""@main

#os
#time
xun #github.com/xulang-org/xun/xu

fn fmt_us_as_ms(us int) string {{
    whole := us / 1000
    frac := us % 1000
    $f := str(frac)
    if frac < 10 {{
        f = "00" + f
    }} else {{
        if frac < 100 {{
            f = "0" + f
        }}
    }}
    << str(whole) + "." + f
}}

fn main() int {{
    args := os.args()
    path := args[1] + ""
    src := os.read(path) >>> (err) {{
        << 1
    }}
    for w in 0:5 {{
        d := xun.decode(&src)
        _ := xun.encode(&d)
    }}
    iters := {iters}
    t0 := time.now()
    for i in 0:iters {{
        d := xun.decode(&src)
        if !d.ok() {{ << 1 }}
    }}
    dec_ns := time.now() - t0
    d_enc := xun.decode(&src)
    t1 := time.now()
    for i in 0:iters {{
        enc := xun.encode(&d_enc)
        if enc.len == 0 {{ << 1 }}
    }}
    enc_ns := time.now() - t1
    dec_ms := fmt_us_as_ms(dec_ns / 1000)
    enc_ms := fmt_us_as_ms(enc_ns / 1000)
    println("DECODE_MS=" + dec_ms + " ENCODE_MS=" + enc_ms + " ITERS=" + str(iters))
    << 0
}}
""",
        encoding="utf-8",
    )
    bin_path = tmp / "bench_xu"
    subprocess.run([xu_bin, "build", str(xdir), "-o", str(bin_path)], check=True, capture_output=True)
    res = subprocess.run([str(bin_path), str(payload)], check=True, capture_output=True, text=True)
    return parse_result(res.stdout, payload.stat().st_size)


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="xun_bench_"))
    try:
        payload_text = build_payload()
        payload_path = tmp / "payload.xun"
        payload_path.write_text(payload_text, encoding="utf-8")
        sz = payload_path.stat().st_size
        print(f"Payload size: {sz:,} bytes ({sz / 1024:.1f} KiB)\n")
        print(f"{'Language':<12} {'Decode (MB/s)':>14} {'Encode (MB/s)':>14}")
        print("-" * 44)
        runners = [
            ("C (-O2)", bench_c),
            ("Rust (rel)", bench_rust),
            ("Xu (AOT)", bench_xu),
            ("Go", bench_go),
            ("Java", bench_java),
            ("JavaScript", bench_js),
            ("Python", bench_python),
        ]
        for name, fn in runners:
            dec, enc = fn(tmp, payload_path)
            print(f"{name:<12} {dec:>14.2f} {enc:>14.2f}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
