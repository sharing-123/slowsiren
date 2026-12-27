"""Open-data analyses. Writes hasil/internal.json; every number in the paper comes from hasil/."""
import json, glob, numpy as np, pandas as pd, muat
from ols import fe, change
R = {}; n0 = muat.nyc(True).reset_index(drop=True); n = n0[n0.final_call_type == 'ARREST']; o = n[n.ok].copy(); J = range(1, 10)
R['primary'] = change(n); R['resp'] = change(n, 'resp'); R['stages'] = {k: change(n, k) for k in ('disp', 'chute', 'drive', 'trav')}
R['by_year'] = o[o.m.le(9)].groupby('y').agg(n=('resp', 'size'), mean=('resp', 'mean'), median=('resp', 'median'), p90=('resp', lambda x: x.quantile(.9)), late=('late', 'mean'), disp=('disp', 'mean'), chute=('chute', 'mean'), drive=('drive', 'mean')).round(4).reset_index().to_dict('records')
R['adjusted_by_year'] = {int(y): change(n, b=y) for y in range(2015, 2027) if y != 2019}
# symmetric within/mix split per stage
q = o[o.y.isin([2019, 2026]) & o.m.le(9)].copy(); q['s'] = q.borough + '|' + (q.h // 6).astype(str) + '|' + (q.wk >= 5).astype(str)
def split(q, st, cols, a=2019, b=2026):
    A, B = q[q.y == a], q[q.y == b]; w = pd.concat([A[st].value_counts(normalize=True), B[st].value_counts(normalize=True)], axis=1).fillna(0); w.columns = ['a', 'b']; r = {}
    for c in cols:
        m = pd.concat([A.groupby(st)[c].mean(), B.groupby(st)[c].mean()], axis=1); m.columns = ['a', 'b']; m = m.reindex(w.index); m['a'] = m.a.fillna(m.b); m['b'] = m.b.fillna(m.a)
        r[c] = dict(within=float(((w.a + w.b) / 2 * (m.b - m.a)).sum()), mix=float(((m.a + m.b) / 2 * (w.b - w.a)).sum()))
    r['total'] = float(B[cols].sum(axis=1).mean() - A[cols].sum(axis=1).mean()); return r
C = ['disp', 'chute', 'drive']; R['split'] = split(q, 's', C); R['split_zip'] = split(q[q.zip.notna()].assign(z=q.zip), 'z', C)
rng = np.random.default_rng(5); bs = []
for _ in range(200): p = q.iloc[rng.integers(0, len(q), len(q))]; x = split(p, 's', C); bs.append([x[c][k] for c in C for k in ('within', 'mix')] + [x['total']])
R['split_ci'] = {k: np.percentile([b[i] for b in bs], [2.5, 97.5]).tolist() for i, k in enumerate([f'{c}_{k}' for c in C for k in ('within', 'mix')] + ['total'])}
R['hour'] = {int(b): {**change(n[n.h // 6 == b]), 'drive': change(n[n.h // 6 == b], 'drive')} for b in range(4)}
R['hour_curve'] = q.groupby(['y', 'h']).agg(late=('late', 'mean'), drive=('drive', 'mean'), n=('late', 'size')).round(4).reset_index().to_dict('records')
R['borough'] = {b: change(n[n.borough == b]) for b in sorted(q.borough.dropna().unique()) if b != 'UNKNOWN'}
z = q[q.zip.notna()].groupby(['zip', 'y']).agg(n=('late', 'size'), late=('late', 'mean'), resp=('resp', 'mean')).unstack().dropna(); z = z[(z.n >= 20).all(axis=1)]
R['zip'] = dict(n=len(z), worse=int((z.late[2026] > z.late[2019]).sum()), slower=int((z.resp[2026] > z.resp[2019]).sum())); z.columns = [f'{a}_{b}' for a, b in z.columns]; z.round(4).to_csv(muat.H + '/zip.csv')
# load
L = pd.concat([pd.read_csv(f) for f in glob.glob(muat.D + '/nyc_load_*.csv')]); L['d'] = pd.to_datetime(L.d); L['h'] = L.h.astype(int); L['n'] = L.n.astype(int)
bo = L.groupby(['borough', 'd', 'h']).n.sum().rename('lb'); ci = L.groupby(['d', 'h']).n.sum().rename('lc'); u = o[o.y >= 2015].copy(); u['d'] = u.t.dt.normalize(); u = u.join(bo, on=['borough', 'd', 'h']).join(ci, on=['d', 'h']); u = u[u.lb.notna() & u.zip.notna() & (u.resp > 0)]
v = u[u.y.isin([2019, 2026]) & u.m.le(9)].copy(); P = (v.y == 2026).astype(float); held = (v.held_indicator == 'Y').astype(float)
def two(y, X, w=v): r = fe(w[y], X, [w.zip, w.h], w.zip); return dict(b=r['b'].tolist(), lo=r['lo'].tolist(), hi=r['hi'].tolist(), n=r['n'])
R['load'] = dict(mean=v.groupby('y')[['lb', 'lc']].mean().round(3).to_dict(), late_base=two('late', P), late_load=two('late', np.column_stack([P, np.log(v.lb), np.log(v.lc)])), late_load_held=two('late', np.column_stack([P, np.log(v.lb), np.log(v.lc), held])), drive_base=two('drive', P), drive_load=two('drive', np.column_stack([P, np.log(v.lb), np.log(v.lc)])), drive_load_held=two('drive', np.column_stack([P, np.log(v.lb), np.log(v.lc), held])), held=held.groupby(v.y).mean().to_dict())
u['lr'] = np.log(u.resp); e = fe(u.lr, np.log(u.lb), [u.zip, u.h, u.t.dt.to_period('M').astype(str)], u.zip); R['load']['elasticity_borough'] = [float(e[k][0]) for k in ('b', 'lo', 'hi')]
# monthly series
def itsa(w, col):
    s = w[w.y >= 2015].groupby(w.t.dt.to_period('M'))[col].mean(); s = s[~s.index.isin(pd.period_range('2020-03', '2020-06', freq='M'))]; t = np.array([(p.year - 2015) * 12 + p.month - 1 for p in s.index], float); mo = np.array([p.month for p in s.index])
    post = (t >= 66).astype(float); X = np.column_stack([np.ones(len(t)), t / 12, post, post * (t - 66) / 12, (t >= 120), (t >= 122)] + [mo == k for k in range(2, 13)]).astype(float); y = s.values; A = np.linalg.inv(X.T @ X); b = A @ X.T @ y; r = y - X @ b; S = (X * r[:, None]).T @ (X * r[:, None])
    for l in range(1, 7): g = (X[l:] * r[l:, None]).T @ (X[:-l] * r[:-l, None]); S += (1 - l / 7) * (g + g.T)
    V = A @ S @ A * len(y) / (len(y) - X.shape[1]); f = lambda c: [float(c @ b), float(c @ b - 1.96 * np.sqrt(c @ V @ c)), float(c @ b + 1.96 * np.sqrt(c @ V @ c))]; E = np.eye(X.shape[1])
    return dict(slope_pre=f(E[1]), step_2020=f(E[2]), slope_post=f(E[1] + E[3]), slope_change=f(E[3]), step_jan25=f(E[4]), step_mar25=f(E[5]), both=f(E[4] + E[5]), n=len(y)), [[str(p), round(float(x), 4), round(float(k), 4)] for p, x, k in zip(s.index, y, X @ b)]
R['its_resp'], R['series_resp'] = itsa(o, 'resp'); R['its_late'], R['series_late'] = itsa(o, 'late'); R['its_drive'], _ = itsa(o, 'drive')
CR = ['10001','10002','10003','10004','10005','10006','10007','10009','10010','10011','10012','10013','10014','10016','10017','10018','10019','10022','10036','10038','10280','10282']
w = o[(o.y.isin([2024, 2025, 2026])) & o.m.le(9) & o.zip.notna()].copy(); T = w.zip.isin(CR).astype(float); af = (w.y >= 2025).astype(float); X = np.column_stack([T * af]); r = fe(w.resp, X, [w.zip, w.h, w.t.dt.to_period('M').astype(str)], w.zip); r2 = fe(w.late, X, [w.zip, w.h, w.t.dt.to_period('M').astype(str)], w.zip)
R['toll'] = dict(n=len(w), n_zone=int(T.sum()), resp=[float(r[k][0]) for k in ('b', 'lo', 'hi')], late=[float(r2[k][0]) for k in ('b', 'lo', 'hi')], zone_2024_to_2019=change(n[n.zip.isin(CR)], b=2024), zone_2026=change(n[n.zip.isin(CR)]))
# sensitivity
S = {}; a = n0[n0.ok]; S['all initial arrest'] = change(n0); S['pronounced dead'] = change(n[n.incident_disposition_code == '83']); S['not held'] = change(n[n.held_indicator != 'Y'])
for k in (300, 360, 600, 720): n = n.assign(x=(n.resp > k).astype(float)); S[f'>{k} s'] = change(n, 'x')
for y in (2017, 2018): S[f'base {y}'] = change(n, a=y)
S['placebo 2017 to 2019'] = change(n, a=2017, b=2019); S['placebo 2012 to 2014'] = change(n, a=2012, b=2014); S['turnout, s'] = R['stages']['chute']
for m in J: S[f'month {m}'] = change(n, months=[m])
zs = q[q.zip.notna()]; G = zs.groupby('zip').indices; K = list(G); M = zs[['late', 'y', 'h']].to_numpy(float); bb = []
from ols import demean
for _ in range(200):
    pk = [G[K[i]] for i in rng.integers(0, len(K), len(K))]; ix = np.concatenate(pk); zz = np.repeat(np.arange(len(pk)), [len(x) for x in pk]); Z = demean(np.column_stack([M[ix, 0], (M[ix, 1] == 2026).astype(float)]), [zz, M[ix, 2]], tol=1e-5); bb.append(Z[:, 0] @ Z[:, 1] / (Z[:, 1] @ Z[:, 1]))
S['ZIP bootstrap'] = dict(est=R['primary']['est'], lo=float(np.percentile(bb, 2.5)), hi=float(np.percentile(bb, 97.5)), reps=200); R['sens'] = S
# San Francisco
s = muat.sf(); s = s[s.y >= 2018]; e = s[s.op == 'E']; F = {}
F['by_year'] = e[e.ok & e.m.le(9)].groupby('y').agg(n=('resp', 'size'), mean=('resp', 'mean'), median=('resp', 'median'), late=('late', 'mean'), disp=('disp', 'mean'), trav=('trav', 'mean')).round(4).reset_index().to_dict('records')
F['E'] = change(e); F['E_resp'] = change(e, 'resp'); F['E_disp'] = change(e, 'disp'); F['E_trav'] = change(e, 'trav'); me = e[e.disp0 == 'Medical Examiner']; F['ME'] = change(me); F['ME_resp'] = change(me, 'resp'); e = e.assign(ent=(e.o - e.e).dt.total_seconds()); e['late2'] = (e.ent > 480).astype(float); F['E_entry_clock'] = change(e, 'late2')
A = s[s.ok & (s.disp0 == 'Medical Examiner')]; F['anyME'] = change(A); F['ME_counts'] = A[A.m.le(9)].groupby(['y', 'op']).size().unstack().fillna(0).astype(int).to_dict('index')
x9 = e[e.ok & e.m.le(9)]; a, b = x9[x9.y == 2019].resp, np.sort(x9[x9.y == 2026].resp); F['bounds'] = dict(n19=len(a), n26=len(b), late19=float((a > 480).mean()), slowest_removed=float((b[:len(a)] > 480).mean()), fastest_removed=float((b[-len(a):] > 480).mean())); R['sf'] = F
json.dump(R, open(muat.H + '/internal.json', 'w'), indent=1, default=float)
f = lambda d: '%.4f (%.4f, %.4f)' % (d['est'], d['lo'], d['hi'])
print('primary', f(R['primary'])); print('resp', f(R['resp']), {k: f(v) for k, v in R['stages'].items()}); print('split', R['split'], R['split_ci']); print('zip split', R['split_zip'])
print('hour', {k: (f(v), f(v['drive'])) for k, v in R['hour'].items()}); print('bor', {k: f(v) for k, v in R['borough'].items()}, R['zip']); print('load', json.dumps(R['load'])); print('ITS', json.dumps(R['its_resp']), json.dumps(R['its_late'])); print('toll', json.dumps(R['toll'])[:900]); print({k: f(v) for k, v in S.items()})
print('SF', {k: f(v) for k, v in F.items() if isinstance(v, dict) and 'est' in v}, F['bounds']); print(pd.DataFrame(F['by_year']).to_string()); print(pd.DataFrame(F['ME_counts']).to_string())
