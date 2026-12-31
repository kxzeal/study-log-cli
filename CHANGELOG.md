# Changelog

本文件记录 study-log-cli 的所有重要变更，格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循[语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

## [1.0.0] - 2026-12-31

### Added

- `add`、`list`、`stats`、`remove`、`export` 五个子命令，以及 `--version`、`--data` 全局参数。
- JSON 文件存储（默认 `~/.study-log/records.json`，可用 `STUDY_LOG_FILE` 覆盖），采用临时文件 + 原子替换写入。
- 输入校验：科目非空且不超过 60 字符、时长 1–1440 分钟、日期格式 `YYYY-MM-DD` 且不允许未来日期。
- 周期统计：今日、本周（周一起算）、本月、全部；包含平均时长、各科目占比与连续打卡天数。
- 导出 JSON 与 CSV。
- 51 个 `unittest` 测试，覆盖存储、统计、输入校验与 CLI 错误码。
- GitHub Actions CI（`.github/workflows/ci.yml`）：在 Python 3.10、3.11、3.12、3.13 上运行测试并做命令行冒烟测试。
- 文档：README、CONTRIBUTING、Issue 模板与 PR 模板。

[Unreleased]: https://github.com/kxzeal/study-log-cli/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/kxzeal/study-log-cli/releases/tag/v1.0.0
