# study-log-cli

[![CI](https://github.com/kxzeal/study-log-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/kxzeal/study-log-cli/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

一个零第三方依赖的 Python 命令行学习打卡工具：记录每天学什么、学了多久，并统计今日、本周、本月和全部的学习时长。数据以 JSON 文件保存在本机，不联网、不上传。

## 功能特性

- **add**：添加学习记录（科目、时长 1–1440 分钟、日期默认今天且不允许未来日期、可选备注）。
- **list**：按日期、科目关键字筛选记录，支持 `--limit` 限制条数。
- **stats**：统计今日 / 本周（周一起算）/ 本月 / 全部的学习时长、次数、平均时长、连续打卡天数及各科目占比。
- **remove**：按记录 ID 删除。
- **export**：导出全部记录为 JSON 或 CSV。
- 仅使用 Python 标准库；写入采用临时文件 + 原子替换，避免半写入文件。
- 数据文件默认 `~/.study-log/records.json`，可用全局参数 `--data` 或环境变量 `STUDY_LOG_FILE` 覆盖。

## 运行环境

- Python 3.10 及以上（CI 在 3.10、3.11、3.12、3.13 上测试）。
- 无第三方依赖，也无需安装：克隆仓库后直接以模块方式运行。

## 快速开始

```bash
git clone https://github.com/kxzeal/study-log-cli.git
cd study-log-cli

# 可选：使用独立的演示数据文件，避免污染默认数据
export STUDY_LOG_FILE=./demo_records.json

python -m study_log --version
python -m study_log add "Python" 45 --note "unittest practice"
python -m study_log add "Linear Algebra" 30 --date 2026-12-30
python -m study_log add "Python" 60 --date 2026-12-30
python -m study_log list
python -m study_log stats --period week
python -m study_log export demo_export.csv --format csv
python -m study_log remove <ID>
```

Windows PowerShell 中设置环境变量使用 `$env:STUDY_LOG_FILE = ".\demo_records.json"`；不设置则使用默认数据文件。

## 使用示例

以下为实际运行输出：

```text
$ python -m study_log --version
study-log 1.0.0

$ python -m study_log list
ID        DATE          MIN  SUBJECT                 NOTE
a58b1700  2026-12-31     45  Python                  unittest practice
0d4799f5  2026-12-30     60  Python
d770d494  2026-12-30     30  Linear Algebra
3 record(s).

$ python -m study_log stats --period week
Period: week (2026-12-28 .. 2027-01-03)
Sessions: 3
Total: 135 min
Average: 45 min per session
Current streak: 2 day(s)
By subject:
  Python                105 min  (77.8%)
  Linear Algebra         30 min  (22.2%)

$ python -m study_log export demo_export.csv --format csv
Exported 3 record(s) to demo_export.csv (csv)
```

## 命令参考

| 命令 | 说明 |
| --- | --- |
| `python -m study_log add SUBJECT MINUTES [--date YYYY-MM-DD] [--note TEXT]` | 添加记录，日期默认今天，不能晚于今天 |
| `python -m study_log list [--date YYYY-MM-DD] [--subject TEXT] [--limit N]` | 按日期或科目关键字筛选，默认显示最近 20 条 |
| `python -m study_log stats [--period today\|week\|month\|all] [--date YYYY-MM-DD]` | 统计学习时长，`--date` 为周期参考日，默认今天 |
| `python -m study_log remove ID` | 删除指定记录 |
| `python -m study_log export OUTPUT [--format json\|csv]` | 导出全部记录，默认 JSON |
| `python -m study_log --version` | 查看版本 |
| `python -m study_log --data FILE <命令>` | 指定本次使用的数据文件 |

说明：`--date` 用于把统计周期固定到某一天，便于复现与测试；日期非法或命令出错时退出码为 2，并在标准错误输出原因。

## 数据格式

默认数据文件 `~/.study-log/records.json`：

```json
{
  "version": 1,
  "records": [
    {
      "id": "a58b1700",
      "date": "2026-12-31",
      "subject": "Python",
      "minutes": 45,
      "note": "unittest practice",
      "created_at": "2026-12-31T10:52:08+00:00"
    }
  ]
}
```

`version` 为数据格式版本；`id` 为 8 位十六进制随机串；`created_at` 为 UTC 时间。`export` 生成的 JSON 会额外包含 `exported_at` 字段。

## 测试

```bash
python -m unittest discover -s tests -v
```

测试覆盖输入校验、JSON 存储与原子写入、损坏文件处理、筛选与排序、周期边界（含闰年 2 月）、连续打卡、JSON/CSV 导出以及全部 CLI 子命令和错误退出码。当前共 51 个测试，预期结果为 `Ran 51 tests ... OK`。

## 项目结构

```text
study-log-cli/
├── README.md
├── LICENSE
├── CONTRIBUTING.md
├── CHANGELOG.md
├── study_log/
│   ├── __init__.py      # 版本号
│   ├── __main__.py      # python -m study_log 入口
│   ├── cli.py           # 参数解析与子命令
│   ├── storage.py       # 记录模型、校验与 JSON 持久化
│   └── stats.py         # 周期统计与连续打卡
├── tests/
│   ├── test_storage.py
│   ├── test_stats.py
│   └── test_cli.py
└── .github/
    ├── workflows/ci.yml
    ├── ISSUE_TEMPLATE/
    └── PULL_REQUEST_TEMPLATE.md
```

## 参与贡献

欢迎提交 Issue 与 Pull Request。请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)，其中说明了问题报告要求、分支与提交规范、测试与文档要求以及评审流程。

## 许可证

本项目基于 [MIT License](LICENSE) 发布，版权归 2026 Tan Jingke（GitHub: [@kxzeal](https://github.com/kxzeal)）所有。

## 作者

谭靖柯（GitHub: [@kxzeal](https://github.com/kxzeal)），长沙工业学院 24 计科 3 班。
