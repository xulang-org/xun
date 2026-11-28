# Changelog

All notable changes to XUN (X Unquoted Notation) are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased] — v0.2.0-dev

### Added

- **RFC-0001: 可选 `end` 块闭合标记** ([RFC-0001](docs/RFC-0001-optional-end-block-delimiter.md))
  - 块可选地以 `end` 或 `end <key>` 显式闭合，与现有缩进规则完全兼容
  - 解决拷贝粘贴吞子节点、HCL/JSON 片段嵌入、错误定位粒度、自动生成器脆弱性 4 类实战痛点
  - 7 语言官方库全部实现（JavaScript / Python / Go / Rust / Java / C / Xu）
  - 错误码扩展：`E0041` unexpected 'end'、`E0042` end-key mismatch、`W0011` block lacks 'end'

- **RFC-0002: 内联对象 / 数组字面量** ([RFC-0002](docs/RFC-0002-inline-object-array-literals.md))
  - `{key: value, key2: value2}` 内联对象字面量作为列表项
  - `[{...}, {...}]` 无 tag 内联对象数组；`!o[{...}, {...}]` 显式类型 tag
  - 块形式与内联形式在同一列表自由混用
  - 大量重复对象（如 k8s pod / Terraform resource 列表）Token 消耗降低约 **53%**
  - 7 语言官方库全部实现

- **综合 demo 测试**：k8s Deployment 配置同时使用 `end` 关键字和内联对象数组
  - `javascript/test/rfc-demo.test.js`
  - `python/tests/test_rfc_demo.py`

- **跨语言一致性与性能基准套件**：
  - `testdata/conformance/` 共享测试集（4 个合法 round-trip 夹具 + 16 个非法语法边界夹具），已接入全部 7 语言测试套件
  - `bench/run_bench.py` 跨语言编码/解码吞吐基准脚本（根目录支持 `make bench`）
  - C 内存与未定义行为检查：`c/Makefile` 与根目录 `Makefile` 新增 `test-c-asan`（AddressSanitizer + UndefinedBehaviorSanitizer），并接入 GitHub Actions CI
  - **新增 Xu 语言官方实现（`xu/`，`github.com/xulang-org/xun/xu`）**：完整支持 RFC-0001 / RFC-0002、20 种核心 Tag、自定义多行闭合符（`|SQL`/`|MD-`/`|MD+`）、`PB`/`PiB`、行尾 `#` 注释剥离、单缓冲区 `buf` + 字节偏移 `(lo, hi)` 零切片解析与 `O(N)` 缓冲编码，并接入 `make test-xu`、`bench_xu`（Decode **135.56 MB/s**、Encode **403.53 MB/s**）及 GitHub Actions CI

### Changed

- 跨语言语义对齐（7 语言无损往返一致）：
  - `!o` / `!x` / `!unix` 解码保留为 `Tagged`，确保 `encode(decode(src))` 无损往返，并统一通过 `unpack()` 与 `toNumber()` / `AsInt()` / `AsNumber()` 提取原生数值
  - 字符串编码统一采用无损双引号转义（取消 `stripSurroundingQuotes` 剥离行为，结构敏感字符串加引号或 `!s`）
  - 修复 Rust 解析器编译与对齐问题，补齐 `unpack()`、`Tagged::to_number()`、行尾 `#` 注释剥离、`ms` 时长校验及多行编码保留尾部换行
  - 补齐 Go `ParseDuration` `ms` 单位、`ParseSize` `PB`/`PiB` 单位、引号键名、多行块 chomp（`|-`/`|+`）及 `AsInt`/`AsNumber`/`Unpack`
  - 补齐根目录 `LICENSE`（MIT）、根目录 `Makefile` 统一测试/基准入口与 GitHub Actions CI 工作流（含 Go/Cargo 缓存与 C ASan 检查）
