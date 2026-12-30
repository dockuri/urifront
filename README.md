# URIFront

A local Python 3.10+ implementation of a draft URIFront profile. Resolve a JSON registry into an ordered layout and render one offline HTML document. A browser supplies radio navigation, keyboard controls and printing. No runtime dependencies or remote resolution.

Run `python -m pip install .` from the checkout, or import the module directly. Run `python -B -m unittest discover -v` for the offline tests.

## A minimal application

```python
import dockuri_urifront as ui

key = "urn:demo:view:welcome:1"
registry = {
    "runtimeRef": "urn:demo:runtime:1", "locale": "en", "theme": "light",
    "layout": [key], "views": {key: {"component": "hello", "title": "Welcome"}},
}
layout = ui.resolve(registry, runtime="urn:demo:runtime:1", namespace="demo",
                    locale="en", components={"hello": None})
print(ui.render(layout, title="Example", css="", header="", footer="",
                content=lambda view: "<p>Hello</p>", empty="No observations"))
```

## Input and trust

Use `ui.read_json(path)` to read UTF-8 data with a 100,000-byte default ceiling and duplicate key detection. A registry has 1–32 active views, at most 64 definitions and one theme from light, warm or dark. Each key follows `urn:<namespace>:view:<slug>:<positive version>`. The runtime and locale must match the application. Inactive definitions also undergo validation.

A component entry is either `None` or a trusted function that checks the required context array and returns its normalized fields. Invalid contexts should raise ValueError. Application code supplies styles, header, footer and view HTML. Escape data in those fragments. The renderer escapes document and view titles and the empty message. An empty fragment shows the empty message. Printing includes every selected view, so omit sensitive information before rendering.

This implementation covers a local draft profile. It does not contact a production Registry or execute code from a manifest.
