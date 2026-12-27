"""Builds docs/evidence.json, docs/zips.json and docs/type.json from research/results and three public files.

python showcase/evidence.py zcta.geojson ATP_ideal.sdf
zcta.geojson: NYC Open Data pri4-ifjk. ATP_ideal.sdf: RCSB PDB ligand ATP. Needs shapely, fonttools and brotli.
"""

import json
import sys
from pathlib import Path

import pandas as pd
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "research" / "results"
I, L, X = (json.loads((R / f"{n}.json").read_text()) for n in ("internal", "terkunci", "eksplorasi"))
ci = lambda d, k=1: [round(k * d[x], 4) for x in ("est", "lo", "hi")]

# A shape for every ZIP code, on a plane that is 10 units wide.
geo = {f["properties"]["modzcta"]: shape(f["geometry"]) for f in json.loads(Path(sys.argv[1]).read_text())["features"] if f["properties"]["modzcta"] != "99999"}
table = pd.read_csv(R / "zip.csv", dtype={"zip": str}).set_index("zip")
x0, x1 = min(g.bounds[0] for g in geo.values()), max(g.bounds[2] for g in geo.values())
y0, y1 = min(g.bounds[1] for g in geo.values()), max(g.bounds[3] for g in geo.values())
k, squeeze = 10 / (x1 - x0), 1 / 0.7585  # one degree of latitude is longer than one of longitude at 40.7 north
zips = []
for z, g in sorted(geo.items()):
    g = g.simplify(0.0006)
    rings = [[[round((x - (x0 + x1) / 2) * k, 3), round((y - (y0 + y1) / 2) * k * squeeze, 3)] for x, y in p.exterior.coords[:-1]] for p in getattr(g, "geoms", [g]) if p.area > 2e-6]
    t = table.loc[z] if z in table.index else None
    zips.append({"z": z, "p": rings, **({} if t is None else {"a": round(t.late_2019, 4), "b": round(t.late_2026, 4), "n": [int(t.n_2019), int(t.n_2026)], "s": [round(t.resp_2019), round(t.resp_2026)]})})
(ROOT / "docs" / "zips.json").write_text(json.dumps(zips, separators=(",", ":")))

lines = Path(sys.argv[2]).read_text().splitlines()
atoms, bonds = int(lines[3][:3]), int(lines[3][3:6])
atp = {"atoms": [[float(v) for v in l.split()[:3]] + [l.split()[3]] for l in lines[4 : 4 + atoms]], "bonds": [[int(l[:3]) - 1, int(l[3:6]) - 1] for l in lines[4 + atoms : 4 + atoms + bonds]]}

late = lambda d: [round(100 * d["raw_a"], 1), round(100 * d["raw_b"], 1)]
rows = {(r["source"], r["baseline"]): r["fewer_per_1000"] for r in X["model"]["rows"]}
evidence = {
    "ny": {"late": late(I["primary"]), "change": ci(I["primary"], 100), "n": [I["primary"]["n_a"], I["primary"]["n_b"]], "mean": [round(I["resp"]["raw_a"]), round(I["resp"]["raw_b"])], "added": ci(I["resp"])},
    "cincinnati": {"late": late(L["cincinnati"]), "change": ci(L["cincinnati"], 100), "n": [L["cincinnati"]["n_a"], L["cincinnati"]["n_b"]], "added": ci(L["cincinnati_resp"])},
    "la": {"late": late(L["la"]), "change": ci(L["la"], 100), "n": [L["la"]["n_a"], L["la"]["n_b"]], "added": ci(L["la_resp"])},
    "gap": ci(L["L1_difference"], 100),
    "stages": {s: {"mean": [round(I["stages"][s]["raw_a"], 1), round(I["stages"][s]["raw_b"], 1)], "added": ci(I["stages"][s])} for s in ("disp", "chute", "drive")},
    "years": [[r["y"], round(r["disp"], 1), round(r["chute"], 1), round(r["drive"], 1), round(100 * r["late"], 1), r["n"]] for r in I["by_year"] if r["y"] >= 2015],
    "hours": [[round(100 * r["late"], 1) for r in I["hour_curve"] if r["y"] == y] for y in (2019, 2026)],
    "night": ci(I["hour"]["0"], 100), "afternoon": ci(I["hour"]["2"], 100),
    "zip": I["zip"], "held": [round(100 * v, 1) for v in I["load"]["held"].values()],
    "absorbed": round(100 * (1 - I["load"]["late_load_held"]["b"][0] / I["load"]["late_base"]["b"][0])),
    "model": {"minutes": round(X["model"]["minutes"]["est"], 2), "at10": [rows["Damdin 2025", 0.1], rows["O'Keeffe 2011", 0.1]]},
    "atp": atp,
}
(ROOT / "docs" / "evidence.json").write_text(json.dumps(evidence, separators=(",", ":")))

# The glyphs that stand in the scenes, in the JSON format of three.js.
font = TTFont(ROOT / "docs/vendor/fonts/bodoni-moda-latin-700-normal.woff2")
glyphs, cmap, out = font.getGlyphSet(), font.getBestCmap(), {}
for ch in "0123456789+−>. sOctNovDecA":
    if ord(ch) not in cmap:
        print("no glyph", ch)
        continue
    pen = DecomposingRecordingPen(glyphs)
    glyphs[cmap[ord(ch)]].draw(pen)
    o = []
    for op, a in pen.value:
        if op in ("moveTo", "lineTo"):
            o += [op[0], *a[0]]
        elif op == "qCurveTo":
            for i in range(len(a) - 1):
                end = a[-1] if i == len(a) - 2 else ((a[i][0] + a[i + 1][0]) / 2, (a[i][1] + a[i + 1][1]) / 2)
                o += ["q", *end, *a[i]]
        elif op == "curveTo":
            o += ["b", *a[2], *a[0], *a[1]]
    out[ch] = {"ha": glyphs[cmap[ord(ch)]].width, "o": " ".join(str(round(v)) if not isinstance(v, str) else v for v in o)}
box = font["head"]
(ROOT / "docs" / "type.json").write_text(json.dumps({"glyphs": out, "familyName": "Bodoni Moda", "resolution": font["head"].unitsPerEm, "underlineThickness": 50, "boundingBox": {"yMin": box.yMin, "yMax": box.yMax, "xMin": box.xMin, "xMax": box.xMax}}, separators=(",", ":")))
print({p.name: p.stat().st_size for p in (ROOT / "docs").glob("*.json")}, len(zips), sum("a" in z for z in zips), y1 - y0)
