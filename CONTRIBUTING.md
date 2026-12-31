# 贡献指南（Contributing to study-log-cli）

感谢你愿意改进 study-log-cli！本项目是一个小型的 Python 标准库命令行工具，我们希望贡献流程简单、透明、可验证。

## 行为准则

参与本项目即表示同意尊重每一位贡献者：使用包容的语言，接受建设性的批评，聚焦于对项目最有利的事情，不进行人身攻击或骚扰。违反行为准则的事件可发送至 `13170368073@qq.com`，由维护者保密处理；维护者有权删除不当内容、拒绝贡献或暂时/永久禁止违规者参与。

## 报告问题（Issue）

提交 Issue 前请先搜索是否已有相同问题。请使用仓库的 Issue 模板：

- **Bug 报告**：写明操作系统、`python --version`、`python -m study_log --version`，给出完整复现命令、期望结果与实际结果（含报错），如有必要请附数据文件片段，并先移除个人信息。
- **功能请求**：说明使用场景、期望的输入输出和命令示例，不要求直接给出实现。
- **安全问题**：不要公开提交 Issue，请通过邮件私下联系维护者。

## 开发流程

1. 在 Issue 下评论说明你打算处理它，等待维护者确认或分配，避免重复劳动。
2. Fork 仓库并克隆到本地：`git clone https://github.com/<你的用户名>/study-log-cli.git`。
3. 从 `main` 创建语义清晰的分支：`feat/xxx`、`fix/xxx`、`docs/xxx`、`test/xxx`。
4. 编写代码并补充测试，本地运行全部测试直至通过。
5. 更新文档：README 的命令或示例有变化时同步修改；在 `CHANGELOG.md` 的 `[Unreleased]` 下添加一条说明。
6. 提交并推送到你的 Fork，然后向 `main` 发起 Pull Request。

```bash
git switch -c feat/streak-edge-cases
python -m unittest discover -s tests -v
git add .
git commit -m "feat(stats): handle streak across month boundaries"
git push origin feat/streak-edge-cases
```

## 代码规范

- 遵循 PEP 8：4 个空格缩进，单行不超过 100 个字符，模块、类、函数写清楚 docstring。
- 仅使用 Python 标准库；引入第三方依赖前请先开 Issue 讨论。
- 公共函数与类需要类型标注，文件顶部写 `from __future__ import annotations`。
- 用户输入校验使用 `ValidationError`，文件读写出错使用 `StorageError`，CLI 统一捕获 `StudyLogError` 并以退出码 2 结束。
- 面向用户的命令行输出使用英文，注释和文档使用中文或英文均可，但同一文件内保持一致。
- 不提交 `__pycache__`、本地数据文件（`records.json`、`demo_*.json`）或任何密钥、令牌、个人隐私信息。

## 提交信息规范

采用 Conventional Commits：`<类型>(<范围>): <祈使句摘要>`，摘要尽量控制在 50 个字符左右。

- 类型：`feat`、`fix`、`docs`、`test`、`refactor`、`chore`、`ci`。
- 范围：`cli`、`storage`、`stats`、`docs` 等，可省略。
- 示例：`fix(storage): reject empty record id`、`test(stats): add leap-year month case`。
- 一个提交只做一件事；正文说明“为什么改”以及关联的 Issue（如 `Refs #12`）。

## 测试要求

- 修复缺陷前先写一个能复现问题的失败测试，再提交修复。
- 新增子命令、参数或统计规则时，必须补充对应的 `unittest` 测试。
- 测试不得访问真实主目录或网络：使用 `tempfile.TemporaryDirectory()` 和 `--data` 参数隔离数据文件。
- 提交前运行：

```bash
python -m unittest discover -s tests -v
```

全部测试通过、CI 为绿色才可合并。CI 配置见 `.github/workflows/ci.yml`，它会在 Python 3.10–3.13 上执行同一命令并做一次命令行冒烟测试。

## 文档要求

- README 是用户手册：新增或修改命令、参数、输出格式时必须同步更新“快速开始”“使用示例”“命令参考”。
- 行为或数据格式变化写入 `CHANGELOG.md` 的 `[Unreleased]` 小节。
- 新增公开函数需有 docstring；复杂逻辑在代码中写明原因而不是复述代码。

## Pull Request 要求

发起 PR 时请按 `.github/PULL_REQUEST_TEMPLATE.md` 填写：

- 标题与提交信息风格一致，说明改动内容。
- 在描述中使用 `Closes #<Issue 编号>` 关联 Issue；无对应 Issue 的小改动请说明背景。
- 勾选检查清单：测试已通过、文档已更新、未包含敏感信息、改动范围聚焦。
- 输出或界面有变化时，附上修改前后的命令输出。
- 至少一名维护者评审通过且 CI 全部通过后，由维护者以 Squash 方式合并；评审意见需要逐条回复或修改，不接受无人响应的 PR。

## 发布流程

1. 确认 `main` 分支 CI 通过，确定版本号（语义化版本 `MAJOR.MINOR.PATCH`）。
2. 修改 `study_log/__init__.py` 中的 `__version__`，把 `CHANGELOG.md` 的 `[Unreleased]` 改为新版本并写上日期。
3. 打标签并推送：`git tag -a v1.1.0 -m "v1.1.0" && git push origin v1.1.0`。
4. 在 GitHub Releases 中根据 CHANGELOG 发布说明。

## 新贡献者入门任务

第一次参与可以从 `good first issue` 标签的任务开始，例如：

- 为 `stats` 增加 `--json` 输出，便于脚本处理；
- 为 `export` 增加按日期范围过滤的参数；
- 补充 README 的使用示例或修正文档错误；
- 为 `storage` 补充边界条件测试（如超长备注、损坏数据文件）。

任务清单见 Issues 页面；如果不确定如何开始，欢迎在 Issue 下提问，维护者会给出范围与验收标准。也欢迎在 Discussions 中提出新想法。
