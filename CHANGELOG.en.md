# Changelog

All notable changes to XUN (X Unquoted Notation) are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased] — v0.2.0-dev

### Added

- **RFC-0001: Optional `end` Block Delimiter** ([RFC-0001](docs/RFC-0001-optional-end-block-delimiter.en.md))
  - Blocks can optionally be explicitly closed with `end` or `end <key>`, fully compatible with existing indentation rules
  - Solves 4 practical pain points: copy-paste swallowing child nodes, HCL/JSON snippet embedding, error location granularity, and generator fragility
  - Implemented across all 7 official libraries (JavaScript / Python / Go / Rust / Java / C / Xu)
  - Error code additions: `E0041` unexpected 'end', `E0042` end-key mismatch, `W0011` block lacks 'end'

- **RFC-0002: Inline Object / Array Literals** ([RFC-0002](docs/RFC-0002-inline-object-array-literals.en.md))
  - `{key: value, key2: value2}` inline object literals as list items
  - `[{...}, {...}]` untagged inline object arrays; `!o[{...}, {...}]` explicit type tag
  - Free mixing of block form and inline form within the same list
  - Reduces token consumption by roughly **53%** for large repeated objects (such as k8s pod / Terraform resource lists)
  - Implemented across all 7 official libraries

- **Integrated demo tests**: k8s Deployment configs combining the `end` keyword and inline object arrays
  - `javascript/test/rfc-demo.test.js`
  - `python/tests/test_rfc_demo.py`

- **Cross-Language Conformance & Benchmark Suite**:
  - `testdata/conformance/` shared fixtures (4 valid round-trip fixtures + 16 invalid syntax edge-case fixtures), wired into all 7 language test suites
  - `bench/run_bench.py` cross-language encode/decode throughput benchmark script (`make bench` at repository root)
  - C memory and undefined-behavior checks: `c/Makefile` and root `Makefile` add `test-c-asan` (AddressSanitizer + UndefinedBehaviorSanitizer), integrated into GitHub Actions CI
  - **New Xu official implementation (`xu/`, `github.com/xulang-org/xun/xu`)**: full support for RFC-0001 / RFC-0002, 20 core tags, custom multiline closers (`|SQL`/`|MD-`/`|MD+`), `PB`/`PiB`, trailing `#` comment stripping, single-buffer `buf` + byte-offset `(lo, hi)` zero-slice parsing, and `O(N)` buffered encoding; wired into `make test-xu`, `bench_xu` (Decode **135.56 MB/s**, Encode **403.53 MB/s**), and GitHub Actions CI

### Changed

- Cross-language semantic alignment (lossless round-trip consistency across 7 languages):
  - `!o` / `!x` / `!unix` decode as `Tagged` to ensure lossless `encode(decode(src))` round-trips, with uniform native value extraction via `unpack()` and `toNumber()` / `AsInt()` / `AsNumber()`
  - String encoding standardized on lossless double-quote escaping (removed `stripSurroundingQuotes` stripping behavior; structurally sensitive strings are quoted or tagged `!s`)
  - Fixed Rust parser build and alignment issues, adding `unpack()`, `Tagged::to_number()`, trailing `#` comment stripping, `ms` duration validation, and preserving trailing newlines in multiline encoding
  - Completed Go `ParseDuration` `ms` unit, `ParseSize` `PB`/`PiB` units, quoted keys, multiline block chomping (`|-`/`|+`), and `AsInt`/`AsNumber`/`Unpack`
  - Added root `LICENSE` (MIT), root `Makefile` unified test/benchmark entrypoint, and GitHub Actions CI workflows (including Go/Cargo caching and C ASan checks)
