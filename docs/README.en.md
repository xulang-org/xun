# XUN Design Documentation Index

This directory collects the design specifications, RFC drafts, and decision records for the XUN format.

## Specification Evolution Roadmap

```
v0.1.x ─── Current Stable
   │
   ├── RFC-0001  Optional `end` Block Delimiter  ──→ v0.2.0 (Target 2027-Q2)
   │
   └── RFC-0002  Inline Object / Array Literals  ──→ v0.2.0 (Same as above)
```

## RFC Index

| RFC | Title | Status | Target Version | Implementation Status |
| :--- | :--- | :--- | :--- | :--- |
| [RFC-0001](./RFC-0001-optional-end-block-delimiter.en.md) | Optional `end` Block Delimiter | Draft | v0.2.0 | **JS ✅ Python ✅ Go ✅ Rust ✅ Java ✅ C ✅ Xu ✅** |
| [RFC-0002](./RFC-0002-inline-object-array-literals.en.md) | Inline Object / Array Literals | Draft | v0.2.0 | **JS ✅ Python ✅ Go ✅ Rust ✅ Java ✅ C ✅ Xu ✅** |

## Implementation Progress

| Language | RFC-0001 | RFC-0002 | Test Cases |
| :--- | :--- | :--- | :--- |
| JavaScript | ✅ MVP | ✅ MVP | 80 tests, 0 fail |
| Python | ✅ MVP | ✅ MVP | 75 tests, 0 fail |
| Go | ✅ MVP | ✅ MVP | 53 tests, 0 fail |
| Rust | ✅ MVP | ✅ MVP | 58 tests, 0 fail |
| Java | ✅ MVP | ✅ MVP | 59 tests, 0 fail |
| C | ✅ MVP | ✅ MVP | 44 tests, 0 fail (ASan+UBSan pass) |
| Xu | ✅ MVP | ✅ MVP | 27 checks, 0 fail |

## Design Philosophy Summary

Every XUN RFC should answer the following questions:

1. **Principle of Least Astonishment**: Does it align with the intuition of existing XUN users?
2. **Token Efficiency**: Does it further reduce size and LLM generation overhead?
3. **Backward Compatibility**: Will 100% of existing valid v0.1.x files be accepted by the new parser?
4. **Cross-Language Consistency**: Can all 7 official libraries implement it synchronously and without ambiguity?
5. **100% Strict Disambiguation**: Does it avoid introducing any new hidden ambiguities?

## Submission Process

1. Fork the repository and create `docs/RFC-NNNN-<short-title>.md`
2. Add a row to the index table above
3. Submit a PR with RFC status transition notes
4. Maintenance period is typically 6–12 months; once merged, it enters the corresponding version roadmap
