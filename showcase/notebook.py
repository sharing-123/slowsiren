"""Writes slowsiren.ipynb and runs it, so the saved outputs always come from the code above them."""

import os
import sys
from pathlib import Path

import nbformat as nf
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parent.parent
REPO, SITE = "https://github.com/sharing-123/slowsiren", "https://sharing-123.github.io/slowsiren/"
RAW = "https://raw.githubusercontent.com/sharing-123/slowsiren/main/"
cells = []
md = lambda s: cells.append(nf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nf.v4.new_code_cell(s.strip()))
clip = lambda name, alt: f'<p align="center"><img src="{RAW}assets/{name}.webp" width="100%" alt="{alt}"></p>'

md(f"""{clip("banner", "Slow Siren, an hourglass between twelve tubes of sand and two ambulances")}

<p align="center"><a href="{SITE}">Live 3D page</a> &nbsp;·&nbsp; <a href="{REPO}">Repository</a> &nbsp;·&nbsp; <a href="{REPO}#what-this-does-not-show">Limits</a></p>

# Slow Siren

In New York City an ambulance now takes more than a minute longer to reach a person in cardiac arrest than it did in 2019. This notebook downloads the public records, finds the stage in which the minute was lost, and shows how to ask the same of any city.

Choose Runtime and then Run all. Most of the time goes to the download from NYC Open Data, which takes about a minute and longer on a slow connection.""")
md("## The live page\n\nScroll inside the frame. In the scene with the map you can point at a ZIP code or type one.")
code(f'from IPython.display import IFrame\n\nIFrame("{SITE}", width="100%", height=700)')
md("## 1. Set up")
code(f"""try:
    import slowsiren
except ImportError:
    %pip install -q git+{REPO}
    import slowsiren

import http.client
import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import matplotlib.pyplot as plt
import pandas as pd

from slowsiren import Stage, split

INK, PANEL, BONE, MUTED, BRASS, STEEL = "#090b0e", "#0d1117", "#ece5d6", "#98a3ae", "#d3a557", "#8fb8dc"
plt.rcParams.update({{
    "figure.facecolor": INK, "axes.facecolor": PANEL, "savefig.facecolor": INK, "axes.edgecolor": "#2b333c",
    "text.color": BONE, "axes.labelcolor": BONE, "xtick.color": MUTED, "ytick.color": MUTED, "font.size": 11,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left", "axes.titlesize": 14, "figure.dpi": 110,
}})
print("slowsiren", slowsiren.__version__)""")
md("""## 2. Fetch the calls

The city publishes one row for every medical incident. We ask for calls that were classed as cardiac arrest from start to finish, in January to September of 2019 and 2026, with a response time that the city itself marks as valid. The rows hold no names and no addresses. They stay in memory and are not saved in this notebook.""")
code("""def fetch(month):
    start = pd.Timestamp(month)
    where = (
        "initial_call_type='ARREST' AND final_call_type='ARREST' AND valid_incident_rspns_time_indc='Y' AND reopen_indicator!='Y' "
        f"AND incident_datetime >= '{start.isoformat()}' AND incident_datetime < '{(start + pd.DateOffset(months=1)).isoformat()}'"
    )
    columns = "incident_datetime,first_assignment_datetime,first_activation_datetime,first_on_scene_datetime,borough,zipcode"
    query = urllib.parse.urlencode({"$select": columns, "$where": where, "$limit": 50000})
    for attempt in range(6):  # a weak connection can drop a reply
        try:
            with urllib.request.urlopen(f"https://data.cityofnewyork.us/resource/76xm-jjuj.csv?{query}", timeout=90) as reply:
                return pd.read_csv(reply, dtype={"zipcode": str})
        except (OSError, http.client.HTTPException):
            time.sleep(5 * attempt)
    raise RuntimeError("NYC Open Data could not be reached. Please run this cell again later.")

months = [f"{year}-{month:02d}-01" for year in (2019, 2026) for month in range(1, 10)]
with ThreadPoolExecutor(3) as pool:
    calls = pd.concat(pool.map(fetch, months), ignore_index=True)
for c in calls.columns[:4]:
    calls[c] = pd.to_datetime(calls[c])
calls.groupby(calls.incident_datetime.dt.year.rename("year")).size().rename("calls").to_frame()""")
md(f"""## 3. Split the added time

{clip("road", "Two ambulances on two roads, one for 2019 and one for 2026")}

A response has three legs. Somebody assigns a crew, the crew gets moving, and the crew drives. `split` measures how much each leg added. It then divides that amount into the part that arose like for like, meaning the same borough, hour and kind of day, and the part that came from calls shifting to places with longer drives.""")
code("""stages = [
    Stage("dispatch", "incident_datetime", "first_assignment_datetime"),
    Stage("turnout", "first_assignment_datetime", "first_activation_datetime"),
    Stage("drive", "first_activation_datetime", "first_on_scene_datetime"),
]
result = split(calls, stages, 2019, 2026, by=["borough", "hour", "weekend"])
print(result)""")
code("""rows = pd.DataFrame(result.stages)
fig, ax = plt.subplots(figsize=(9, 3.2))
left = [0, 0]
for _, r in rows.iterrows():
    colour = {"dispatch": STEEL, "turnout": BONE, "drive": BRASS}[r["name"]]
    ax.barh([1, 0], [r.before, r.after], left=left, color=colour, label=r["name"], height=0.62, edgecolor=INK, linewidth=2)
    left = [left[0] + r.before, left[1] + r.after]
for y, v in zip([1, 0], left):
    ax.text(v + 6, y, f"{v:.0f} s", va="center", fontsize=15, color=BONE)
ax.set(yticks=[1, 0], yticklabels=["2019", "2026"], xlim=(0, 450), xlabel="Mean seconds from the call to the first ambulance", title="Nearly all of the added time is driving")
ax.legend(ncol=3, frameon=False, loc="upper right", bbox_to_anchor=(1, 1.2))
plt.show()""")
md("The paper adjusts for ZIP code and hour in a regression and finds the same picture, 79.3 added seconds of which 72.8 were spent driving.")
md("""## 4. Every hour of the day

If traffic alone were to blame, the small hours should have been spared. They were not.""")
code("""seconds = (calls.first_on_scene_datetime - calls.incident_datetime).dt.total_seconds()
late = (seconds > 480).groupby([calls.incident_datetime.dt.year, calls.incident_datetime.dt.hour]).mean().unstack(0) * 100
fig, ax = plt.subplots(figsize=(9, 3.6))
for year, colour in ((2019, STEEL), (2026, BRASS)):
    ax.plot(late.index, late[year], color=colour, linewidth=3, marker="o", markersize=4)
    ax.text(23.4, late[year].iloc[-1], year, color=colour, va="center", fontsize=14)
ax.fill_between(late.index, late[2019], late[2026], color=BRASS, alpha=0.08)
ax.set(ylim=(0, 36), xticks=range(0, 24, 3), xlabel="Hour of the day", ylabel="Later than 8 minutes, %", title="Late arrivals by hour")
plt.show()""")
md(f"""## 5. Other cities

{clip("cities", "Three glass cylinders, two of them filling with brass grains")}

Two comparisons were registered on the [Open Science Framework](https://osf.io/hmsvr) before their data were opened. The New York result was known by then, so it does not count as preregistered. The table holds the estimates of the paper.""")
code(f"""def results(name):
    return json.load(urllib.request.urlopen("{RAW}research/results/" + name + ".json"))

known, locked = results("internal"), results("terkunci")
table = pd.DataFrame({{
    "New York, cardiac arrest": known["primary"],
    "Los Angeles, all medical calls": locked["la"],
    "Cincinnati, cardiac arrest": locked["cincinnati"],
}}).T[["n_a", "n_b", "raw_a", "raw_b", "est", "lo", "hi"]]
table[["raw_a", "raw_b", "est", "lo", "hi"]] *= 100
table.columns = ["calls 2019", "calls 2026", "late 2019, %", "late 2026, %", "change, points", "95% from", "95% to"]
table.astype(float).round(1).astype({{"calls 2019": int, "calls 2026": int}})""")
md("""Los Angeles slowed and Cincinnati did not. The records of Los Angeles do not name the complaint, so its row covers every medical call.""")
md("""## 6. Your own city

Any table works if it has one row per call and a column for each time stamp. The example below is synthetic. Its drives were made 40 seconds longer in the second period, and more of its calls were moved to a distant zone, so the right answer is known.""")
code(f"""example = pd.read_csv("{RAW}examples/calls.csv")
print(split(
    example,
    [Stage("dispatch", "created", "assigned"), Stage("turnout", "assigned", "rolling"), Stage("drive", "rolling", "arrived")],
    2019, 2026, by=["zone"],
))""")
md("The like for like column recovers the 40 seconds that were built in, within sampling error. The rest is the shift towards the distant zone. A plain comparison of means would have blamed the crews for all of it.")
md(f"""## 7. What this does not show

- The New York file covers ambulances. Fire engines often come first and may carry a defibrillator.
- The codes record a suspected arrest and nobody confirmed it here.
- The starting point of each ambulance is not public, so slower streets and longer distances cannot be told apart.
- Survival was not measured.

The [repository]({REPO}) holds the protocol, the code and every estimate.""")

nb = nf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}, "colab": {"name": "slowsiren.ipynb", "toc_visible": True}})
for i, cell in enumerate(nb.cells):
    cell["id"] = f"cell-{i:02d}"
if "--local" in sys.argv:  # before the repository is public, read the files from this folder
    originals = [c.source for c in nb.cells]
    for c in nb.cells:
        if c.cell_type == "code":
            c.source = c.source.replace(RAW, ROOT.as_uri() + "/")
os.environ["PYTHONPATH"] = str(ROOT / "src")
NotebookClient(nb, timeout=2400, resources={"metadata": {"path": str(ROOT)}}).execute()
if "--local" in sys.argv:
    for c, source in zip(nb.cells, originals, strict=True):
        c.source = source
for c in nb.cells:
    c.metadata.pop("execution", None)
nf.write(nb, ROOT / "slowsiren.ipynb")
print("saved", sum(len(c.get("outputs", [])) for c in nb.cells), "outputs", [o for c in nb.cells for o in c.get("outputs", []) if o.output_type == "error" or o.get("name") == "stderr"])
