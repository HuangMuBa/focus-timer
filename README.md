# focus-timer

命令行番茄钟 / 专注计时器：自定义时长、带标签记录每次会话、随时查看统计。

## 功能

- `start` 开始计时：`--minutes` 自定义时长（默认 25 分钟），`--label` 给会话打标签
- 终端实时倒计时，结束响铃提醒；Ctrl-C 中断也会记录为未完成
- 每次会话追加记录到 JSONL 日志（默认 `~/.focus-timer.jsonl`，`--log` 可改）
- `stats` 统计：会话总数、完成数、总专注分钟、按标签拆分
- `--json` 结构化输出统计
- 零第三方依赖，Python 3.9+

## 安装 / 运行

无需安装，克隆后直接运行：

```bash
git clone <仓库地址>
cd focus-timer
python3 focus_timer.py --help
```

## 示例

```bash
# 经典 25 分钟番茄钟
python3 focus_timer.py start

# 50 分钟深度工作，带标签
python3 focus_timer.py start --minutes 50 --label 写代码

# 试跑 5 秒
python3 focus_timer.py start --seconds 5 --label 试跑

# 查看统计
python3 focus_timer.py stats
python3 focus_timer.py stats --json
```

统计输出示例：

```text
会话总数: 3（完成 2）
总专注时长: 50.00 分钟
  写代码: 35.00 分钟
  阅读: 15.00 分钟
```

日志为 JSONL，每行一条记录，可自行用脚本分析：

```json
{"label": "写代码", "planned_seconds": 1500, "actual_seconds": 1500.0, "completed": true, "started_at": "2026-12-31T05:00:00+00:00"}
```

## 测试

```bash
python3 -m unittest discover -s tests -v
```

测试注入假时钟验证计时逻辑，不需要真等。

## 许可证

MIT，见 [LICENSE](LICENSE)。
