"""Offline event comparison and notice formatter. All times are Shanghai local."""
import argparse
import calendar
import html
import json
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Shanghai")
FIELDS = dict(start="开始", end="结束", place="地点", terms="报名条件", url="入口", city="城市", status="报名状态", deadline="截止")
STATES = {"open":"可申请", "waitlist":"候补", "closed":"报名关闭", "full":"已满", "cancelled":"取消", "unknown":"未核实"}


def selectable(e):
    return e.get("verified") is True and e.get("status") in ("open", "waitlist")


def local(value):
    dt = datetime.fromisoformat(value)
    return dt.astimezone(TZ) if dt.tzinfo else dt.replace(tzinfo=TZ)


def index(data):
    rows = {}
    for e in data["events"]:
        for field in ("id", "name", "city", "place", "start", "end", "terms", "summary", "source", "url"):
            if not isinstance(e.get(field), str) or not e[field].strip():
                raise ValueError(f"{e.get('id')} 缺少 {field}")
        u = urlsplit(e["url"])
        if u.scheme != "https" or not u.hostname or u.username or any(c.isspace() for c in e["url"]):
            raise ValueError("请提供完整 HTTPS 网址")
        if local(e["end"]) <= local(e["start"]):
            raise ValueError("结束时间须晚于开始时间")
        if e["id"] in rows and rows[e["id"]] != e:
            raise ValueError("同一 id 存在冲突，请核对 " + e["id"])
        if e.get("status", "unknown") not in STATES:
            raise ValueError("不支持的报名状态")
        if e.get("deadline"):
            local(e["deadline"])
        rows[e["id"]] = e
    return rows


def upcoming(rows, now):
    day = now.date()
    y, m = divmod(day.month + 1, 12)
    year, month = day.year + y, m + 1
    last = day.replace(year, month, min(day.day, calendar.monthrange(year, month)[1]))
    out = []
    for e in rows.values():
        start = local(e["start"]).date()
        if local(e["end"]) <= now or start > last:
            continue
        future = start >= day + timedelta(days=14)
        if not future or e.get("major") is True:
            e = dict(e, status=e.get("status", "unknown"), deadline=e.get("deadline", ""))
            if e["deadline"] and local(e["deadline"]) <= now and e["status"] in ("open", "waitlist"):
                e["status"] = "closed"
            out.append((future, e))
    return sorted(out, key=lambda pair: local(pair[1]["start"]))


def block(e, short=False):
    a, b = local(e["start"]), local(e["end"])
    date = f'{a.year}年{a.month}月{a.day}日（周{"一二三四五六日"[a.weekday()]}）'
    hours = a.strftime("%H:%M–") + b.strftime("%H:%M" if a.date() == b.date() else "%m月%d日 %H:%M")
    title = f'{e["name"]}（{e["city"]}）'
    state = STATES[e.get("status", "unknown")]
    if e.get("deadline"):
        state += local(e["deadline"]).strftime(" · %m月%d日 %H:%M截止")
    if short:
        return f'{title}\n{date} {hours}｜{e["place"]}\n{state}｜{e["terms"]}\n{e["url"]}'
    return (f'{title}\n日期：{date}\n时间：{hours}\n地点：{e["place"]}\n报名状态：{state}\n报名入口：{e["url"]}'
            f'\n活动简介：{e["summary"]} {e["terms"]}\n来源：{e["source"]}')


def report(items, old):
    groups = {"新增": [], "已有活动变更": [], "未来大型活动": [], "原页未核实": []}
    for future, e in items:
        prev = old.get(e["id"])
        changes = []
        if prev:
            for k, label in FIELDS.items():
                before, after = prev.get(k, ""), e.get(k, "")
                if k == "status":
                    before, after = STATES[before or "unknown"], STATES[after or "unknown"]
                if before != after:
                    changes.append(f"{label}：{before or '未列'} → {after or '未列'}")
        if prev and prev.get("verified") != e.get("verified"):
            changes.append("原页核实状态变化")
        if prev and not changes:
            continue
        group = "已有活动变更" if prev else ("未来大型活动" if future else "新增")
        if e.get("verified") is not True:
            group = "原页未核实"
        groups[group].append("\n".join([block(e), *changes]))
    return "\n\n".join(k + "\n\n" + "\n\n".join(v) for k, v in groups.items() if v) or "本次输入未发现新增或变更。"


