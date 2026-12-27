"""Characteristics of the calls, January to September 2019 and 2026. Writes hasil/tabel1.json."""
import json, pandas as pd, muat, terkunci
def block(d, extra):
    d = d[d.m.le(9)]; r = {}
    for y in (2019, 2026):
        a = d[d.y == y]; k = a[a.ok]; x = dict(all=len(a), valid=float(a.ok.mean()), n=len(k), areas=int(k.zip.nunique()), median=float(k.resp.median()), q1=float(k.resp.quantile(.25)), q3=float(k.resp.quantile(.75)), p90=float(k.resp.quantile(.9)), late_n=int(k.late.sum()), night=float((k.h < 6).mean()))
        for n, f in extra.items(): x[n] = float(f(k).mean())
        r[y] = x
    return r
n = muat.nyc(); c = pd.concat([muat.cin('open'), muat.cin('locked')]); c = c[c.arrest]; l = terkunci.la(); l['m'] = l.m * 3 - 1
E = {b: (lambda k, b=b: k.borough == b) for b in sorted(n.borough.dropna().unique()) if b != 'UNKNOWN'}
T = dict(nyc=block(n, dict(held=lambda k: k.held_indicator == 'Y', dead=lambda k: k.incident_disposition_code.eq('83'), weekend=lambda k: k.wk >= 5, **E)), cin=block(c, {}), la=block(l, {}))
json.dump(T, open(muat.H + '/tabel1.json', 'w'), indent=1); print(json.dumps(T['nyc'][2026]), T['cin'], T['la'], sep='\n')
