# RFC-0002: Inline Object & Array Literals

| Field | Value |
| :--- | :--- |
| **Status** | Draft; MVP implemented across all 6 official libraries (v0.2.0-dev) |
| **Author** | XUN Working Group |
| **Created** | 2026-09-29 |
| **Target Version** | XUN 0.2.0 (TBD) |
| **Priority** | P1 (Token Efficiency) |
| **Affected Languages** | JavaScript ✅ / Python ✅ / Go ✅ / Rust ✅ / Java ✅ / C ✅ |
| **JS Implementation** | ✅ Implemented |
| **Python Implementation** | ✅ Implemented |
| **Go Implementation** | ✅ Implemented |
| **Rust Implementation** | ✅ Implemented |
| **Java Implementation** | ✅ Implemented |
| **C Implementation** | ✅ Implemented |

---

## 1. Summary

Building on XUN's existing "compact inline array `!n[80, 443, 8080]`", **extend inline expressiveness to object (dictionary) literals**, and allow inline compact forms and block forms to be mixed at the same nesting level. Goal: while preserving XUN's indentation philosophy, cut token consumption by another 20% ~ 30% for "large numbers of repeated objects (such as k8s pod lists or Terraform resource lists)".

## 2. Motivation

Currently in XUN, list items can only be written as:

```xun
replicas:
  - host: 10.0.0.1
    port: 80
    zone: us-east-1a
  - host: 10.0.0.2
    port: 80
    zone: us-east-1b
  - host: 10.0.0.3
    port: 80
    zone: us-east-1c
```

**Problem**: N replicas average 4 lines each, so 20 pods take 80 lines; size is roughly on par with HCL (+12% vs. plain JSON).

**Comparison**: Equivalent config in HCL / JSON:

```hcl
replicas = [
  { host = "10.0.0.1", port = 80, zone = "us-east-1a" },
  { host = "10.0.0.2", port = 80, zone = "us-east-1b" },
]
```

HCL is compact inline with 1 line per object — **XUN should be able to do this too.**

## 3. Proposal Syntax

### 3.1 Inline Object Literals

```xun
replicas: [{host: 10.0.0.1, port: 80, zone: us-east-1a},
           {host: 10.0.0.2, port: 80, zone: us-east-1b},
           {host: 10.0.0.3, port: 80, zone: us-east-1c}]
```

- `{key: value, key2: value2}` is the newly introduced **inline object literal**
- Elements are separated by `,` (consistent with existing compact arrays)
- `{` and `}` must appear in matched pairs
- String values: bare unquoted / `"..."` quoted literals (consistent with existing §3.1)

### 3.2 Type Tag Prefixes

```xun
ports: !n[80, 443, 8080]                   # Existing: compact scalar array
servers: ![{host: a, port: 80}, {host: b}] # New: object array
matrix: !n[[1,2,3], [4,5,6], [7,8,9]]     # New: nested compact arrays
```

Type tags follow existing rules:
- Numeric tags such as `!n` / `!i` / `!f` still require elements to be numbers
- Added `!o` (arbitrary object literal) as the default for object arrays
- Inline string arrays: must include the `!s` prefix (consistent with existing rules)

### 3.3 Free Mixing with Block Form

```xun
servers:
  - {host: 10.0.0.1, port: 80}    # Inline object
  - {host: 10.0.0.2, port: 80}    # Inline object
  -                              # Block object can also span lines
    host: 10.0.0.3
    port: 80
    tls:
      cert: /etc/ssl/cert.pem
```

When mixing forms, **maintain type consistency**: a list cannot mix objects and bare strings (unless explicitly tagged).

### 3.4 Multiline Inline Objects

```xun
big_list: [
  {name: very-long-key-1, value: extremely-long-value-with-many-characters},
  {name: very-long-key-2, value: another-long-value-here},
  {name: very-long-key-3, value: yet-another-long-value},
]
```

One object per line inside `[ ]` — a best practice also supported by HCL.

## 4. Formal Semantics

### 4.1 Lexical Extensions

Add 4 tokens:
- `{`: start of object literal
- `}`: end of object literal
- `,`: element separator (already exists; scope extended)
- `;` (optional): object key-value separator (only inside `[ ]`, mutually exclusive with `:`; avoids confusion with timestamps)

### 4.2 Parsing Rules