def units(text):
    return len(text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-16-le")) // 2


def notice(data, items, limit):
    pages = []
    title = data.get("title") or "沪杭 AI 活动精选"
    page = title
    seen = set()
    for future, e in items:
        if e.get("selected") is not True:
            continue
        if not selectable(e):
            raise ValueError("活动未核实或已停止报名，请取消勾选 " + e["id"])
        prefix = "🗓 未来大型活动\n" if future and future not in seen else ""
        item = prefix + block(e, True)
        if units(page + "\n\n" + item) > limit:
            if seen:
                pages.append(page)
            page = title
            item = ("🗓 未来大型活动\n" if future else "") + block(e, True)
        page += "\n\n" + item
        seen.add(future)
    if not seen:
        raise ValueError("当前日期范围内无已选活动")
    intro = data.get("intro", "")
    if intro:
        if units(page + "\n\n" + intro) > limit:
            pages.append(page)
            page = intro
        else:
            page += "\n\n" + intro
    pages.append(page)
    if max(map(units, pages)) > limit:
        raise ValueError("单场或群介绍超限，请精简")
    return pages


def picker(items):
    escape = html.escape
    cards = []
    for future, e in items:
        if not selectable(e):
            continue
        label = ("未来预告 · " if future else "") + block(e, True).rsplit("\n", 1)[0]
        checked = " checked" if e.get("selected") is True else ""
        cards.append(f'<section><label><input type="checkbox" value="{escape(e["id"])}"{checked}>'
                     f'{escape(label)}\n{escape(e["summary"])}</label>'
                     f'<a href="{escape(e["url"])}" target="_blank" rel="noreferrer">查看活动 ↗</a></section>')
    return """<!doctype html><html lang="zh"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>AI活动雷达</title>
<style>body{max-width:680px;margin:auto;padding:20px;font:16px/1.65 system-ui;color:#172e37;background:#f6f6ef}
section{border-bottom:1px solid #ccd4cf;padding:16px 0}label{display:block;white-space:pre-line;cursor:pointer}
label:first-line{font-weight:bold}input{accent-color:teal;width:18px;height:18px;margin-right:10px}
a{color:teal}footer{position:sticky;bottom:0;background:#f6f6ef;padding:10px 0}textarea{width:98%}</style>
<h1>AI活动雷达</h1>勾选想去的场次，复制底部选择结果给助手。""" + "".join(cards) + """
<footer><output></output><textarea readonly aria-label="选择结果" onclick="this.select()"></textarea></footer>
<script>function update(){const ids=Array.from(document.querySelectorAll('input:checked'),x=>x.value)
document.querySelector('output').textContent='已选 '+ids.length+' 场'
document.querySelector('textarea').value=JSON.stringify(ids)}
document.addEventListener('change',update);update()</script></html>"""


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("file", type=Path)
    cli.add_argument("--previous", type=Path)
    cli.add_argument("--now", type=local)
    cli.add_argument("--mode", choices=["report", "notice", "pick"], default="report")
    cli.add_argument("--limit", type=int, default=1800)
    cli.add_argument("--ids", type=json.loads)
    args = cli.parse_args()
    data = json.loads(args.file.read_text(encoding="utf8"))
    items = upcoming(index(data), args.now or datetime.now(TZ))
    if args.mode == "report":
        print(report(items, index(json.loads(args.previous.read_text(encoding="utf8"))) if args.previous else {}))
    elif args.mode == "pick":
        print(picker(items))
    else:
        if args.ids is not None:
            if not isinstance(args.ids, list) or set(args.ids) - {e["id"] for _, e in items}:
                cli.error("请使用当前列表内的场次 ID 数组")
            for _, e in items:
                e["selected"] = e["id"] in args.ids
        print("\n\n──── 分条发送 ────\n\n".join(notice(data, items, args.limit)), end="")
