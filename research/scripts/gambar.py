"""Figures 1-5 from hasil/*.json, 300 dpi png and vector pdf."""
import json, numpy as np, pandas as pd, matplotlib as mpl; mpl.use('Agg'); import matplotlib.pyplot as plt, muat, os
I, X, L = (json.load(open(f'{muat.H}/{k}.json')) for k in ('internal', 'eksplorasi', 'terkunci')); O = os.path.join(muat.R, 'naskah', 'gambar'); os.makedirs(O, exist_ok=True)
INK, BRASS, STEEL, GREY, RUST = '#14181f', '#a87b2d', '#3f6b8f', '#9aa1a9', '#8a4b3a'
mpl.rcParams.update({'font.family': 'Arial', 'font.size': 8.5, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': '#555', 'axes.titlesize': 9.5, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left', 'legend.frameon': False, 'savefig.dpi': 300, 'pdf.fonttype': 42})
def save(f, n): f.savefig(f'{O}/{n}.png', bbox_inches='tight', facecolor='w'); f.savefig(f'{O}/{n}.pdf', bbox_inches='tight'); plt.close(f)
P = lambda d: (100 * d['est'], 100 * d['lo'], 100 * d['hi'])
# 1
f, a = plt.subplots(1, 2, figsize=(7.4, 3.3), gridspec_kw=dict(width_ratios=[1.35, 1], wspace=.62)); n = pd.DataFrame(I['by_year']); n = n[n.y >= 2015]; q = pd.DataFrame(L['la_by_quarter']); q = q[q.m == 2]; c = pd.DataFrame(L['cincinnati_by_year']); s = pd.DataFrame(I['sf']['by_year'])
for d, col, lab, dy in ((n, BRASS, 'New York', 0), (q, STEEL, 'Los Angeles*', -.4), (s, GREY, 'San Fran.†', 1.1), (c, INK, 'Cincinnati', -.3)):
    a[0].plot(d.y, 100 * d.late, color=col, lw=2, marker='o', ms=3.5, ls='--' if col == GREY else '-'); a[0].text(2026.25, 100 * d.late.iloc[-1] + dy, lab, color=col, va='center', fontweight='bold', clip_on=False)
a[0].axvspan(2023.65, 2026.1, ymin=0, ymax=.035, color=INK, alpha=.18, lw=0); a[0].set(ylim=(0, 27), xlim=(2014.7, 2026.2), ylabel='First arrival later than 8 min, %', title='a  Share of late first arrivals'); a[0].set_xticks(range(2015, 2027, 2))
rows = [('New York\ncardiac arrest', I['primary'], BRASS, 'known'), ('Los Angeles\nall EMS*', L['la'], STEEL, 'locked'), ('Cincinnati\ncardiac arrest', L['cincinnati'], INK, 'locked'), ('Cincinnati\nall EMS', X['cin_ems']['late'], INK, 'exploratory')]
for i, (t, d, col, k) in enumerate(rows[::-1]): e, lo, hi = P(d); a[1].plot([lo, hi], [i, i], color=col, lw=2.2); a[1].plot(e, i, 'o', color=col, ms=6, mfc='w' if k != 'locked' else col); a[1].text(20.4, i, f'{e:.1f} ({lo:.1f} to {hi:.1f})', va='center', fontsize=8)
a[1].axvline(0, color='#555', lw=.8); a[1].set_yticks(range(4), [r[0] for r in rows[::-1]]); a[1].set(xlim=(-2, 19), ylim=(-.6, 3.6), xlabel='Adjusted change 2019 to 2026, percentage points', title='b  Change in the late share'); save(f, 'Figure1')
# 2
f, a = plt.subplots(1, 2, figsize=(7.4, 3.1), gridspec_kw=dict(wspace=.35, width_ratios=[1.3, 1])); b = np.zeros(len(n))
for k, col, lab in (('disp', GREY, 'Dispatch'), ('chute', STEEL, 'Turnout'), ('drive', BRASS, 'Drive')): a[0].bar(n.y, n[k], bottom=b, color=col, width=.78, label=lab, edgecolor='w', lw=.6); b += n[k].values
a[0].legend(ncol=3, loc='upper left', bbox_to_anchor=(0, 1.0)); a[0].set(ylim=(0, 470), ylabel='Mean seconds, January to September', title='a  New York, recognised cardiac arrest'); a[0].set_xticks(range(2015, 2027, 2))
F = X['la_first_unit']; S = I['stages']; w = .36
for j, (D, col, lab) in enumerate(((S, BRASS, 'New York'), (F, STEEL, 'Los Angeles'))):
    for i, k in enumerate(('disp', 'chute', 'drive')): d = D[k]; a[1].bar(i + (j - .5) * w, d['est'], w * .94, color=col, label=lab if i == 0 else None); a[1].errorbar(i + (j - .5) * w, d['est'], [[d['est'] - d['lo']], [d['hi'] - d['est']]], color=INK, lw=1, capsize=2); a[1].text(i + (j - .5) * w, max(d['hi'], 0) + 2, f"{d['est']:.0f}".replace('-0', '0'), ha='center', fontsize=8)
a[1].axhline(0, color='#555', lw=.8); a[1].set_xticks(range(3), ['Dispatch', 'Turnout', 'Drive']); a[1].legend(loc='upper left'); a[1].set(ylabel='Adjusted change, seconds', title='b  Where the seconds were added', ylim=(-4, 92)); save(f, 'Figure2')
# 3
m = pd.DataFrame(I['series_resp'], columns=['p', 'v', 'k']); t = np.array([int(p[:4]) + (int(p[5:]) - .5) / 12 for p in m.p]); T = I['its_resp']; f, a = plt.subplots(figsize=(7.4, 3)); a.axvspan(2020 + 2 / 12, 2020.5, color='#e9ebee', lw=0); a.text(2020.33, 258, 'excluded', ha='center', color='#777', fontsize=7.5)
for mm in (t < 2020.2, t > 2020.4): a.plot(t[mm], m.v[mm], color=GREY, lw=1, marker='o', ms=2.4); a.plot(t[mm], m.k[mm], color=BRASS, lw=1.8)
for x, lab, ha in ((2025 + 4 / 365, 'Congestion toll', 'right'), (2025 + 2 / 12, 'Nearest-hospital order', 'left')): a.axvline(x, color=STEEL, lw=1, ls=':'); a.text(x + (-.05 if ha == 'right' else .05), 424, lab, ha=ha, color=STEEL, fontsize=8)
g = lambda v: f'{v[0]:.1f} s per year (95% CI {v[1]:.1f} to {v[2]:.1f})'; a.text(2015.1, 345, g(T['slope_pre']), color=INK); a.text(2020.8, 392, g(T['slope_post']), color=INK); a.set(ylim=(250, 430), xlim=(2015, 2026.9), ylabel='Mean response, seconds', title='New York, monthly mean response to recognised cardiac arrest'); a.set_xticks(range(2015, 2027)); save(f, 'Figure3')
# 4
z = pd.read_csv(muat.H + '/zip.csv', dtype={'zip': str}); h = pd.DataFrame(I['hour_curve']); f, a = plt.subplots(1, 2, figsize=(7.4, 3.4), gridspec_kw=dict(wspace=.3, width_ratios=[1, 1.25])); a[0].plot([0, 55], [0, 55], color='#555', lw=.8); a[0].scatter(100 * z.late_2019, 100 * z.late_2026, s=(z.n_2019 + z.n_2026) / 8, color=BRASS, alpha=.6, edgecolor='w', lw=.5); a[0].set(xlim=(-1, 55), ylim=(-1, 63), xlabel='Late share 2019, %', ylabel='Late share 2026, %', title=f"a  {I['zip']['worse']} of {I['zip']['n']} ZIP codes worsened"); a[0].text(41, 36, 'no change', rotation=40, color='#555', fontsize=7.5)
for y, col in ((2019, GREY), (2026, BRASS)): d = h[h.y == y]; a[1].plot(d.h, 100 * d.late, color=col, lw=2, marker='o', ms=3); a[1].text(23.4, 100 * d.late.iloc[-1], str(y), color=col, fontweight='bold', va='center')
a[1].set(xlabel='Hour of day', ylabel='Late share, %', ylim=(0, 36), title='b  Late at every hour, most in the afternoon'); a[1].set_xticks(range(0, 24, 3)); save(f, 'Figure4')
# 5
S = I['sens']; K = [('Primary analysis', I['primary'])] + [(lab, S[k]) for lab, k in (('Bootstrap over ZIP codes', 'ZIP bootstrap'), ('All calls that began as arrest', 'all initial arrest'), ('Pronounced dead only', 'pronounced dead'), ('Held calls removed', 'not held'), ('Base year 2017', 'base 2017'), ('Base year 2018', 'base 2018'), ('Later than 5 min', '>300 s'), ('Later than 6 min', '>360 s'), ('Later than 10 min', '>600 s'), ('Later than 12 min', '>720 s'), ('Placebo, 2012 to 2014', 'placebo 2012 to 2014'), ('Placebo, 2017 to 2019', 'placebo 2017 to 2019'))]
f, a = plt.subplots(figsize=(6.2, 3.9))
for i, (t, d) in enumerate(K[::-1]): e, lo, hi = P(d); col = GREY if 'Placebo' in t else INK if t.startswith('Primary') else BRASS; a.plot([lo, hi], [i, i], color=col, lw=2); a.plot(e, i, 'o', color=col, ms=5); a.text(24, i, f'{e:.1f} ({lo:.1f} to {hi:.1f})', va='center', fontsize=8)
a.axvline(0, color='#555', lw=.8); a.set_yticks(range(len(K)), [k[0] for k in K[::-1]]); a.set(xlim=(-1, 23.5), xlabel='Change 2019 to 2026 (or placebo years), percentage points', title='New York, change in the late share under other choices'); save(f, 'Figure5')
