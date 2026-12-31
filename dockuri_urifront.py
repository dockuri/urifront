"""Build a script-free HTML document from a closed, local URIFront profile."""

import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime
from html import escape
from pathlib import Path


def unique(pairs):
    """JSON object hook, including objects nested below the root."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON member")
        result[key] = value
    return result


def _reject_constant(_):
    raise ValueError("Invalid JSON number")


def read_json(path: str | Path, limit: int = 100_000):
    """Limit bytes before parsing, regardless of the advertised file size."""
    source = Path(path)
    if not source.is_file() or limit < 1:
        raise ValueError("Expected a bounded file")
    with source.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Input exceeds the size limit")
    return json.loads(
        raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=_reject_constant
    )


@dataclass(frozen=True)
class View:
    uri: str
    title: str
    component: str
    context: tuple[str, ...] = ()


@dataclass(frozen=True)
class Layout:
    locale: str
    theme: str
    views: tuple[View, ...]


def resolve(
    registry: dict,
    *,
    runtime: str,
    namespace: str,
    locale: str,
    components: Mapping[str, Callable | None],
) -> Layout:
    """Resolve all definitions before returning only the selected instances.

    A component maps to None for a plain view or to a trusted function that
    validates and normalizes its required context. Registry values are data.
    """
    if not isinstance(registry, dict) or set(registry) != {
        "runtimeRef",
        "locale",
        "theme",
        "layout",
        "views",
    }:
        raise ValueError("Unexpected registry shape")
    if registry["runtimeRef"] != runtime or registry["locale"] != locale:
        raise ValueError("Unsupported profile")
    if registry["theme"] not in ("light", "warm", "dark"):
        raise ValueError("Unsupported theme")
    order, definitions = registry["layout"], registry["views"]
    if not isinstance(order, list) or not 1 <= len(order) <= 32:
        raise ValueError("Expected 1 to 32 active views")
    if not isinstance(definitions, dict) or len(definitions) > 64:
        raise ValueError("Expected at most 64 definitions")
    if not all(isinstance(k, str) and k in definitions for k in order) or len(
        set(order)
    ) != len(order):
        raise ValueError("Unresolved or repeated view")
    pattern = re.compile(
        rf"urn:{re.escape(namespace)}:view:[a-z0-9-]{{1,36}}:[1-9][0-9]*"
    )
    views = {}
    for uri, definition in definitions.items():
        if (
            not isinstance(uri, str)
            or not pattern.fullmatch(uri)
            or not isinstance(definition, dict)
        ):
            raise ValueError("Invalid view")
        name, title = definition.get("component"), definition.get("title")
        if not isinstance(name, str) or name not in components:
            raise ValueError("Unknown component")
        if (
            not isinstance(title, str)
            or not title.strip()
            or len(title) > 40
            or not title.isprintable()
        ):
            raise ValueError("Invalid title")
        validator = components[name]
        fields = {"title", "component"}
        if validator is not None:
            fields.add("context")
        if set(definition) != fields:
            raise ValueError("Unexpected component fields")
        context = () if validator is None else tuple(validator(definition["context"]))
        views[uri] = View(uri, title, name, context)
    return Layout(locale, registry["theme"], tuple(views[k] for k in order))


def render(
    layout: Layout,
    *,
    title: str,
    css: str,
    header: str,
    footer: str,
    content: Callable[[View], str],
    empty: str,
) -> str:
    """Render native radio navigation. The application supplies trusted HTML
    fragments and styles. Only title, empty and registry labels are plain text.
    """
    tabs, rules, pages = [], [], []
    for i, view in enumerate(layout.views):
        label = escape(view.title)
        checked = " checked" if i == 0 else ""
        tabs.append(
            f'<input type="radio" name="page" id="t{i}" aria-controls="v{i}"{checked}>'
            f'<label for="t{i}">{label}</label>'
        )
        rules.append(f"#t{i}:checked~main>#v{i}{{display:block}}")
        body = content(view) or f'<section class="empty">{escape(empty)}</section>'
        pages.append(
            f'<div id="v{i}" role="region" aria-label="{label}"><h2>{label}</h2>{body}</div>'
        )
    return f"""<!doctype html>
