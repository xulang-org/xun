# RFC-0001: Optional `end` Block Delimiter

| Field | Value |
| :--- | :--- |
| **Status** | Draft; MVP implemented across all 6 official libraries (v0.2.0-dev) |
| **Author** | XUN Working Group |
| **Created** | 2026-09-29 |
| **Target Version** | XUN 0.2.0 (TBD) |
| **Priority** | P0 (Core Editing Experience) |
| **Affected Languages** | JavaScript ✅ / Python ✅ / Go ✅ / Rust ✅ / Java ✅ / C ✅ |
| **JS Implementation** | ✅ Implemented |
| **Python Implementation** | ✅ Implemented |
| **Go Implementation** | ✅ Implemented |
| **Rust Implementation** | ✅ Implemented |
| **Java Implementation** | ✅ Implemented |
| **C Implementation** | ✅ Implemented |

---

## 1. Summary

On top of XUN's current "strict 2-space indentation" syntax, **add an optional `end` keyword as an explicit block-closing delimiter**. When a block is closed with `end`, the indentation restoration rule relaxes from "must strictly decrease" to "optionally decrease"; when a block is not closed with `end`, the existing rules continue to apply.

**Core Principle**: Purely additive and backward-compatible. 100% of existing valid XUN documents remain 100% compatible; `end` is purely an optional enhancement.

## 3. Motivation

Because all structure in XUN currently relies on indentation, 4 practical pain points arise:

### 3.1 Copy-Paste Swallowing Child Nodes
```xun
server:
  host: localhost
  port: !n 8080
    # ← User pastes a snippet from elsewhere; the original 4-space indent is flagged as an "illegal level jump"
```
Error messages can only point to "illegal indentation", which is unfriendly to newcomers.

### 3.2 Difficulty Nesting Large HCL/JSON Snippets
When embedding Terraform-style sub-configurations inside `.xun` files, users must manually recalculate indentation, violating the DRY principle.

### 3.3 Insufficient Error Location Granularity
A "YAML indentation error" in a large file can only report "indentation error on line 87", without identifying which block or nesting level caused it.

### 3.4 Fragility of Automated Generators (k8s manifests, CI pipelines)
When a generator outputs `.xun`, if a BOM or leading comment disturbs the starting column, all subsequent indentation shifts out of alignment.

## 4. Proposal Syntax

### 4.1 Basic Form
```xun
server:                      # Dict header (indent 0)
  host: localhost
  port: !n 8080
  tls:
    cert: /etc/ssl/cert.pem
  end                        # ← Optional explicit closer for the "server" block
end                          # ← Optional explicit closer for the root dict
```

### 4.2 Three Semantic Boundaries

| Syntax | Meaning | Required? |
| :--- | :--- | :--- |
| `end` | Closes the **innermost** unclosed dictionary block | No (optional) |
| `end <key>` | Explicitly closes the nearest ancestor block named **`<key>`** (strict check) | No |
| Indent ≤ parent indent | Implicitly closes under the legacy rule | Still supported |

### 4.3 Block Nesting Semantics
```xun
server:                      # A (indent 0)
  tls:                       # B (indent 2)
    mode: !o 755
  end tls                    # Explicitly closes B
end server                   # Explicitly closes A

# Note: <key> in `end <key>` must match the key name of the nearest unclosed ancestor block;
# otherwise E0042 "end-key mismatch: expected 'foo', got 'bar'" is reported.
```

### 4.4 Interaction with List Items
```xun
replicas:
  - host: 10.0.0.1
    port: 80
  - host: 10.0.0.2
    port: 81
end                          # Closes "replicas" (list blocks also support `end`)
```

List items start with `-`, which already acts as a line-leading marker boundary, yet `end` on the top-level list block remains valid and optional.

### 4.5 Comment Lines May Share Column with `end`
```xun
server:
  host: localhost
  end                        # Closes host/server context
  # tls section temporarily disabled
  tls:
    cert: /etc/ssl/cert.pem
end server                   # ← `end` at column 0 closes server; tls closes automatically with it
```

## 5. Formal Semantics

Introducing `end` upgrades the block state machine from a "single indentation stack" to a "dual stack (indentation + `end` markers)":

```
parse_state:
  indent_stack:  [0]                     # Legacy: leading indentation level stack
  end_stack:     []                     # New: whether each block declared `end`
  pending_key:   Optional[str] = None   # Current block key name (for end-key validation)
```

Three new rules are added when parsing each line:

1. If the line content (after stripping comments and whitespace) equals `end` or `end <key>`:
   - If `end_stack` is empty → **Error E0041 unexpected 'end'** (no open block)
   - If `<key>` is omitted or equals `pending_key` → pop `end_stack`, pop `indent_stack`
   - Otherwise → **Error E0042 'end-key mismatch'**