- Performance optimizations across all 7 language parsers and encoders (broad speedups on 100.5 KiB mixed benchmark payload):
  - **C**: replaced pseudo-arena with 32KB block bump arena, removed hot-path `<regex.h>` in favor of pure ASCII validators, switched `list_push`/`dict_put`/`split_lines` to geometric growth, fixed memory leaks and out-of-bounds reads in `xun_parse` / `split_top_level_commas` / `read_multiline` / `parse_quoted_prefix` (zero errors and zero leaks under ASan/UBSan), and added `PB`/`PiB` support to `xun_parse_size_bytes` (Decode **37.9x**, Encode **5.2x**)
  - **Rust**: zero-copy `Line<'a>` and slice parsing, eliminated temporary `Vec` allocations for dates/times/versions/UUIDs, lazy `HashSet` duplicate-key checks for large dicts, single `String` buffer encoder (Decode **2.56x**, Encode **7.9x**)
  - **Go**: added `map[string]any`/`[]any` type-assertion fast path in encoder, unified single `strings.Builder` with `strconv.Append*` zero-format-allocation output (Decode **2.78x**, Encode **6.39x**)
  - **Java**: hoisted 20+ regexes to static constants, added `HEX_LOWER`/`HEX_UPPER`/`INDENTS` lookup tables, consolidated encoder onto single `StringBuilder` (Decode **10.36x**, Encode **3.91x**)
  - **JavaScript**: precompiled regexes, size unit tables, `INDENTS` and 256-entry hex lookup tables; multiline blocks reuse preprocessed indentation and code slices (Decode **1.41x**, Encode **2.32x**)
  - **Python**: precompiled 20+ module-level regexes, added ASCII fast path in `parse()` avoiding full-document copying, switched multiline splitting to string-replace splitting (Decode **2.48x**, Encode **4.83x**)
  - **Xu**: AOT native implementation refactored to single `buf` string arena + byte offsets `(lo, hi)` + FNV-1a key hashing and inline ASCII UTF-8 single-pass scanning, eliminating short-string slice/clone storms and repeated `split_tag` calls during parsing, plus static indent tables and slice-free encoder output (Decode **135.56 MB/s** / **6.05x**, Encode **403.53 MB/s** / **2.31x**)
- Added KDL (HCL successor) comparison section in README (9-dimension comparison)
- Added RFC index (`docs/README.md`) and design philosophy summary in `docs/`
- `encode()` keeps **pure output** across all 7 languages: does not auto-emit `end` or inline objects (RFC Phase 1)

### Implementation Status

| Language   | RFC-0001 | RFC-0002 | Test Cases |
| :--------- | :------- | :------- | :--------- |
| JavaScript | ✅       | ✅       | 80 tests, 0 fail |
| Python     | ✅       | ✅       | 75 tests, 0 fail |
| Go         | ✅       | ✅       | 53 tests, 0 fail |
| Rust       | ✅       | ✅       | 58 tests, 0 fail |
| Java       | ✅       | ✅       | 59 tests, 0 fail |
| C          | ✅       | ✅       | 44 tests, 0 fail (ASan+UBSan pass) |
| Xu         | ✅       | ✅       | 27 checks, 0 fail |
| **Total**  | **7/7**  | **7/7**  | **396 tests** |

## [0.1.5] — 2026-09-29

### Added

- Java and C parsers (aligned with the existing 4 languages)
- Mixing compact arrays and block-form arrays; mandatory block form for `!s[]` string arrays
- Unpack helpers covering all 20 core tags
- Encoder automatically strips double quotes except on numeric-looking strings
- Official media type: `application/xun` (compatible with `text/xun`)

## [0.1.0] — 2025-08

### Added

- Initial specification release: official parsers for JavaScript / Python / Go / Rust
- 20 core type tags (`!n`, `!i`, `!f`, `!s`, `!d`, `!t`, `!dt`, `!tz`, `!du`, `!sz`, `!ver`, `!uuid`, `!ip`, `!o`, `!x`, `!xb`, `!b`, `!b64`, `!c`, `!unix`)
- Strict 2-space indentation rule
- `\|` ... `\|` multiline block delimiter syntax
- VS Code / Vim / Sublime syntax highlighting
- Bilingual English / Chinese README
