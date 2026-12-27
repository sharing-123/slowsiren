"""Draws the still figures of the README from research/results, once for each GitHub theme."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
I, L, X = (json.loads((ROOT / "research" / "results" / f"{n}.json").read_text()) for n in ("internal", "terkunci", "eksplorasi"))
SANS, SERIF = "Figtree,Segoe UI,Helvetica,Arial,sans-serif", "Bodoni Moda,Didot,Bodoni MT,Georgia,serif"
THEMES = {
    "dark": {"card": "#0d1117", "edge": "#2b333c", "text": "#ece5d6", "muted": "#98a3ae", "brass": "#d3a557", "steel": "#8fb8dc", "bone": "#cfc8b8"},
    "light": {"card": "#faf8f3", "edge": "#d8d2c4", "text": "#14181f", "muted": "#58626c", "brass": "#8c6322", "steel": "#2f6390", "bone": "#a59c88"},
}  # fmt: skip


def save(name, theme, height, label, body):
    c = THEMES[theme]
    frame = f'<rect x="1" y="1" width="1198" height="{height - 2}" rx="10" fill="{c["card"]}" stroke="{c["edge"]}"/>'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}" role="img" aria-label="{label}">{frame}{body}</svg>\n'
    (ROOT / "assets" / f"{name}-{theme}.svg").write_text(svg, encoding="utf8", newline="\n")


def text(x, y, words, size, fill, family=SANS, anchor="start", extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{words}</text>'


def stats(theme, c):
    p, r, drive = I["primary"], I["resp"], I["stages"]["drive"]
    cards = [
        (f"+{r['est']:.0f} s", "mean wait, 2019 to 2026", "brass"), (f"{100 * p['raw_a']:.1f}%", "late in 2019", "steel"), (f"{100 * p['raw_b']:.1f}%", "late in 2026", "brass"),
        (f"{100 * drive['est'] / r['est']:.0f}%", "of the added time is driving", "text"), (f"{I['zip']['worse']} of {I['zip']['n']}", "ZIP codes got worse", "text"),
    ]  # fmt: skip
    body = ""
    for i, (value, label, hue) in enumerate(cards):
        body += text(120 + i * 240, 92, value, 50, c[hue], SERIF, "middle") + text(120 + i * 240, 130, label, 17, c["muted"], anchor="middle")
        body += f'<path d="M{i * 240} 44V136" stroke="{c["edge"]}"/>' if i else ""
    save("stats", theme, 172, ", ".join(f"{v} {label}" for v, label, _ in cards), body)


def change(theme, c):
    x = lambda v: 420 + (v + 2) * 27
    rows = [("New York, cardiac arrest", "known before registration", I["primary"], "brass"), ("Los Angeles, all medical calls", "preregistered", L["la"], "steel"),
            ("Cincinnati, cardiac arrest", "preregistered", L["cincinnati"], "text"), ("Cincinnati, all medical calls", "exploratory", X["cin_ems"]["late"], "text")]  # fmt: skip
    body = f'<path d="M{x(0)} 40V344" stroke="{c["muted"]}"/>' + "".join(text(x(v), 370, v, 15, c["muted"], anchor="middle") + (f'<path d="M{x(v)} 40V344" stroke="{c["edge"]}"/>' if v else "") for v in (0, 5, 10, 15))
    for i, (name, status, d, hue) in enumerate(rows):
        y, (e, lo, hi) = 72 + i * 76, (100 * d[k] for k in ("est", "lo", "hi"))
        body += text(385, y, name, 20, c["text"], anchor="end") + text(385, y + 23, status, 15, c["muted"], anchor="end")
        body += f'<path d="M{x(lo):.1f} {y}H{x(hi):.1f}" stroke="{c[hue]}" stroke-width="5" stroke-linecap="round"/><circle cx="{x(e):.1f}" cy="{y}" r="9" fill="{c[hue] if status == "preregistered" else c["card"]}" stroke="{c[hue]}" stroke-width="3"/>'
        body += text(1150, y + 6, f"{e:+.1f} ({lo:.1f} to {hi:.1f})".replace("-", "−"), 19, c["text"], anchor="end")
    save("change", theme, 392, "Adjusted change in the share of late arrivals, in percentage points with 95% intervals", body)


def stages(theme, c):
    body = "".join(f'<rect x="{230 + i * 170}" y="34" width="16" height="16" rx="3" fill="{c[h]}"/>' + text(254 + i * 170, 48, n, 17, c["text"]) for i, (n, h) in enumerate((("Dispatch", "steel"), ("Turnout", "bone"), ("Drive", "brass"))))
    for i, (year, k) in enumerate((("2019", "raw_a"), ("2026", "raw_b"))):
        x, y = 230, 84 + i * 82
        body += text(205, y + 38, year, 32, c["text"], SERIF, "end")
        for s, h in (("disp", "steel"), ("chute", "bone"), ("drive", "brass")):
            w = I["stages"][s][k] * 2
            body += f'<rect x="{x:.1f}" y="{y}" width="{w - 3:.1f}" height="56" rx="3" fill="{c[h]}"/>' + (text(x + w / 2, y + 36, f"{I['stages'][s][k]:.0f} s", 19, c["card"], anchor="middle", extra='font-weight="600"') if w > 45 else "")
            x += w
        body += text(x + 16, y + 38, f"{I['resp'][k]:.0f} s", 28, c["text"], SERIF)
    save("stages", theme, 260, "Mean seconds of dispatch, turnout and drive in New York in 2019 and 2026", body)


for t, colours in THEMES.items():
    for draw in (stats, change, stages):
        draw(t, colours)
