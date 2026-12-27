<p align="center"><a href="https://sharing-123.github.io/slowsiren/"><picture><source media="(prefers-color-scheme: light)" srcset="assets/banner-light.webp"><img src="assets/banner.webp" width="100%" alt="Slow Siren, a brass hourglass between twelve tubes of sand and two ambulances on their roads"></picture></a></p>

<h1 align="center">Slow Siren</h1>

<p align="center"><em>New York ambulances now need over a minute longer to reach a cardiac arrest, and nearly all of that minute is spent on the road.</em></p>

<p align="center">
  <a href="https://sharing-123.github.io/slowsiren/"><img src="https://img.shields.io/badge/Live-3D_page-d3a557?style=for-the-badge&labelColor=0d1117" alt="Live 3D page"></a>
  <a href="https://colab.research.google.com/github/sharing-123/slowsiren/blob/main/slowsiren.ipynb"><img src="https://img.shields.io/badge/Open_in-Colab-d3a557?style=for-the-badge&labelColor=0d1117&logo=googlecolab&logoColor=d3a557" alt="Open the notebook in Colab"></a>
  <a href="https://github.com/sharing-123/slowsiren/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/sharing-123/slowsiren/ci.yml?branch=main&style=for-the-badge&label=Tests&labelColor=0d1117&color=3f6b8f" alt="Tests"></a>
  <a href="https://pypi.org/project/slowsiren/"><img src="https://img.shields.io/pypi/v/slowsiren?style=for-the-badge&label=PyPI&labelColor=0d1117&color=d3a557" alt="slowsiren on PyPI"></a>
  <a href="https://doi.org/10.5281/zenodo.25680631"><img src="https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25680631-3f6b8f?style=for-the-badge&labelColor=0d1117" alt="DOI 10.5281/zenodo.25680631"></a>
  <a href="https://osf.io/hmsvr"><img src="https://img.shields.io/badge/OSF-hmsvr-3f6b8f?style=for-the-badge&labelColor=0d1117" alt="Registration on OSF"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-3f6b8f?style=for-the-badge&labelColor=0d1117" alt="MIT licence"></a>
</p>

<p align="center"><a href="#install">Install</a> &nbsp;·&nbsp; <a href="#the-problem">Problem</a> &nbsp;·&nbsp; <a href="#what-we-found">Findings</a> &nbsp;·&nbsp; <a href="#how-the-split-works">Method</a> &nbsp;·&nbsp; <a href="#what-this-does-not-show">Limits</a> &nbsp;·&nbsp; <a href="#reproduce-it">Reproduce</a> &nbsp;·&nbsp; <a href="#cite">Cite</a></p>

<picture>
  <source media="(prefers-color-scheme: light)" srcset="assets/stats-light.svg">
  <img src="assets/stats-dark.svg" width="100%" alt="The mean wait grew by 79 seconds. Late arrivals rose from 9.5% to 24.7%. Driving made up 92% of the added time. All 154 ZIP codes with enough calls got worse.">
</picture>

<p align="center"><a href="https://sharing-123.github.io/slowsiren/"><img src="assets/journey.webp" width="100%" alt="One continuous dive from an hourglass through the city, a clock, an ambulance and a chest down to a molecule of ATP"></a></p>
<p align="center"><sub>One dive from the city to the molecule. Sand, grains, towers and roads are drawn from the <a href="research/results">published estimates</a>. <a href="https://sharing-123.github.io/slowsiren/">Take it yourself</a>.</sub></p>

## Install

```bash
pip install slowsiren
```

Give it a table with one row per call and a column for each time stamp.

```bash
slowsiren examples/calls.csv \
  --stage dispatch=created:assigned --stage turnout=assigned:rolling --stage drive=rolling:arrived \
  --before 2019 --after 2026 --by zone
```

```text
2019 to 2026: 3,000 and 3,000 calls
mean response 317 s to 380 s, change +62.9 s (95% CI +59.0 to +66.9)
later than 480 s: 3.4% to 12.8%, change +9.3 points (95% CI +8.0 to +10.7)

stage           change, s  like for like   case mix    share
dispatch             -0.3           -0.2       -0.1      -0%
turnout              -0.1           -0.1       -0.0      -0%
drive               +63.3          +37.8      +25.5     101%
warning: only months 1, 2, 3, 4, 5, 6, 7, 8, 9 are present in both years, so only those are compared
```

These calls are synthetic. Their drives were made 40 seconds longer, and more of them come from a distant zone in 2026. The split recovers both. The same works in Python.

