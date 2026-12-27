"""Loaders and cohort definitions shared by every analysis script."""
import pandas as pd, numpy as np, glob, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); D = os.path.join(R, 'data'); H = os.path.join(R, 'hasil')
def nyc(all_final=False):
    d = pd.concat([pd.read_csv(f, dtype={'zipcode': str, 'incident_disposition_code': str}, low_memory=False) for f in sorted(glob.glob(D + '/nyc_arrest_*.csv'))])
    for a, b in dict(t='incident_datetime', ass='first_assignment_datetime', act='first_activation_datetime', on='first_on_scene_datetime').items(): d[a] = pd.to_datetime(d[b])
    d['disp'] = d.dispatch_response_seconds_qy; d['trav'] = d.incident_travel_tm_seconds_qy; d['resp'] = d.incident_response_seconds_qy
    d['chute'] = (d.act - d.ass).dt.total_seconds(); d['drive'] = (d.on - d.act).dt.total_seconds()
    d['zip'] = d.zipcode.str.replace('.0', '', regex=False)
    d['ok'] = (d.valid_incident_rspns_time_indc == 'Y') & (d.reopen_indicator != 'Y')
    if not all_final: d = d[d.final_call_type == 'ARREST']
    return tcols(d)
def tcols(d):
    d = d.copy(); d['y'] = d.t.dt.year; d['m'] = d.t.dt.month; d['h'] = d.t.dt.hour; d['wk'] = d.t.dt.dayofweek; d['late'] = (d.resp > 480).astype(float); return d
def sf():
    d = pd.concat([pd.read_csv(f, dtype={'zipcode_of_incident': str, 'original_priority': str, 'final_priority': str}) for f in sorted(glob.glob(D + '/sf_med_*.csv'))])
    for c in 'redgo': d[c] = pd.to_datetime(d[c])
    d = d.sort_values('r').groupby('call_number').agg(op=('original_priority', 'first'), fp=('final_priority', 'max'), grp=('call_type_group', 'first'), disp0=('call_final_disposition', 'first'), zip=('zipcode_of_incident', 'first'), t=('r', 'min'), e=('e', 'min'), d=('d', 'min'), g=('g', 'min'), o=('o', 'min'), units=('units', 'sum')).reset_index()
    d['resp'] = (d.o - d.t).dt.total_seconds(); d['disp'] = (d.d - d.t).dt.total_seconds(); d['trav'] = (d.o - d.d).dt.total_seconds()
    d['ok'] = d.resp.between(20, 3600); return tcols(d)
CODE = r'(?<!\d)9(E\d|D1)(?!\d)'
def cin(which='open'):
    d = pd.concat([pd.read_csv(f, dtype=str) for f in sorted(glob.glob(D + f'/cin_{which}_*.csv'))])
    for a, b in dict(t='create_time_incident', d='dispatch_time_primary_unit', o='arrival_time_primary_unit').items(): d[a] = pd.to_datetime(d[b])
    d['arrest'] = d.incident_type_id.fillna('').str.contains(CODE.replace('(E', '(?:E')); d['resp'] = (d.o - d.t).dt.total_seconds(); d['disp'] = (d.d - d.t).dt.total_seconds(); d['trav'] = (d.o - d.d).dt.total_seconds()
    d['ok'] = d.resp.between(20, 3600); d['zip'] = d.neighborhood; return tcols(d)
