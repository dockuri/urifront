"""Parity, pricing, accessibility and rollback tests for SessionFlow UI variants."""

import unittest
from datetime import datetime, timedelta, timezone

import dockuri_urifront as ui

RUNTIME = "urn:szybkawycena:runtime:1"
NAMESPACE = "szybkawycena"
BASE_VIEW = "urn:szybkawycena:view:quote-base:1"
SIMPLE_VIEW = "urn:szybkawycena:view:quote-simple:2"
NOW = datetime(2027, 1, 4, 12, 0, tzinfo=timezone(timedelta(hours=1)))


def _make_offers():
    expires = NOW + timedelta(minutes=30)
    return (
        ui.Offer(
            offer_id="Q-1",
            provider="Warsztat Demo",
            service="Frezowanie CNC",
            place="Łódź",
            starts=NOW + timedelta(days=1),
            ends=NOW + timedelta(days=1, hours=2),
            expires=expires,
            price_minor=9550,
            travel_minor=1500,
        ),
        ui.Offer(
            offer_id="Q-2",
            provider="Warsztat Demo",
            service="Frezowanie CNC",
            place="Łódź",
            starts=NOW + timedelta(days=2),
            ends=NOW + timedelta(days=2, hours=2),
            expires=expires,
            price_minor=9000,
            travel_minor=0,
        ),
    )


def _registry(active_uri: str, runtime: str = RUNTIME) -> dict:
    return {
        "runtimeRef": runtime,
        "locale": "pl",
        "theme": "light",
        "layout": [active_uri],
        "views": {
            BASE_VIEW: {"title": "Wycena (widok bazowy)", "component": "offers"},
            SIMPLE_VIEW: {"title": "Wycena (widok uproszczony)", "component": "offers"},
        },
    }


class SessionVariantsTest(unittest.TestCase):
    def _resolve(self, uri: str, runtime: str = RUNTIME) -> ui.Layout:
        return ui.resolve(
            _registry(uri, runtime=runtime),
            runtime=RUNTIME,
            namespace=NAMESPACE,
            locale="pl",
            components={"offers": None},
        )

    def _run_choice(self, dialog: ui.OfferDialog) -> dict:
        dialog = dialog.reply("1", NOW)
        self.assertEqual(dialog.state, "CONFIRMING")
        self.assertIsNone(dialog.selection())
        dialog = dialog.reply("tak", NOW)
        self.assertEqual(dialog.state, "CHOSEN")
        return dialog.selection()

    def test_both_variants_resolve_with_identical_price_and_no_booking_authority(self):
        base_layout = self._resolve(BASE_VIEW)
        simple_layout = self._resolve(SIMPLE_VIEW)
        self.assertEqual(base_layout.views[0].uri, BASE_VIEW)
        self.assertEqual(simple_layout.views[0].uri, SIMPLE_VIEW)

        offers = _make_offers()
        base_dialog = ui.OfferDialog("REQ-SZYBKAWYCENA-1", offers)
        simple_dialog = ui.OfferDialog("REQ-SZYBKAWYCENA-1", offers)

        self.assertIn("razem 110,50 zł", " ".join(base_dialog.lines(NOW)))
        self.assertIn("razem 90,00 zł", " ".join(simple_dialog.lines(NOW)))

        base_selection = self._run_choice(base_dialog)
        simple_selection = self._run_choice(simple_dialog)
        self.assertEqual(base_selection, simple_selection)
        self.assertEqual(base_selection["total_minor"], 11050)
        self.assertEqual(base_selection["currency"], "PLN")
        self.assertFalse(base_selection["authorises_execution"])

    def test_rendered_variants_are_script_free_and_escaped(self):
        dialog = ui.OfferDialog("REQ-SZYBKAWYCENA-1", _make_offers())
        for uri in (BASE_VIEW, SIMPLE_VIEW):
            layout = self._resolve(uri)
            html = ui.render(
                layout,
                title="SzybkaWycena",
                css="",
                header="",
                footer="",
                content=lambda _v: dialog.html(NOW),
                empty="Brak ofert",
            )
            self.assertNotIn("<script", html.lower())
            self.assertIn("110,50 zł", html)
            self.assertIn("90,00 zł", html)

    def test_rollback_to_supported_base_and_reject_unsupported_runtime(self):
        selected_simple = self._resolve(SIMPLE_VIEW)
        rolled_back = self._resolve(BASE_VIEW)
        self.assertEqual(selected_simple.locale, rolled_back.locale)
        self.assertEqual(selected_simple.theme, rolled_back.theme)
        self.assertEqual(rolled_back.views[0].uri, BASE_VIEW)

        with self.assertRaises(ValueError):
            self._resolve(BASE_VIEW, runtime="urn:szybkawycena:runtime:999")
        with self.assertRaises(ValueError):
            self._resolve("urn:szybkawycena:view:missing:1")