- 7 语言解析器与编码器性能优化（100.5 KiB 混合基准载荷全面提速）：
  - **C**：替换伪 arena 为 32KB 块式 bump arena，移除热路径 `<regex.h>` 改为纯 ASCII 校验器，`list_push`/`dict_put`/`split_lines` 改用几何倍增，修复 `xun_parse` / `split_top_level_commas` / `read_multiline` / `parse_quoted_prefix` 内存泄漏与越界读（ASan/UBSan 零错误零泄漏），补齐 `xun_parse_size_bytes` 对 `PB`/`PiB` 的支持（Decode **37.9x**、Encode **5.2x**）
  - **Rust**：零拷贝 `Line<'a>` 与切片解析，消除日期/时间/版本/UUID 临时 `Vec`，大字典惰性 `HashSet` 查重，单 `String` 缓冲区编码器（Decode **2.56x**、Encode **7.9x**）
  - **Go**：编码器新增 `map[string]any`/`[]any` 类型断言快路径，统一单 `strings.Builder` 与 `strconv.Append*` 零格式化分配输出（Decode **2.78x**、Encode **6.39x**）
  - **Java**：20+ 正则提升为静态常量，`HEX_LOWER`/`HEX_UPPER`/`INDENTS` 查表，单 `StringBuilder` 合并编码器（Decode **10.36x**、Encode **3.91x**）
  - **JavaScript**：前置编译正则、尺寸单位表、`INDENTS` 与 256 项十六进制查表，多行块复用预处理缩进与代码切片（Decode **1.41x**、Encode **2.32x**）
  - **Python**：预编译 20+ 模块级正则、`parse()` ASCII 快路径免复制整篇文档、多行切分改用字符串替换切分（Decode **2.48x**、Encode **4.83x**）
  - **Xu**：AOT 原生实现，重构为单 `buf` 字符串 Arena + 字节偏移 `(lo, hi)` + FNV-1a 键哈希与内联 ASCII UTF-8 单遍扫描，消除解析期短字符串切片/克隆风暴与重复 `split_tag`，编码器静态缩进表加无切片输出（Decode **135.56 MB/s** / **6.05x**、Encode **403.53 MB/s** / **2.31x**）
- README 新增 KDL（HCL 继任者）对比章节（9 维度横向对比）
- docs/ 目录新增 RFC 索引（`docs/README.md`）和设计哲学摘要
- `encode()` 在 7 个语言中保持**纯输出**：不自动加 `end`、不自动用内联对象（RFC Phase 1）

### Implementation Status

| 语言    | RFC-0001 | RFC-0002 | 测试用例 |
| :------ | :------- | :------- | :------- |
| JavaScript | ✅ | ✅ | 80 tests, 0 fail |
| Python     | ✅ | ✅ | 75 tests, 0 fail |
| Go         | ✅ | ✅ | 53 tests, 0 fail |
| Rust       | ✅ | ✅ | 58 tests, 0 fail |
| Java       | ✅ | ✅ | 59 tests, 0 fail |
| C          | ✅ | ✅ | 44 tests, 0 fail (ASan+UBSan pass) |
| Xu         | ✅ | ✅ | 27 checks, 0 fail |
| **Total**  | **7/7** | **7/7** | **396 tests** |

## [0.1.5] — 2026-09-29

### Added

- Java 与 C 解析器（与现有 4 语言对齐）
- 紧凑数组与块形式数组混用、`!s[]` 字符串数组块形式强制
- 解包辅助方法（unpack helpers）覆盖所有 20 种核心 tag
- 编码器自动剥除数字形态字符串外的双引号
- 官方媒体类型：`application/xun`（兼容 `text/xun`）

## [0.1.0] — 2025-08

### Added

- 初始规范发布：JavaScript / Python / Go / Rust 4 语言官方解析器
- 20 种核心类型 Tag（`!n`, `!i`, `!f`, `!s`, `!d`, `!t`, `!dt`, `!tz`, `!du`, `!sz`, `!ver`, `!uuid`, `!ip`, `!o`, `!x`, `!xb`, `!b`, `!b64`, `!c`, `!unix`）
- 严格 2 空格缩进规则
- `\|` ... `\|` 多行块定界语法
- VS Code / Vim / Sublime 语法高亮
- README 中英双语