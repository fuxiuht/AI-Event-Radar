import unittest
import json
from pathlib import Path
from scripts.events import index, upcoming, report, notice, local, units, picker

data = json.loads(Path("examples/events.json").read_text(encoding="utf8"))
a, b = data["events"]
now = local("2030-12-21")


class EventTests(unittest.TestCase):
    def test_window(self):
        self.assertEqual([f for f, e in upcoming(index(data), now)], [False, True])
        self.assertEqual(upcoming({"a": a}, local(a["end"])), [])
        self.assertEqual(upcoming({"b": dict(b, major=False)}, now), [])
        self.assertEqual(upcoming({"b": b}, local("2030-10-31")), [])

    def test_changes(self):
        old = index(data)
        changed = dict(a, place="新场地")
        self.assertIn("新场地", report([(False, changed)], old))
        self.assertNotIn(a["name"], report([(False, a)], old))
        self.assertEqual(len(index({"events":[a, a]})), 1)
        with self.assertRaises(ValueError):
            index({"events":[a, changed]})

    def test_pages(self):
        items = [(False, a), (True, dict(b, selected=True))]
        pages = notice(data, items, 180)
        self.assertGreater(len(pages), 1)
        self.assertTrue(all(units(x) <= 180 for x in pages))
        for text in (a["url"], b["url"], data["intro"]):
            self.assertEqual("".join(pages).count(text), 1)
        self.assertEqual(units("🤠\n"), 4)

    def test_unverified(self):
        items = [(False, dict(a, verified=False))]
        self.assertNotIn(a["url"], picker(items))
        with self.assertRaises(ValueError):
            notice(data, items, 1800)
        self.assertNotIn("<script>bad", picker([(False, dict(a, name="<script>bad"))]))
