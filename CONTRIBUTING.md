# 参与 XUN 开发

本仓库向所有外部社区用户开放 Pull Requests，遵守 [XU GitHub 仓库管理规范](https://github.com/xulang-org/xulang-org/blob/main/.github/REPOSITORY_RULES.md)。涉及 Xu 实现时同时遵守 [XU 代码规范](https://github.com/xulang-org/xu/blob/main/.github/XU_CODING_STANDARDS.md)。

日常功能、修复和文档改进请先 Fork 本仓库，从 `dev` 建立任务分支并通过 PR 合回 `dev`；正式发布或独立维护变更按规范合入 `main`。

## 修改与验证

在仓库根目录按受影响的语言实现运行对应测试：

```sh
# 全部语言实现（需要对应工具链）
make test

# 按语言单独运行
make test-js
make test-python
make test-go
make test-rust
make test-java
make test-c
make test-c-asan
make test-xu
```

涉及语法规范、编码/解码语义或共享测试夹具（`testdata/`）的变更，请同步检查各语言实现的一致性并在 PR 中说明未运行的语言环境。

## 提交 PR

- PR 说明变更目的、涉及的语言实现、验证命令及结果、兼容性影响与回滚方式。
- 提交信息采用 `<type>(<scope>): <说明>` 格式，仅暂存明确路径，不提交本机配置、缓存或构建产物。
- 使用本人真实的 Git 作者身份，不通过工具或 agent 自动追加 `Co-authored-by:`。