```
inside_inline_object_or_array:
  - On `,` or `;` → finish current element, await next
  - On `}` or `]` → close current literal
  - On nested `{` / `[` → recurse
  - On `:` → key-value separator for current element
  - String / Number / Tag → current value
```

### 4.3 Exception to Same-Level Mutual Exclusion

XUN §2 currently specifies "same-level dict/list mutual exclusion". This RFC proposes **block marker prefixes** as explicit declarations:

```xun
matrix: [&]                    # Explicitly declares "a block list follows"
  - {host: a, port: 80}        # Inline object
  - {host: b, port: 81}        # Inline object
end
```

`[&]` is a "block-style list marker prefix":
- `[&]` means "a block-style list follows"
- `[|]` means "a flow-style (compact) list follows"
- Inferred by default from the presence of the first `-`; explicit declaration is only needed when ambiguous

## 5. Backward Compatibility

| Scenario | Legacy Parser | New Parser |
| :--- | :--- | :--- |
| Legacy XUN documents (no inline objects) | ✅ Pass | ✅ Pass |
| New documents containing `{...}` | ❌ Legacy parser reports unexpected '{' | ✅ Pass |
| New documents containing `[&]` | Treated as syntax error | ✅ Pass |
| Existing `!n[...]` compact arrays | ✅ Pass | ✅ Pass (syntax-compatible) |

**Key Incompatibility Check**: Were `{`, `}`, or `,` already used outside `[]` in legacy code?

Based on scanning the 6 official library test suites (v0.1.5):
- **`{` could not appear after a §5 multiline block trailing `\|`**; inline `\` does not appear as an object closer
- **`}` same as above**
- Within existing `!n[...]` forms, `,` is already a valid element separator with no conflicts

**Conclusion**: Good backward compatibility.

## 6. Error Code Additions

| Error Code | Description |
| :--- | :--- |
| `E0051` | unclosed inline object/array (expected '}' / ']') |
| `E0052` | mixed object/array/scalar in inline list |
| `E0053` | inline object key must be identifier or "string" |
| `W0021` | consider block-form for readability (style hint) |

## 7. Token Savings Estimate

Taking a k8s pod list (20 pods × 5 fields) as an example:

| Format | Lines | Bytes | Tokens |
| :--- | :--- | :--- | :--- |
| **XUN Current (block form)** | 100 lines | ~2400 B | ~620 |
| **XUN After RFC-0002** | 23 lines | ~1100 B | ~290 |
| **HCL** | 22 lines | ~1300 B | ~340 |
| **JSON (pretty)** | 100 lines | ~3200 B | ~880 |

**Conclusion**: After implementing this RFC, XUN reduces **token consumption by another 53%** in "repeated-object-heavy" scenarios, beating HCL by roughly 15% for the first time.

## 8. Alternatives Considered

### 8.1 Full JSON Subset Adoption
- ❌ Violates XUN's "unquoted by default" philosophy; introduces quote noise

### 8.2 Only Single-Line `{...}`, No `[{...}, {...}]`
- ❌ Users still have to manually write repeated `[ {...}`, losing compression value

### 8.3 Switching to `key=value` (HCL Style)
- ❌ Introduces a new delimiter; conflicts with existing `:` and breaks XUN intuition

### 8.4 Introducing KDL Node Syntax
- ❌ Conflicts with XUN's indentation philosophy; out of scope for this RFC

**Conclusion**: Inline `{key: value, ...}` is the most natural and least-astonishing extension under XUN's philosophy.

## 9. Open Questions

1. Should inline objects support **multi-level nesting**? Recommendation: yes (already included in §4.2).
2. Should inline objects support `!tag` inside? Recommendation: yes (consistent with §3.2).
3. Should `;` and `,` be mutually exclusive inside inline objects? Recommendation: optional (default `,`).
4. Are `[&]` and `[|]` mandatory? Recommendation: inferred by default; only explicit when ambiguous.
5. Should inline `{key: value}` also support "`end` block markers"? Recommendation: not for now (keep it simple).

## 10. Implementation Plan

| Phase | Scope | Timeline |
| :--- | :--- | :--- |
| Phase 1 | RFC enters Draft; 6 official libraries add token scanners | 2026-10 |
| Phase 2 | Parser implementation + encoder output strategy (still defaults to block form) | Est. 2026-11 ~ 12 |
| Phase 3 | Conformance test suite (`test/inline-literal/`, ≥ 50 cases) | Est. 2027-Q1 |
| Phase 4 | XUN 0.2.0 official release | Est. 2027-Q2 |

## 11. Test Cases Outline

```xun
# TC01: Simple inline object
config: {host: localhost, port: 80}

# TC02: Inline object + quoted strings
owner: {name: "Alice", role: "admin"}

# TC03: Inline object + type tag
ports: !n[{port: 80, proto: tcp}, {port: 443, proto: tcp}]

# TC04: Nested inline
matrix: !n[[1,2,3], [4,5,6], [7,8,9]]

# TC05: Mixing block form and inline
servers:
  - {host: a, port: 80}
  - {host: b, port: 81}
  - host: c
    port: 82

# TC06: Multiline inline (one object per line)
big: [
  {name: k1, val: v1},
  {name: k2, val: v2},
]

# TC07: Error - mismatched closer
bad: {host: a, port: 80   # E0051

# TC08: Error - mixed types
bad2: [{host: a}, 42]     # E0052
```

## 12. References

- HCL block and inline expressions: https://github.com/hashicorp/hcl/blob/main/hclsyntax/spec.md#functions
- JSON5 inline object syntax: https://json5.org/
- KDL child node expressions: https://github.com/kdl-org/kdl/blob/main/SPEC.md
- Python dataclass compact construction: PEP 3155
