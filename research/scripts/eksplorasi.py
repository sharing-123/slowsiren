"""Exploratory analyses added after the locked run, and the survival model. Writes hasil/eksplorasi.json"""
import json, glob, re, numpy as np, pandas as pd, muat
from ols import change
R = {}
d = pd.concat([pd.read_csv(f, dtype=str) for f in glob.glob(muat.D + '/la_locked_*_[123].csv') if re.search('_(2019|2026)_', f)]); s = lambda c: pd.to_timedelta(d[c].str.extract(r'(\d{1,2}:\d{2}:\d{2})')[0], errors='coerce').dt.total_seconds()
c = s('incident_creation_time_gmt'); T = {k: (s(v) - c) % 86400 for k, v in dict(a='time_of_dispatch_gmt', e='en_route_time_gmt', o='on_scene_time_gmt').items()}
d = d.assign(**T, sec=c); g = d[d.o.between(20, 3600)].sort_values('o').groupby('randomized_incident_number').first().reset_index()
g['y'] = g.randomized_incident_number.str[:4].astype(int); g['m'] = g.randomized_incident_number.str[4:6].astype(int); g['h'] = (g.sec // 3600).astype(int); g['zip'] = g.first_in_district; g['resp'] = g.o; g['late'] = (g.o > 480).astype(float)
g['disp'] = g.a; g['chute'] = g.e - g.a; g['drive'] = g.o - g.e; ok = g.chute.between(0, 3600) & g.drive.between(0, 3600) & g.disp.between(0, 3600); g['ok'] = True; w = g.assign(ok=ok); M = (1, 2, 3)
R['la_first_unit'] = dict(late=change(g, months=M), stage_valid=ok.groupby(g.y).mean().to_dict(), **{k: change(w, k, months=M) for k in ('resp', 'disp', 'chute', 'drive')}, means=w[w.ok].groupby('y')[['disp', 'chute', 'drive', 'resp']].mean().round(2).to_dict('index'))
R['la_status'] = g.groupby('y').dispatch_status.value_counts(normalize=True).unstack().round(4).to_dict('index'); R['la_unit'] = g.groupby('y').unit_type.value_counts(normalize=True).unstack().round(4).T.nlargest(6, 2026).T.to_dict('index')
R['la_hour'] = {b: change(g[g.h // 6 == b], months=M) for b in range(4)}; R['la_volume'] = g.groupby('y').size().to_dict()
z = g.groupby(['zip', 'y']).late.agg(['mean', 'size']).unstack().dropna(); z = z[(z['size'] >= 100).all(axis=1)]; R['la_districts'] = dict(n=len(z), worse=int((z['mean'][2026] > z['mean'][2019]).sum()))
k = pd.concat([muat.cin('open'), muat.cin('locked')]); k = k[k.ok & (k.resp > 0)]; id_ = k.incident_type_id.fillna(''); ems = k[id_.str.contains(r'(?<!\d)(?:[1-9]|[12]\d|3[0-3])[A-EO]\d{1,2}')]
R['cin_ems'] = dict(late=change(ems), resp=change(ems, 'resp'), disp=change(ems[ems.disp.between(0, 3600) & ems.trav.between(0, 3600)], 'disp'), trav=change(ems[ems.disp.between(0, 3600) & ems.trav.between(0, 3600)], 'trav')); ar = k[k.arrest]; R['cin_arrest'] = {q: change(ar[ar.disp.between(0, 3600) & ar.trav.between(0, 3600)], q) for q in ('disp', 'trav')}; R['cin_arrest_1720'] = {y: change(ar, a=y) for y in (2017, 2018, 2021)}
R['cin_ems_by_year'] = ems[ems.m.le(9)].groupby('y').agg(n=('resp', 'size'), mean=('resp', 'mean'), late=('late', 'mean')).round(4).reset_index().to_dict('records')
I = json.load(open(muat.H + '/internal.json')); mins = {q: I['resp'][q] / 60 for q in ('est', 'lo', 'hi')}; mod = []
for src, o in (('Damdin 2025', .94), ("O'Keeffe 2011", 1 / 1.24), ("O'Keeffe 2011 lower limit", 1 / 1.04), ("O'Keeffe 2011 upper limit", 1 / 1.48)):
    for b in (.05, .10): od = b / (1 - b) * o ** mins['est']; p = od / (1 + od); mod.append(dict(source=src, or_per_min=round(o, 3), baseline=b, survival=round(p, 4), fewer_per_1000=round(1000 * (b - p), 1)))
R['model'] = dict(minutes=mins, rows=mod)
json.dump(R, open(muat.H + '/eksplorasi.json', 'w'), indent=1, default=float); f = lambda x: '%.4f (%.4f, %.4f) n %d/%d' % (x['est'], x['lo'], x['hi'], x['n_a'], x['n_b'])
def show(p, x):
    if isinstance(x, dict) and 'est' in x and 'n_a' in x: print(p, f(x))
    elif isinstance(x, dict) and any(isinstance(v, dict) and 'est' in v for v in x.values()): [show(f'{p}.{k}', v) for k, v in x.items()]
    else: print(p, x)
[show(k, v) for k, v in R.items()]
