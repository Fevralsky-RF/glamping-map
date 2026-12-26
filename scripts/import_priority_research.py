#!/usr/bin/env python3
"""Merge source-checked priority facts into the normalized market tables."""
from __future__ import annotations
import csv, pathlib, re
ROOT=pathlib.Path(__file__).resolve().parents[1]

def read(name):
    with (ROOT/'data'/name).open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def write(name,rows,fields=None):
    if fields is None: fields=list(rows[0]) if rows else []
    with (ROOT/'data'/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore',lineterminator='\n'); w.writeheader(); w.writerows(rows)

facts=read('priority_source_facts.csv')
venues=read('venues.csv'); units=read('units.csv'); amenities=read('amenities.csv'); prices=read('price_observations.csv'); sources=read('sources.csv')
operator_sites={
 'Тихая гавань • экопарк и ботель':'https://yachtclubnn.ru/o-nas/',
 'Елховка SPA':'https://elhovka-spa.clients.site/',
 'Юхро':'https://yuhro.ru/uslugi/glemp-doma',
 'Ривер':'https://riverglamping.ru/',
 'Море':'https://glampmore.ru/',
 'Шёпот':'https://shepot-nn.ru/',
 'Глэмпинг «Близко» у Гребного канала':'https://blizkoglamping.ru/',
 'Горьковский Чан':'https://gorkiychan.ru/',
 'Varilka':'https://varilkann.ru/',
 'Фрегат • Гребной канал':'https://glamping.fregat-marine.ru/',
 'Море Спорта':'https://moresporta.com/'
}
by_name={v['name']:v for v in venues}; name_to_id={v['name']:v['venue_id'] for v in venues}
# Make reruns safe: replace only rows produced by this source import.
sources=[s for s in sources if not s['source_id'].startswith('fact-')]
units=[u for u in units if not u['source_id'].startswith('fact-')]
amenities=[a for a in amenities if not a['source_id'].startswith('fact-')]
prices=[p for p in prices if not p['source_id'].startswith('fact-')]

fact_source={}; address_by_venue={}; type_by_venue={}; capacity_facts={}
for i,f in enumerate(facts,1):
    vid=name_to_id.get(f['venue_name'])
    if not vid: continue
    sid=f"fact-{vid}-{i:03d}"; fact_source[id(f)]=sid
    evidence={'verified':'operator_verified','secondary':'secondary_unverified','archival':'archival_unverified'}.get(f['confidence'],'unverified')
    sources.append({'source_id':sid,'venue_id':vid,'source_kind':f['source_kind'],'url':f['source_url'],'publisher':f['source_kind'],'claim_scope':f"{f['fact_type']}: {f['fact_value']}",'observed_at':f['observed_at'],'evidence_status':evidence,'notes':f['notes']})
    if f['fact_type']=='address':
        if f['source_kind']=='operator' or f['venue_name'] not in address_by_venue: address_by_venue[f['venue_name']]=f['fact_value']
    if f['fact_type']=='type' and f['source_kind']=='operator': type_by_venue[f['venue_name']]=f['fact_value']
    if f['fact_type']=='capacity': capacity_facts.setdefault(f['venue_name'],[]).append((f,sid))

# Add explicit address and venue-level capacity summaries without deriving a total from unlike unit types.
for name,v in by_name.items():
    v['address']=address_by_venue.get(name,v.get('address',''))
    if name in type_by_venue: v['object_type']=type_by_venue[name]
    if name in address_by_venue: v['address_source_status']='operator_or_catalog_source_found'
    else: v['address_source_status']='not_found'
    v['capacity_summary']='; '.join(f['fact_value'] for f,sid in capacity_facts.get(name,[])) or 'Не опубликована в проверенных источниках'
    if name in type_by_venue: v['verification_status']='sources_found'
    if name in operator_sites:
        v['official_site_url']=operator_sites[name]
        v['site_status']='Страница оператора найдена/проверена'
        v['operational_status']='operator_presence_found'
    v['last_checked']='2026-12-26' if name in type_by_venue or name in address_by_venue else v.get('last_checked','')

# One row per distinct unit statement. Composite source text is split only where it explicitly names separate products.
unit_specs={
 'Тихая гавань • экопарк и ботель': [
  [('Улучшенный двухместный номер','room',None,2,2)]],
 'Елховка SPA': [
  [('Дом «Звезда»','house',None,None,4)]],
 'Юхро': [
  [('Дом «Волк»','house',None,None,4),('Дом «Медведь»','house',None,None,4)],
  [('Банный комплекс с юртой','service_not_accommodation',1,None,10)]],
 'Ривер': [
  [('A-frame на берегу Волги','A-frame',None,None,4),('Дом «Русская баня»','house',None,None,8)]],
 'Море': [
  [('A-frame на берегу','A-frame',None,None,4),('Зеркальный дом','mirror_house',None,None,2)]],
 'Шёпот': [
  [('Светлый A-frame','A-frame',None,None,4)],
  [('Большой A-frame','A-frame',None,None,6),('Барнхаус','barnhouse',2,None,6)]],
 'Глэмпинг «Близко» у Гребного канала': [
  [('Дом на двоих','house',None,None,4)],
  [('Дом MIDI','house',None,None,2)],
  [('Дом MAX','house',None,None,4)]],
 'Горьковский Чан': [
  [('Дом Леса','house',None,2,6)],
  [('Дом охотника','house',None,None,15)]],
 'Varilka': [
  [('A-frame 79 м²','A-frame',None,None,6),('A-frame 89 м²','A-frame',None,None,8)],
  [('Большой барнхаус 130 м²','barnhouse',None,None,10)]],
 'Фрегат • Гребной канал': [
  [('Домик глэмпинга','house',None,None,3)]],
 'Море Спорта': [
  [('Жилые корпуса спортивной базы','context_accommodation',9,None,872)]]}
for name,items in capacity_facts.items():
    vid=name_to_id[name]
    units=[u for u in units if not (u['venue_id']==vid and u['unit_id'].startswith(vid+'-unit-'))]
    specs=unit_specs.get(name,[])
    for fact_index,(f,sid) in enumerate(items):
        rows_for_fact=specs[fact_index] if fact_index < len(specs) else [(f['fact_value'],'accommodation',None,None,None)]
        for variant,(unit_name,unit_type,count,cmin,cmax) in enumerate(rows_for_fact,1):
            units.append({'unit_id':f'{vid}-verified-unit-{fact_index+1:02d}-{variant:02d}','venue_id':vid,'unit_name':unit_name,'unit_type':unit_type,'unit_count':count or '', 'capacity_min':cmin or '', 'capacity_max':cmax or '', 'capacity_basis':f['fact_value'],'source_id':sid,'verification_status':'source_specific','notes':f['notes']})

for i,f in enumerate(facts,1):
    vid=name_to_id.get(f['venue_name']);
    if not vid: continue
    sid=fact_source[id(f)]
    if f['fact_type']=='amenity':
        amenities.append({'amenity_id':f'{vid}-verified-amenity-{i:03d}','venue_id':vid,'amenity_type':'operator_described','amenity_name':f['fact_value'],'source_id':sid,'verification_status':'operator_verified' if f['source_kind']=='operator' else 'secondary_unverified','notes':f['notes']})
    elif f['fact_type']=='price':
        confidence='operator_page' if f['source_kind']=='operator' else 'secondary_unverified'
        prices.append({'price_observation_id':f'{vid}-verified-price-{i:03d}','venue_id':vid,'unit_id':'','price_text':f['fact_value'],'currency':'RUB','basis':'См. точную формулировку; тариф отдельного юнита/услуги','guest_count':'','stay_dates':'','day_type':'','package_inclusions':'','source_id':sid,'observed_at':f['observed_at'],'evidence_status':confidence,'notes':f['notes']})

write('venues.csv',venues)
write('units.csv',units)
write('amenities.csv',amenities)
write('price_observations.csv',prices)
write('sources.csv',sources)
print(f'fact_sources={len(facts)} venues_with_addresses={len(address_by_venue)} venues_with_capacity_facts={len(capacity_facts)}')
print(f'venues={len(venues)} units={len(units)} amenities={len(amenities)} price_observations={len(prices)} sources={len(sources)}')
