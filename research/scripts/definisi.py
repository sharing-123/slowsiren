import muat, pandas as pd, numpy as np
pd.set_option('display.width', 250)
a = muat.nyc(True); print('initial ARREST -> final ARREST share', a.groupby('y').apply(lambda g: (g.final_call_type == 'ARREST').mean(), include_groups=False).round(3).to_dict())
n = a[a.final_call_type == 'ARREST']; o = n[n.ok]
g = n.groupby('y'); print(pd.DataFrame(dict(n=g.size(), ok=g.ok.mean(), held=g.held_indicator.apply(lambda x: (x == 'Y').mean()), pron=g.incident_disposition_code.apply(lambda x: (x == '83').mean()), canc=g.incident_disposition_code.apply(lambda x: x.isin(['87', 'CANCEL', 'DUP', 'NOTSNT']).mean()))).round(3).T.to_string())
g = o.groupby('y'); print(pd.concat([g[['disp', 'trav', 'chute', 'drive', 'resp', 'late']].mean().round(2), g.resp.median().rename('med'), g.resp.quantile(.9).rename('p90'), g.drive.apply(lambda x: x.isna().mean()).rename('nodrive').round(3), g.apply(lambda q: ((q.on - q.t).dt.total_seconds() - q.resp).abs().gt(1).mean(), include_groups=False).rename('mismatch').round(4)], axis=1).T.to_string())
print('monthly mean resp'); print(o[o.y >= 2018].groupby(['y', 'm']).resp.mean().unstack().round(0).to_string()); print(o[o.y >= 2018].groupby(['y', 'm']).size().unstack().to_string())
s = muat.sf(); k = s[(s.y >= 2015)]; e = k[(k.op == 'E')]
print('SF E'); g = e.groupby('y'); print(pd.DataFrame(dict(n=g.size(), ok=g.ok.mean(), med=e[e.ok].groupby('y').resp.median(), late=e[e.ok].groupby('y').late.mean(), disp=e[e.ok].groupby('y').disp.mean(), trav=e[e.ok].groupby('y').trav.mean(), units=g.units.mean(), me=g.disp0.apply(lambda x: x.isin(['Medical Examiner', 'ME']).mean()))).round(3).T.to_string())
print(e.disp0.value_counts().head(12).to_dict())
print(k.groupby(['op', 'y']).size().unstack().to_string()); print(k[k.ok].groupby(['op', 'y']).late.mean().unstack().round(3).to_string())
me = k[k.disp0.isin(['Medical Examiner']) & k.ok]; print('ME by op', me.groupby(['op', 'y']).size().unstack().to_string()); print(me[me.op == 'E'].groupby('y').late.mean().round(3).to_dict())
print('E monthly n', e.groupby(['y', 'm']).size().unstack().loc[2019:].to_string())
c = muat.cin(); q = c[c.arrest]; print('CIN', q.incident_type_id.value_counts().head(12).to_dict()); g = q[q.ok].groupby('y'); print(pd.concat([q.groupby('y').ok.mean().round(3), g.size(), g[['resp', 'disp', 'trav', 'late']].mean().round(3), g.resp.median()], axis=1).T.to_string())
