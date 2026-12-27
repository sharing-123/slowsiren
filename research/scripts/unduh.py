"""Download the open dispatch extracts (Socrata), resumable, TLS verified, at most 6 connections per run.
usage: unduh.py nyc|nyc_load|sf|cin_open|cin_codes|cin_locked|la_locked"""
import sys, os, json, time, hashlib, datetime, csv, io
import concurrent.futures as cf, requests
D = os.path.join(os.path.dirname(__file__), '..', 'data')
NYC='https://data.cityofnewyork.us/resource/76xm-jjuj.csv'; SF='https://data.sf.gov/resource/nuek-vuh3.csv'
CIN='https://data.cincinnati-oh.gov/resource/vnsz-a3wp.csv'; LA='https://data.lacity.org/resource/n44u-wxe4.csv'
def fetch(url, q, out):
    if os.path.exists(out): return out, 'cached'
    for i in range(6):
        try:
            r = requests.get(url, params={'$query': q}, timeout=240, headers={'User-Agent': 'research-client'}); r.raise_for_status()
            n = sum(1 for _ in csv.reader(io.StringIO(r.text))) - 1
            open(out + '.tmp', 'w', encoding='utf8', newline='').write(r.text); os.replace(out + '.tmp', out)
            return out, n
        except Exception as e: err = repr(e)[:200]; time.sleep(4 * (i + 1))
    return out, 'FAIL ' + err
def jobs(k):
    if k == 'nyc':
        for y in range(2012, 2027):
            yield NYC, f"select * where initial_call_type='ARREST' and incident_datetime>='{y}-01-01' and incident_datetime<'{y+1}-01-01' order by incident_id limit 100000", f'nyc_arrest_{y}.csv'
    if k == 'nyc_load':
        for y in range(2015, 2027):
            for h in (1, 7):
                a = f'{y}-{h:02d}-01'; b = f'{y}-07-01' if h == 1 else f'{y+1}-01-01'
                yield NYC, f"select borough,date_trunc_ymd(incident_datetime) as d,date_extract_hh(incident_datetime) as h,count(*) as n,avg(incident_travel_tm_seconds_qy) as trav where incident_datetime>='{a}' and incident_datetime<'{b}' group by borough,d,h limit 200000", f'nyc_load_{y}_{h}.csv'
    if k == 'sf':
        for y in range(2015, 2027):
            for h in (1, 7):
                a = f'{y}-{h:02d}-01'; b = f'{y}-07-01' if h == 1 else f'{y+1}-01-01'
                yield SF, f"select call_number,original_priority,final_priority,call_type_group,call_final_disposition,zipcode_of_incident,min(received_dttm) as r,min(entry_dttm) as e,min(dispatch_dttm) as d,min(response_dttm) as g,min(on_scene_dttm) as o,count(*) as units where call_type='Medical Incident' and received_dttm>='{a}' and received_dttm<'{b}' group by call_number,original_priority,final_priority,call_type_group,call_final_disposition,zipcode_of_incident limit 400000", f'sf_med_{y}_{h}.csv'
    cols = 'event_number,create_time_incident,dispatch_time_primary_unit,arrival_time_primary_unit,incident_type_id,incident_type_desc,cfd_incident_type,cfd_incident_type_group,disposition_text,neighborhood,beat'
    if k == 'cin_open':
        for y in range(2015, 2024):
            yield CIN, f"select {cols} where create_time_incident>='{y}-01-01' and create_time_incident<'{'2023-08-25' if y == 2023 else str(y+1)+'-01-01'}' limit 200000", f'cin_open_{y}.csv'
    if k == 'cin_codes':  # codes and counts only: no time stamps are read
        yield CIN, "select incident_type_id,incident_type_desc,date_extract_y(create_time_incident) as y,date_extract_m(create_time_incident) as m,count(*) as n where create_time_incident>='2023-07-01' group by incident_type_id,incident_type_desc,y,m limit 200000", 'cin_codes.csv'
    if k in ('cin_locked', 'la_locked') and not os.path.exists(os.path.join(D, '..', 'OSF_TERKIRIM.txt')): sys.exit('locked until the OSF registration is submitted')
    if k == 'cin_locked':
        for y in range(2023, 2027):
            yield CIN, f"select {cols} where create_time_incident>='{'2023-08-25' if y == 2023 else str(y)+'-01-01'}' and create_time_incident<'{y+1}-01-01' limit 200000", f'cin_locked_{y}.csv'
    if k == 'la_locked':
        for y in range(2019, 2027):
            for q in ((1, 2, 3) if y in (2019, 2026) else (2,)):
                yield LA, f"select randomized_incident_number,first_in_district,ppe_level,unit_type,dispatch_status,incident_creation_time_gmt,time_of_dispatch_gmt,en_route_time_gmt,on_scene_time_gmt where randomized_incident_number>={y}0{q}000000 and randomized_incident_number<={y}0{q}999999 and ppe_level='EMS' limit 1000000", f'la_locked_{y}_{q}.csv'
if __name__ == '__main__':
    k = sys.argv[1]; t = time.time(); J = list(jobs(k)); log = []
    with cf.ThreadPoolExecutor(6) as x:
        for o, n in x.map(lambda j: fetch(j[0], j[1], os.path.join(D, j[2])), J):
            print(os.path.basename(o), n, flush=True)
            if os.path.exists(o): log.append(dict(file=os.path.basename(o), rows=n, bytes=os.path.getsize(o), sha256=hashlib.sha256(open(o, 'rb').read()).hexdigest(), at=datetime.datetime.now().isoformat(timespec='seconds')))
    open(os.path.join(D, '..', 'log', f'unduh_{k}.json'), 'w').write(json.dumps(log, indent=1)); print('sec', round(time.time() - t))
