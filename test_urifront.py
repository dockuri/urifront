import tempfile
import unittest
from pathlib import Path

import dockuri_urifront as ui

KEY = "urn:demo:view:welcome:1"


class ProfileTest(unittest.TestCase):
    def setUp(self):
        self.item = {"title": "Welcome", "component": "hello"}
        self.reg = {
            "runtimeRef": "local:1",
            "locale": "en",
            "theme": "light",
            "layout": [KEY],
            "views": {KEY: self.item},
        }

    def resolve(self):
        return ui.resolve(
            self.reg,
            runtime="local:1",
            locale="en",
            namespace="demo",
            components={"hello": None, "contextual": tuple},
        )

    def test_context_and_order(self):
        other = "urn:demo:view:other:2"
        self.reg["views"][other] = {
            "title": "Two",
            "component": "contextual",
            "context": ["A"],
        }
        self.assertEqual(len(self.resolve().views), 1)
        self.reg["layout"].insert(0, other)
        first, second = self.resolve().views
        self.assertEqual((first.context, second.uri), (("A",), KEY))

    def test_inactive_definitions_also_validate(self):
        self.reg["views"]["urn:demo:view:unused:1"] = dict(self.item, src="script")
        self.assertRaises(ValueError, self.resolve)

    def test_closed_profile(self):
        for field, wrong in (
            ("layout", []),
            ("layout", [KEY] * 2),
            ("layout", [{}]),
            ("theme", "custom"),
            ("locale", "fr"),
            ("runtimeRef", "local:2"),
        ):
            with self.subTest(field=field):
                old = self.reg[field]
                self.reg[field] = wrong
                self.assertRaises(ValueError, self.resolve)
                self.reg[field] = old

    def test_component_contract(self):
        for wrong in (
            {"title": ""},
            {"title": "a" * 41},
            {"title": "\x00"},
            {"component": []},
            {"component": "contextual"},
            {"component": "remote"},
            {"context": []},
        ):
            self.reg["views"][KEY] = dict(self.item, **wrong)
            self.assertRaises(ValueError, self.resolve)

    def test_document(self):
        self.item["title"] = '<b>"hello"</b>'

        def document():
            return ui.render(
                self.resolve(),
                title="<Title>",
                header="",
                footer="",
                css="",
                content=lambda view: "",
                empty="<Empty>",
            )

        page = document()
        self.assertEqual(page, document())
        for part in (
            "&lt;b&gt;",
            "&lt;Title&gt;",
            "&lt;Empty&gt;",
            "default-src 'none'",
            'aria-controls="v0" checked',
            "@media print",
        ):
            self.assertIn(part, page)
        self.assertNotIn("<script", page)

    def test_bounds(self):
        keys = [f"urn:demo:view:v{i}:1" for i in range(65)]
        self.reg.update(views=dict.fromkeys(keys[:64], self.item), layout=keys[:32])
        self.assertEqual(len(self.resolve().views), 32)
        self.reg["layout"] = keys[:33]
        self.assertRaises(ValueError, self.resolve)
        self.reg.update(views=dict.fromkeys(keys, self.item), layout=keys[:1])
        self.assertRaises(ValueError, self.resolve)

    def test_bounded_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "data.json"
            src.write_bytes(b"{}")
            self.assertEqual(ui.read_json(src, 2), {})
            self.assertRaises(ValueError, ui.read_json, src, 1)
            for raw in (b'{"obj":{"x":1,"x":2}}', b"[NaN]", b'"\xff"'):
                src.write_bytes(raw)
                self.assertRaises(ValueError, ui.read_json, src)
