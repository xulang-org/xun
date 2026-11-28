import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { decode, encode, XunError } from "../src/xun.js";

const conformanceDir = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "testdata", "conformance");

test("conformance: valid fixtures round-trip identically", () => {
  const validDir = join(conformanceDir, "valid");
  const files = readdirSync(validDir).filter((f) => f.endsWith(".xun")).sort();
  assert.ok(files.length > 0);
  for (const file of files) {
    const src = readFileSync(join(validDir, file), "utf8");
    const doc = decode(src);
    const encoded = encode(doc);
    const reparsed = decode(encoded);
    assert.deepEqual(reparsed, doc, `round-trip mismatch for ${file}`);
  }
});

test("conformance: invalid fixtures fail to parse", () => {
  const invalidDir = join(conformanceDir, "invalid");
  const files = readdirSync(invalidDir).filter((f) => f.endsWith(".xun")).sort();
  assert.ok(files.length > 0);
  for (const file of files) {
    const src = readFileSync(join(invalidDir, file), "utf8");
    assert.throws(() => decode(src), XunError, `expected XunError for ${file}`);
  }
});
