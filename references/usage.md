# 运行手册

在私人工作目录运行，R 指向已安装的技能目录。首次执行去掉两处 --previous 和紧随其后的文件名。每轮另存新文件。

```sh
R="${CODEX_HOME:-$HOME/.codex}/skills/ai-event-radar"
python3 "$R/scripts/discover.py" --previous last-links.json > candidates.json
# 按 verify.md 逐项核对后，参照 examples/events.json 另存 current.json
python3 "$R/scripts/events.py" current.json --previous previous.json > report.txt
python3 "$R/scripts/events.py" current.json --mode pick > pick.html
python3 "$R/scripts/events.py" current.json --mode notice --limit 1800 --ids '["demo-sh"]' > notice.txt
```

候选文件的 coverage 记录每页解析到的链接数和错误，candidates 是去重后的线索，new_link 仅指上次未见该网址。返回码 2 可能表示没有解析到链接，先查错误。候选可能含旧活动、线上活动及其他主题，不能直接传给 events.py。

清单格式参见 [示例](../examples/events.json)。start、end 及可选 deadline 用 ISO 8601，如 2030-12-24T23:00+08:00。source 填主办方和核验来源。url 用完整 HTTPS 入口。status 可填 open、waitlist、full、closed、cancelled、unknown。仅 verified 为 true 且状态为 open 或 waitlist 的有效场次可选，截止时自动关闭。缺失关键字段的线索另存调查稿。

用户在本地网页勾选后复制数组，用该数组替换演示 ID。公告保留报名要求、群介绍和完整网址，亮点由助手另写。分条标记不复制。不要提交私人清单或生成文件。
