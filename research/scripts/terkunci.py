"""Single run on the locked data. Refuses to run before the registration is submitted, and refuses to run twice."""
import os, sys, json, glob, datetime, numpy as np, pandas as pd, muat
from scipy import stats
from ols import change
out = os.path.join(muat.H, 'terkunci.json')
def la():
    d = pd.concat([pd.read_csv(f, dtype=str) for f in sorted(glob.glob(muat.D + '/la_locked_*.csv'))]); d = d[d.ppe_level == 'EMS']
    s = lambda c: pd.to_timedelta(d[c].str.extract(r'(\d{1,2}:\d{2}:\d{2})')[0], errors='coerce').dt.total_seconds()
    c = s('incident_creation_time_gmt'); d['resp'] = (s('on_scene_time_gmt') - c) % 86400; d['disp'] = (s('time_of_dispatch_gmt') - c) % 86400; d['sec'] = c
    d.loc[~d.resp.between(20, 3600), 'resp'] = np.nan; d.loc[~d.disp.between(0, 3600), 'disp'] = np.nan
    g = d.groupby('randomized_incident_number').agg(resp=('resp', 'min'), disp=('disp', 'min'), sec=('sec', 'first'), zip=('first_in_district', 'first')).reset_index()
    g['y'] = g.randomized_incident_number.str[:4].astype(int); g['m'] = g.randomized_incident_number.str[4:6].astype(int); g['h'] = (g.sec // 3600).fillna(-1).astype(int); g['ok'] = g.resp.notna() & (g.h >= 0); g['late'] = (g.resp > 480).astype(float); g['trav'] = g.resp - g.disp; return g
def main(dry=False):
    if not dry:
        if not os.path.exists(os.path.join(muat.R, 'OSF_TERKIRIM.txt')): sys.exit('locked until the OSF registration is submitted')
        if os.path.exists(out): sys.exit('already run once: ' + out)
    n = change(muat.nyc()); c = pd.concat([muat.cin('open')] + ([] if dry else [muat.cin('locked')])); c = c[c.arrest]
    b = 2022 if dry else 2026; cc = change(c, b=b); r = dict(run_at=datetime.datetime.now().isoformat(timespec='seconds'), nyc=n, cincinnati=cc, cincinnati_resp=change(c, 'resp', b=b), cincinnati_by_year=c[c.ok & c.m.le(9)].groupby('y').agg(n=('resp', 'size'), mean=('resp', 'mean'), median=('resp', 'median'), late=('late', 'mean'), disp=('disp', 'mean'), trav=('trav', 'mean')).round(4).reset_index().to_dict('records'), cincinnati_valid=c.groupby('y').ok.mean().round(4).to_dict())
    d = n['est'] - cc['est']; se = np.hypot(n['se'], cc['se']); r['L1_difference'] = dict(est=d, se=se, lo=d - 1.96 * se, hi=d + 1.96 * se, p=float(2 * stats.norm.sf(abs(d / se)))); r['L1_no_material_slowdown'] = bool(cc['hi'] < .05)
    if not dry:
        l = la(); r['la'] = change(l, months=(1, 2, 3)); r['la_resp'] = change(l, 'resp', months=(1, 2, 3)); r['la_by_quarter'] = l[l.ok].groupby(['y', 'm']).agg(n=('resp', 'size'), mean=('resp', 'mean'), median=('resp', 'median'), late=('late', 'mean'), disp=('disp', 'mean')).round(4).reset_index().to_dict('records'); r['la_valid'] = l.groupby('y').ok.mean().round(4).to_dict()
        lo, hi = r['la']['lo'], r['la']['hi']; r['L2_class'] = 'material slowdown' if lo > .02 else 'no material change' if lo > -.02 and hi < .02 else 'improvement' if hi < 0 else 'slowdown of uncertain size' if lo > 0 else 'inconclusive'
        p = sorted([('L1', r['L1_difference']['p']), ('L2', r['la']['p'])], key=lambda x: x[1]); r['holm'] = {p[0][0]: min(1, 2 * p[0][1]), p[1][0]: max(min(1, 2 * p[0][1]), p[1][1])}
        json.dump(r, open(out, 'w'), indent=1, default=float)
    print(json.dumps({k: v for k, v in r.items() if k != 'la_by_quarter'}, indent=1, default=float))
if __name__ == '__main__': main('--dry' in sys.argv)
