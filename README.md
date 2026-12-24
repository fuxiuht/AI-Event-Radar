# AI活动雷达

福秀的沪杭 AI 线下活动 Skill

从「这周去哪儿」到一条能直接贴进微信群的活动公告。默认上海优先、杭州补充，近 14 天看线下活动，未来两个月看大型预告。

**查新 → 核对报名页 → 对比上次清单 → 自己勾选 → 生成群公告**

## 安装

在有此仓库读取权限的电脑上执行以下命令。需要 GitHub CLI 登录，脚本使用 Python 3.10+ 标准库和系统时区数据。

```sh
gh repo clone fuxiuht/AI-Event-Radar "${CODEX_HOME:-$HOME/.codex}/skills/ai-event-radar"
```

重启 Codex，在新对话中输入

> 用 $ai-event-radar 查沪杭最近两周的 AI 线下活动，再看看两个月内有哪些大活动。对照我给的上期清单，新增放前面，满员或改期的单列，给我一个可以打钩的页面。

> 用 $ai-event-radar 只整理我勾选的场次。保留时间、地点、报名要求和完整链接，加上我给的群介绍和 Bonjour。控制在 1800 字内，再写一条适合 @所有人 的亮点摘要。

## 离线体验

在仓库根目录运行。示例活动和网址均为虚构，指定演示时间可复现跨年筛选。打开 pick.html，勾选后复制页底数组，替换最后一行的示例数组。

```sh
python3 scripts/events.py examples/events.json --now 2030-12-21
python3 scripts/events.py examples/events.json --now 2030-12-21 --mode pick > pick.html
python3 scripts/events.py examples/events.json --now 2030-12-21 --mode notice --ids '["demo-sh","demo-hz"]'
```

## 真实数据怎么用

- 由有联网能力的助手按 [SKILL.md](SKILL.md) 搜索点点、元宝、AIEventNow、联谱、Luma 和 WaytoAGI Events。运行 `python3 scripts/discover.py > candidates.json` 提取 AIEventNow、联谱和 WaytoAGI 公开列表链接。点点、元宝和 Luma 由助手补查。候选链接须逐一核实，详见 [核验清单](references/verify.md)、[运行手册](references/usage.md) 和 [早报模板](references/daily.md)。安装不会自动创建定时任务，不会打开微信或发消息。
- 参考 [示例清单](examples/events.json)。每个场次用稳定的 id，start 和 end 使用上海时间或带时区的 ISO 时间。terms 写票价、截止、审核、限额、入场要求等，source 记录证据。verified 仅在核实原页后设为 true，major 标记远期大会，selected 用于默认勾选。intro 可放群介绍和小程序路径。
- 把私人清单放在仓库外。用 `python3 scripts/events.py current.json --previous previous.json` 比对新增、时间、城市、场地、报名条件和链接。跨平台同场由助手先归并，冲突 id 会报错。勾选页只展示已核实且可申请或可候补的场次，需设置 status 为 open 或 waitlist。
- 公告按 UTF-16 单元预留换行长度，默认 1800，可用 --limit 调整。超过预算按完整场次拆分，分隔线不需复制。页面仅在本地运行，关闭后不保留勾选。
- 回归测试用 `python3 -m unittest discover -s tests`。