<html lang="{escape(layout.locale)}"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title>
<style>
body>input{{position:absolute;opacity:0;width:1px;height:1px}}
body>input:focus-visible+label{{outline:3px solid currentColor}}
label{{cursor:pointer}}
main>div{{display:none}}
{css}
{"".join(rules)}
@media print{{main>div{{display:block!important}}body>input,label{{display:none!important}}}}
</style></head>
<body class="{escape(layout.theme)}">
{header}
{"".join(tabs)}
<main>{"".join(pages)}</main>
{footer}
</body></html>
"""


# Booking offers (Booking Bridge FBB-06). The dialog records what a person chose. It does
# not hold a slot, take a payment or contact a provider; those need their own executor.

_DAYS = ("pon.", "wt.", "śr.", "czw.", "pt.", "sob.", "niedz.")
_REPLIES = {
    "1": 0, "pierwsza": 0, "2": 1, "druga": 1, "3": 2, "trzecia": 2,
    "tak": "YES", "nie": "NO", "zmień": "CHANGE", "zmien": "CHANGE",
    "odwołaj": "CANCEL", "odwolaj": "CANCEL",
}  # fmt: skip


def _aware(value) -> bool:
    return isinstance(value, datetime) and value.utcoffset() is not None


def _amount(minor: int) -> str:
    return f"{minor // 100},{minor % 100:02d} zł"


@dataclass(frozen=True)
class Offer:
    """One offer of a provider. Amounts are PLN minor units; None means unknown, not free."""

    offer_id: str
    provider: str
    service: str
    place: str
    starts: datetime
    ends: datetime
    expires: datetime
    price_minor: int | None
    travel_minor: int | None = 0

    def __post_init__(self):
        if not isinstance(self.offer_id, str) or not re.fullmatch(
            r"[A-Za-z0-9_-]{1,64}", self.offer_id
        ):
            raise ValueError("Invalid offer identifier")
        for text in (self.provider, self.service, self.place):
            if (
                not isinstance(text, str)
                or not text.strip()
                or len(text) > 80
                or not text.isprintable()
            ):
                raise ValueError("Invalid offer text")
        if not all(map(_aware, (self.starts, self.ends, self.expires))):
            raise ValueError("Offer times need an offset")
        if not self.expires <= self.starts < self.ends:
            raise ValueError("Invalid offer interval")
        for minor in (self.price_minor, self.travel_minor):
            if minor is not None and (type(minor) is not int or minor < 0):
                raise ValueError("Invalid amount")

    @property
    def total_minor(self) -> int | None:
        if self.price_minor is None or self.travel_minor is None:
            return None
        return self.price_minor + self.travel_minor

    def available(self, now: datetime) -> bool:
        return self.total_minor is not None and now < self.expires

    def when(self) -> str:
        def day(value):
            return f"{_DAYS[value.weekday()]} {value:%d.%m.%Y}"

        end = "" if self.starts.date() == self.ends.date() else day(self.ends) + " "
        return f"{day(self.starts)} {self.starts:%H:%M}-{end}{self.ends:%H:%M}"

    def cost(self) -> str:
        if self.total_minor is None:
            return "cena nieznana, nie można wybrać"
        if not self.travel_minor:
            return f"razem {_amount(self.total_minor)}"
        return (
            f"razem {_amount(self.total_minor)} (usługa {_amount(self.price_minor)}"
            f" + dojazd {_amount(self.travel_minor)})"
        )

    def text(self) -> str:
        return f"{self.provider}, {self.service}, {self.place}, {self.when()}, {self.cost()}"


@dataclass(frozen=True)
class OfferDialog:
    """An immutable dialog about 1 to 3 offers for one request.

    CHOOSING -> CONFIRMING -> CHOSEN, and from any of them CHANGING -> CHANGE_REQUESTED or
    CANCELLING -> CANCEL_REQUESTED. The last two are requests, not completed effects. A
    provider who alters an offer needs a new dialog, so a yes always refers to a price
    that was shown.
    """

    request_id: str
    offers: tuple[Offer, ...]
    state: str = "CHOOSING"
    chosen: int | None = None
    confirmed_at: datetime | None = None
    new_windows: str | None = None
    before: str | None = None
    notice: str = ""

    def __post_init__(self):
        object.__setattr__(self, "offers", tuple(self.offers))
        if not isinstance(self.request_id, str) or not self.request_id.strip():
            raise ValueError("Expected a request identifier")
        if not 1 <= len(self.offers) <= 3 or len(
            {offer.offer_id for offer in self.offers}
        ) != len(self.offers):
            raise ValueError("Expected 1 to 3 different offers")

    def reply(self, text: str, now: datetime) -> "OfferDialog":
        """Apply one typed or spoken answer. An unclear answer changes only the notice."""
        if not _aware(now):
            raise ValueError("The clock needs an offset")
        same = replace(self, notice="Nie rozumiem odpowiedzi.")
        if self.state in ("CHANGE_REQUESTED", "CANCEL_REQUESTED"):
            return replace(self, notice="Ta rozmowa jest zakończona.")
        word = _REPLIES.get(" ".join(text.casefold().split()).strip(" .!"))
        if self.state == "CHANGING":
            if word == "NO":
                return replace(self, state=self.before, before=None, notice="")
            if word is not None or not 1 <= len(text.strip()) <= 300:
                return same
            return replace(
                self, state="CHANGE_REQUESTED", new_windows=text.strip(), notice=""
            )
        if self.state == "CANCELLING":
            if word == "YES":
                return replace(self, state="CANCEL_REQUESTED", notice="")
            if word == "NO":
                return replace(self, state=self.before, before=None, notice="")
            return same
        if word in ("CHANGE", "CANCEL"):
            state = "CHANGING" if word == "CHANGE" else "CANCELLING"
            return replace(self, state=state, before=self.state, notice="")
        if self.state == "CHOOSING" and type(word) is int and word < len(self.offers):
            if not self.offers[word].available(now):
                return replace(self, notice="Tej oferty nie można już wybrać.")
            return replace(self, state="CONFIRMING", chosen=word, notice="")
        if self.state == "CONFIRMING" and word == "NO":
            return replace(self, state="CHOOSING", chosen=None, notice="")
        if self.state == "CONFIRMING" and word == "YES":
            if not self.offers[self.chosen].available(now):
                return replace(
                    self, state="CHOOSING", chosen=None, notice="Ta oferta wygasła."
                )
            return replace(self, state="CHOSEN", confirmed_at=now, notice="")
        return same

    def selection(self) -> dict | None:
        """The confirmed choice for an executor, or None. It carries no authority."""
        if self.state != "CHOSEN":
            return None
        offer = self.offers[self.chosen]
        return {
            "request_id": self.request_id,
            "offer_id": offer.offer_id,
            "total_minor": offer.total_minor,
            "currency": "PLN",
            "confirmed_at": self.confirmed_at.isoformat(),
            "authorises_execution": False,
        }

    def lines(self, now: datetime) -> list[str]:
        """The current step as plain sentences for a message or for reading aloud."""
        result = [self.notice] if self.notice else []
        offer = None if self.chosen is None else self.offers[self.chosen]
        if self.state == "CHOOSING":
            for number, item in enumerate(self.offers, 1):
                gone = "" if now < item.expires else " (oferta wygasła)"
                result.append(f"{number}. {item.text()}{gone}")
            numbers = [
                str(n) for n, item in enumerate(self.offers, 1) if item.available(now)
            ]
            choice = f"Wybierz {' lub '.join(numbers)}. " if numbers else ""
            result.append(f"{choice}Inny termin: ZMIEŃ. Rezygnacja: ODWOŁAJ.")
        elif self.state == "CONFIRMING":
            result += [f"Wybierasz: {offer.text()}.", "Potwierdzasz? TAK / NIE"]
        elif self.state == "CHOSEN":
            result += [
                f"Wybrano: {offer.text()}.",
                "To jeszcze nie jest rezerwacja. Termin musi potwierdzić usługodawca.",
                "Inny termin: ZMIEŃ. Rezygnacja: ODWOŁAJ.",
            ]
        elif self.state == "CHANGING":
            result.append("Podaj nowy dzień i godziny albo NIE, aby wrócić.")
        elif self.state == "CANCELLING":
            result.append("Czy na pewno odwołać? TAK / NIE")
        elif self.state == "CHANGE_REQUESTED":
            result.append("Przyjęto prośbę o inny termin. Przygotujemy nowe oferty.")
        else:
            result.append(
                "Przyjęto prośbę o odwołanie. Potwierdzimy, gdy będzie gotowe."
            )
        return result

    def html(self, now: datetime) -> str:
        """An escaped fragment for `render(content=...)`. The page sends nothing itself."""
        return (
            '<section class="offers">'
            + "".join(f"<p>{escape(line)}</p>" for line in self.lines(now))
            + "</section>"
        )
