#!/usr/bin/env python3
"""Build the static map bundle from the normalized market CSV tables."""
from __future__ import annotations
import csv, json, pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]

def read(name):
    with (ROOT/'data'/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def as_num(value):
    if value in ('',None): return None
    try: return float(value)
    except (TypeError,ValueError): return None

venues=read('venues.csv'); units=read('units.csv'); amenities=read('amenities.csv'); prices=read('price_observations.csv'); sources=read('sources.csv'); fit=read('fit_assessments.csv')
for v in venues:
    v['latitude']=as_num(v.get('latitude')); v['longitude']=as_num(v.get('longitude')); v['distance_to_project_km_approx']=as_num(v.get('distance_to_project_km_approx'))
    v['units']=[u for u in units if u['venue_id']==v['venue_id']]
    v['amenities']=[a for a in amenities if a['venue_id']==v['venue_id']]
    v['prices']=[p for p in prices if p['venue_id']==v['venue_id']]
    v['sources']=[s for s in sources if s['venue_id']==v['venue_id']]
    v['fit_assessments']=[a for a in fit if a['venue_id']==v['venue_id']]
    v['has_coordinates']=v['latitude'] is not None and v['longitude'] is not None
bundle={'meta':{'title':'Глэмпинги, бани на воде и отдых у воды','generated_at':'2026-12-26','project_reference':'43.958965,56.273891','project_reference_status':'approximate public beach point, not plot pin','distance_method':'haversine, direct distance, not road route','counts':{'venues':len(venues),'mapped':sum(v['has_coordinates'] for v in venues),'unlocated':sum(not v['has_coordinates'] for v in venues),'units':len(units),'amenities':len(amenities),'price_observations':len(prices),'sources':len(sources),'fit_assessments':len(fit)}} ,'venues':venues}
(ROOT/'data'/'market.json').write_text(json.dumps(bundle,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
print(bundle['meta']['counts'])