```python
from slowsiren import Stage, load, split

stages = [Stage("dispatch", "created", "assigned"), Stage("turnout", "assigned", "rolling"), Stage("drive", "rolling", "arrived")]
print(split(load("examples/calls.csv", stages), stages, 2019, 2026, by=["zone"]))
```

The command warns you when the two periods may not be comparable, for instance when the share of usable calls shifts, when the number of calls jumps, or when a stratum appears in one period only.

## The problem

Ambulances are getting slower, and most reports stop there. A single average cannot tell a dispatcher who waits for a free crew from a crew that sits in traffic. It also moves when the calls themselves move to another part of town.

We took the public dispatch records of New York City and followed every call that was treated as a cardiac arrest from the moment it was logged to its closure. Then we asked which leg of the journey had grown, and whether other cities had seen the same.

## What we found

<table>
<tr>
<td width="50%"><img src="assets/years.webp" width="100%" alt="Twelve glass tubes fill with sand to the mean response of each year"><br><sub><i>The years.</i> The mean response stood at 296 seconds in 2015 and 393 in 2026. Since the middle of 2020 it has grown by about 18 seconds a year.</sub></td>
<td width="50%"><img src="assets/road.webp" width="100%" alt="Two ambulances drive the same road, and the one of 2026 arrives later"><br><sub><i>The road.</i> Driving took 73 seconds more. Assigning a crew took 7 more, and crews left as fast as before.</sub></td>
</tr>
<tr>
<td><img src="assets/map.webp" width="100%" alt="The ZIP codes of New York rise from their level of 2019 to that of 2026"><br><sub><i>The map.</i> Late arrivals rose in all 154 ZIP codes with at least 20 calls in both years. The map draws the 152 that have a public outline.</sub></td>
<td><img src="assets/clock.webp" width="100%" alt="A clock with bars for each hour in 2019 and 2026"><br><sub><i>The hours.</i> The rise was 18.0 points in the afternoon and still 10.9 after midnight, when streets are quiet.</sub></td>
</tr>
<tr>
<td><img src="assets/cities.webp" width="100%" alt="Glass cylinders fill with one brass grain for each added second"><br><sub><i>The cities.</i> One grain for each added second. Los Angeles gained 60. The change in Cincinnati was close to zero.</sub></td>
<td><img src="assets/heart.webp" width="100%" alt="A heart above one thousand beads, of which one hundred are lit"><br><sub><i>The odds.</i> A model and not an observation. Earlier studies would translate the longer wait into 7 to 23 fewer survivors per 1,000 treated patients.</sub></td>
</tr>
<tr>
<td><img src="assets/chest.webp" width="100%" alt="A translucent chest with the heart inside a brass ring"><br><sub><i>The patient.</i> One arrest in ten waited more than 8 minutes in 2019, and one in four in 2026.</sub></td>
<td><img src="assets/atp.webp" width="100%" alt="A molecule of ATP lets go of its last phosphate"><br><sub><i>The molecule.</i> Without blood flow the heart spends ATP faster than it can restore it. This scene is a drawing.</sub></td>
</tr>
</table>

<picture>
  <source media="(prefers-color-scheme: light)" srcset="assets/stages-light.svg">
  <img src="assets/stages-dark.svg" width="100%" alt="In New York dispatch grew from 26 to 32 seconds, turnout stayed at 17 and driving grew from 270 to 343">
</picture>

The number of calls and the share that had to wait for a free crew explain about 15% of the rise in late arrivals.

<picture>
  <source media="(prefers-color-scheme: light)" srcset="assets/change-light.svg">
  <img src="assets/change-dark.svg" width="100%" alt="The share of late arrivals rose by 15.3 points in New York, 10.8 in Los Angeles and 1.6 in Cincinnati">
</picture>