2. If the line is a regular key-value pair and **starts a child block without declaring `end`**:
   - Push the new `pending_key`, push onto `indent_stack`, **do not push onto `end_stack`** (block has not declared `end`)

3. If the line's indentation ≤ top of `indent_stack` (implicit closing path):
   - Close according to the legacy rule; if an `end_stack` entry remains unconsumed → **do not error; emit warning W0011 "block lacks explicit end"**

## 6. Backward Compatibility

| Scenario | Legacy Parser | New Parser |
| :--- | :--- | :--- |
| Legacy XUN documents (without `end`) | ✅ Pass | ✅ Pass (indentation rules fully preserved) |
| Documents ending with `end` (unrecognized by legacy parser) | ❌ Error: "unexpected token 'end'" | ✅ Pass |
| Mixing "explicit `end`" and "pure indentation" in one file | n/a | ✅ Pass (recommended style) |
| Variations in leading/trailing whitespace around `end` | n/a | ✅ Tolerant |

**Major Incompatibility**: Legacy parsers will error when reading files containing `end`. **Mitigation Strategy**:
- Introduce a 6–12 month transition period in XUN 0.2.0
- All 6 official libraries support both 0.1.x and 0.2.x parsing rules during the transition period
- Encoders do not automatically emit `end` during the transition period (output stays unchanged)

## 7. Error Code Additions

| Error Code | Description |
| :--- | :--- |
| `E0041` | unexpected 'end' (no open block) |
| `E0042` | 'end-key mismatch: expected '%s', got '%s'' |
| `W0011` | block '%s' lacks explicit 'end' (style hint) |
| `W0012` | redundant 'end' (block already closed by dedent) |

## 8. Edge Cases

### 8.1 `end` as a Normal String / Key Name Conflict
```xun
end: foo                       # ← Dictionary key named "end" is valid; parser distinguishes "key: value" from bare "end"
end2: bar                      # ← Also valid
```
**Rule**: A line is recognized as a block closer **only when**, after stripping comments and whitespace, its content **strictly equals** `end` or `end <key>`; anything with prefixes, suffixes, or `:` is treated as normal content.

### 8.2 Leading BOM Interference
`end` must appear at the first non-whitespace character of the line; a BOM is treated as ignored bytes.

### 8.3 `end` Inside a Multiline Block `| ... |`
```xun
script: |
  echo "end of script"        # ← Inner string, not recognized as a block closer
|
```
**Rule**: All characters inside a multiline block are preserved literally, including the word `end`.

## 9. Alternatives Considered

### 9.1 Using `}` to Close Blocks
- ❌ Confuses with JSON style and sacrifices XUN's brace-free philosophy

### 9.2 Using the `dedent` Keyword
- ❌ Introduces Python-specific terminology, increasing learning cost

### 9.3 Using Indent = 0 as Root Closer
- ❌ Loses extensibility for multi-file includes, `include`, macros, etc.

### 9.4 Not Adding Anything, Relying Solely on Tooling
- ❌ Fails to solve the root cause of copy-paste issues

**Conclusion**: `end` is the solution best aligned with XUN's philosophy (a single keyword, optional, and backward-compatible).

## 10. Open Questions

1. Should `end` accept **multiple target keys**, such as `end server tls`?
2. Should encoders **automatically emit `end`** by default after the transition period? Recommendation: no by default; provide an `--end` CLI flag.
3. Do list items (`-`) also need `end` delimiters? Recommendation: unnecessary.
4. Should `end` support **single-line multi-block closing** like `end;end;end`? Recommendation: not supported in 0.2.0.

## 11. Implementation Plan

| Phase | Scope | Timeline |
| :--- | :--- | :--- |
| Phase 1 | Specification draft; RFC enters Draft status | 2026-09 |
| Phase 2 | Synchronous `end` parsing across 6 official libraries | Est. 2026-10 ~ 12 |
| Phase 3 | Transition period; legacy parser support continues | Est. 2027-Q1 |
| Phase 4 | XUN 0.2.0 official release | Est. 2027-Q2 |
| Phase 5 | Optional `--end` flag in encoders | Est. 2027-Q2 |

## 12. References

- YAML indentation specification pitfalls: https://noyaml.com/
- Python `endif` historical discussion: https://mail.python.org/pipermail/python-3000/2006-April/000751.html
- HCL block closing semantics: https://github.com/hashicorp/hcl/blob/main/hclsyntax/spec.md
- Ruby `end` keyword evolution: Matz 1995 design notes
