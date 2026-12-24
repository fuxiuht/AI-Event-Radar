import unittest
from scripts.discover import scan
from scripts.events import upcoming, report, picker, local, notice
from test_events import a, now, data


class RadarTests(unittest.TestCase):
    def test_scan(self):
        def fetch(url):
            if 'lianpu' in url:
                return '<title>安全验证</title>'
            if 'waytoagi' in url:
                return '<a href="/events/hz">杭州 AI</a><a href="/events/bj">北京</a>'
            return ('<a href="/e/1/?utm=1">上海</a><a href="/e/1/">上海 AI</a>'
                    '<a href="https://example.org/e/2/">外站</a>')
        result = scan(fetch)
        self.assertEqual(len(result["coverage"]), 4)
        self.assertIn("error", result["coverage"][2])
        self.assertEqual([x["text"] for x in result["candidates"]], ["上海 AI", "杭州 AI"])
        self.assertFalse(any(x["verified"] for x in result["candidates"]))

    def test_deadline(self):
        prev = {a["id"]: dict(a, deadline=now.isoformat())}
        items = upcoming(prev, now)
        self.assertIn("可申请 → 报名关闭", report(items, prev))
        self.assertNotIn(a["url"], picker(items))
        with self.assertRaises(ValueError):
            notice(data, items, 1800)

    def test_status(self):
        for status in ("unknown", "closed", "full", "cancelled"):
            self.assertNotIn(a["url"], picker([(False, dict(a, status=status))]))
        self.assertIn("候补", notice(data, [(False, dict(a, status="waitlist"))], 1800)[0])
