"""Build a script-free HTML document from a closed, local URIFront profile."""

import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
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