Filled circles were registered on the [Open Science Framework](https://osf.io/hmsvr) before anybody opened the data. Open circles were not, and that includes the main result for New York.

| January to September | 2019 | 2026 | Adjusted change (95% CI) |
|---|---|---|---|
| New York, arrests reached after 8 minutes | 9.5% | 24.7% | 15.3 points (13.9 to 16.7) |
| New York, mean response | 313 s | 392 s | 79.3 s (72.0 to 86.6) |
| Los Angeles, all medical calls after 8 minutes | 10.0% | 20.7% | 10.8 points (10.1 to 11.6) |
| Cincinnati, arrests after 8 minutes | 1.8% | 2.3% | 1.6 points (−0.7 to 4.0) |
| New York minus Cincinnati | | | 13.7 points (11.0 to 16.3) |

San Francisco was examined and set aside. The number of its highest-priority calls had grown by two thirds, so the two years no longer described the same patients.

### Try the map

<a href="https://sharing-123.github.io/slowsiren/"><img src="assets/touch.webp" width="100%" alt="A pointer moves over the map and the page shows the late share of each ZIP code"></a>

Point at a ZIP code on the [live page](https://sharing-123.github.io/slowsiren/), or type one, and it tells you how often help came late there in both years.

## How the split works

```mermaid
%%{init: {"theme": "base", "themeVariables": {"primaryColor": "#131a22", "primaryTextColor": "#ece5d6", "primaryBorderColor": "#d3a557", "lineColor": "#8a94a0", "fontFamily": "Georgia"}}}%%
flowchart LR
    A[One row per call] --> B[Seconds in each stage]
    B --> C[Group by place and hour]
    C --> D[Like for like<br>same group, longer stage]
    C --> E[Case mix<br>more calls in slow groups]
    D & E --> F[The sum equals the<br>change in the mean]
```

The mean response is the sum of its stages, so its change is the sum of their changes. Inside each stage the change is divided a second time. One part arises within groups of similar calls, and the other arises because calls moved between groups. Both parts use the average of the two periods as weights, which makes the split exact and gives the same answer when the periods trade places. Intervals come from resampled calls.

## What this does not show

- The New York file covers ambulances. Fire engines often arrive first and can bring a defibrillator, so the delay to the first shock may be smaller.
- The main result for New York was known before the study was registered. Only the comparisons with Cincinnati and Los Angeles are confirmatory.
- The codes record a suspected arrest. Nobody confirmed the diagnosis here.
- The records of Los Angeles do not name the complaint, so they cover every medical call.
- Cincinnati had few arrests. A rise of up to 4.0 points cannot be ruled out there, and its drives for all medical calls did grow by 14 seconds.
- The starting point of each ambulance is not public. Slower streets and longer distances cannot be told apart.
- Survival was not measured.

New York had not published October to December 2026 when we registered. The [protocol](research/PROTOCOL.md) predicts that late arrivals in those months will stay more than 5 points above 2019, and the prediction can be scored as soon as the city releases them.

## Reproduce it

The [notebook](https://colab.research.google.com/github/sharing-123/slowsiren/blob/main/slowsiren.ipynb) downloads the New York calls from the city and repeats the split in a few minutes. To check the package, run its tests.

```bash
git clone https://github.com/sharing-123/slowsiren
cd slowsiren
pip install -e ".[test]"
pytest
```

| Folder | Contents |
|---|---|
| [src](src/slowsiren) | the package |
| [research](research) | protocol, hashes, analysis scripts and every estimate |
| [examples](examples) | synthetic calls with a known answer |
| [docs](docs) | the 3D page |
| [showcase](showcase) | scripts that draw the figures, record the clips and write the notebook |

## Cite

<table>
<tr>
<td width="68%">

Rafi MA. Slow Siren, splitting the added minutes of an emergency response. Version 0.1.0. Zenodo. 2026. https://doi.org/10.5281/zenodo.25680631

That DOI always leads to the newest version. GitHub offers the same entry under *Cite this repository*. The study is registered as [10.17605/OSF.IO/HMSVR](https://doi.org/10.17605/OSF.IO/HMSVR).

The records belong to the open data portals of [New York City](https://data.cityofnewyork.us/d/76xm-jjuj), [Los Angeles](https://data.lacity.org/d/n44u-wxe4), [Cincinnati](https://data.cincinnati-oh.gov/d/vnsz-a3wp) and [San Francisco](https://data.sfgov.org/d/nuek-vuh3). ZIP code outlines come from [NYC Open Data](https://data.cityofnewyork.us/d/pri4-ifjk). The body and the heart are from the [HuBMAP Human Reference Atlas](https://humanatlas.io/3d-reference-library), CC BY 4.0, simplified and recoloured. The molecule is the ATP entry of the [RCSB Protein Data Bank](https://www.rcsb.org/ligand/ATP). The page uses [three.js](https://threejs.org/), Bodoni Moda and Figtree, whose licences are in [docs/vendor](docs/vendor).

The code is under the [MIT licence](LICENSE).

</td>
<td width="32%"><img src="assets/phone.webp" width="100%" alt="The same dive on a phone"></td>
</tr>
</table>
