import tempfile
import unittest
from datetime import datetime, timedelta, timezone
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


CET = timezone(timedelta(hours=1))
NOW = datetime(2027, 1, 4, 12, 0, tzinfo=CET)


def offer(number, **changes):
    fields = {
        "offer_id": f"DEMO-{number}",
        "provider": f"Salon Testowy {number}",
        "service": "strzyżenie",
        "place": "Gdańsk, Wrzeszcz",
        "starts": datetime(2027, 1, 5, 15 + number, 0, tzinfo=CET),
        "ends": datetime(2027, 1, 5, 15 + number, 45, tzinfo=CET),
        "expires": NOW + timedelta(hours=number),
        "price_minor": 9000,
        "travel_minor": 2050,
    }
    return ui.Offer(**(fields | changes))


class OfferDialogTest(unittest.TestCase):
    """Fictitious providers only."""

    def setUp(self):
        self.start = ui.OfferDialog("DEMO-R", (offer(1), offer(2, travel_minor=0)))

    def say(self, *replies, now=NOW, dialog=None):
        dialog = dialog or self.start
        for text in replies:
            dialog = dialog.reply(text, now)
        return dialog

    def test_two_offers_show_the_whole_price(self):
        self.assertEqual(
            self.start.lines(NOW),
            [
                "1. Salon Testowy 1, strzyżenie, Gdańsk, Wrzeszcz, wt. 05.01.2027 "
                "16:00-16:45, razem 110,50 zł (usługa 90,00 zł + dojazd 20,50 zł)",
                "2. Salon Testowy 2, strzyżenie, Gdańsk, Wrzeszcz, wt. 05.01.2027 "
                "17:00-17:45, razem 90,00 zł",
                "Wybierz 1 lub 2. Inny termin: ZMIEŃ. Rezygnacja: ODWOŁAJ.",
            ],
        )

    def test_choice_needs_a_separate_yes(self):
        asked = self.say("1")
        self.assertEqual(asked.state, "CONFIRMING")
        self.assertIsNone(asked.selection())
        self.assertIn("razem 110,50 zł", asked.lines(NOW)[0])
        done = self.say(" Tak. ", dialog=asked)
        self.assertEqual(
            done.selection(),
            {
                "request_id": "DEMO-R",
                "offer_id": "DEMO-1",
                "total_minor": 11050,
                "currency": "PLN",
                "confirmed_at": "2027-01-04T12:00:00+01:00",
                "authorises_execution": False,
            },
        )
        self.assertIn("nie jest rezerwacja", " ".join(done.lines(NOW)))
        self.assertEqual(
            self.say("1", "nie", "druga", "tak").selection()["offer_id"], "DEMO-2"
        )

    def test_unclear_answers_never_choose(self):
        for text in ("", "tak", "3", "1 tak", "ok", "1 albo 2", "nie"):
            with self.subTest(text=text):
                dialog = self.say(text)
                self.assertEqual((dialog.state, dialog.chosen), ("CHOOSING", None))
                self.assertEqual(dialog.notice, "Nie rozumiem odpowiedzi.")
        for text in ("2", "ok", "tak ale później"):
            self.assertEqual(self.say("1", text).state, "CONFIRMING")

    def test_unknown_price_is_not_zero_and_cannot_be_chosen(self):
        for changes in ({"price_minor": None}, {"travel_minor": None}):
            dialog = ui.OfferDialog("DEMO-R", (offer(1, **changes), offer(2)))
            self.assertIn("cena nieznana", dialog.lines(NOW)[0])
            self.assertIn("Wybierz 2.", dialog.lines(NOW)[-1])
            self.assertEqual(self.say("1", "tak", dialog=dialog).state, "CHOOSING")

    def test_expiry_between_choice_and_yes(self):
        late = NOW + timedelta(hours=1)
        dialog = self.say("tak", now=late, dialog=self.say("1"))
        self.assertEqual((dialog.state, dialog.chosen), ("CHOOSING", None))
        self.assertEqual(dialog.lines(late)[0], "Ta oferta wygasła.")
        self.assertIn("(oferta wygasła)", dialog.lines(late)[1])
        gone = self.start.lines(NOW + timedelta(hours=2))[-1]
        self.assertEqual(gone, "Inny termin: ZMIEŃ. Rezygnacja: ODWOŁAJ.")

    def test_change_of_windows(self):
        for before in ((), ("1",), ("1", "tak")):
            with self.subTest(before=before):
                asked = self.say(*before, "zmień")
                self.assertEqual(self.say("nie", dialog=asked), self.say(*before))
                self.assertEqual(self.say("tak", dialog=asked).state, "CHANGING")
                done = self.say(" piątek po 15 ", dialog=asked)
                self.assertEqual(done.state, "CHANGE_REQUESTED")
                self.assertEqual(done.new_windows, "piątek po 15")
                self.assertIsNone(done.selection())
        self.assertEqual(self.say("zmień", "x" * 301).state, "CHANGING")

    def test_cancellation_needs_a_yes_and_is_only_a_request(self):
        chosen = self.say("1", "tak")
        asked = self.say("ODWOŁAJ", dialog=chosen)
        self.assertEqual(self.say("może", dialog=asked).state, "CANCELLING")
        self.assertEqual(self.say("nie", dialog=asked), chosen)
        done = self.say("tak", dialog=asked)
        self.assertEqual(done.state, "CANCEL_REQUESTED")
        self.assertIsNone(done.selection())
        self.assertIn("prośbę o odwołanie", done.lines(NOW)[0])
        self.assertEqual(self.say("1", "tak", dialog=done).state, "CANCEL_REQUESTED")

    def test_document_escapes_offers_and_sends_nothing(self):
        dialog = ui.OfferDialog("DEMO-R", (offer(1, provider="<script>x</script>"),))
        view = ui.View(KEY, "Oferty", "offers")
        page = ui.render(
            ui.Layout("pl", "light", (view,)),
            title="Oferty",
            css="",
            header="",
            footer="",
            content=lambda _: dialog.html(NOW),
            empty="Brak ofert",
        )
        self.assertIn("&lt;script&gt;", page)
        for part in ("<script", "<form", "<a "):
            self.assertNotIn(part, page)

    def test_invalid_offers(self):
        naive = datetime(2027, 1, 5, 16, 0)
        for changes in (
            {"offer_id": "a b"},
            {"provider": " "},
            {"service": "a\nb"},
            {"place": "a" * 81},
            {"starts": naive},
            {"ends": NOW},
            {"expires": NOW + timedelta(days=9)},
            {"price_minor": -1},
            {"price_minor": 90.0},
            {"travel_minor": True},
        ):
            with self.subTest(changes=changes):
                self.assertRaises(ValueError, offer, 1, **changes)
        for offers in ((), (offer(1), offer(1)), tuple(map(offer, (1, 2, 3, 4)))):
            self.assertRaises(ValueError, ui.OfferDialog, "DEMO-R", offers)
        self.assertRaises(ValueError, ui.OfferDialog, " ", (offer(1),))
        self.assertRaises(ValueError, self.start.reply, "1", naive)
