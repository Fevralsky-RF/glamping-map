#!/usr/bin/env python3
"""Import the shared ChatGPT branch's candidate lists into intake and the main venue ledger."""
from __future__ import annotations
import csv, json, pathlib, re, unicodedata
ROOT=pathlib.Path(__file__).resolve().parents[1]

def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True,exist_ok=True)
    if fields is None: fields=list(rows[0]) if rows else []
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore',lineterminator='\n'); w.writeheader(); w.writerows(rows)
def read_table(name): return read_csv(ROOT/'data'/name)
def write_table(name, rows): write_csv(ROOT/'data'/name,rows)
def norm(text):
    text=unicodedata.normalize('NFKD',text or '').lower()
    text=''.join(c for c in text if not unicodedata.combining(c))
    text=re.sub(r'[«»"“”’\'`]', '', text)
    text=re.sub(r'[^a-zа-яё0-9]+',' ',text,flags=re.I)
    return ' '.join(text.split())
def extract_candidate(r,batch,rowno):
    return {'candidate_id':f'{batch}-{rowno:03d}','batch_id':batch,'name':r.get('name',''),'source':r.get('source',''),'source_url':r.get('source_url',''),'operator_url':r.get('website_url',''),'address':r.get('address',''),'phone':r.get('phone',''),'latitude':r.get('latitude',''),'longitude':r.get('longitude',''),'object_type':r.get('object_type',''),'features':r.get('features',''),'price_text':r.get('price_text',''),'note':r.get('note',''),'observed_at':r.get('observed_at',''),'screening_status':'needs_review','possible_duplicate_of':'','map_venue_id':'','screening_reason':'Кандидат из архивной выгрузки; проверить по современным источникам и критериям включения.'}

archive=ROOT/'data'/'imports'
nn=read_csv(archive/'nn_seeds_2026-12-25.csv')
gorky=read_csv(archive/'gorky_seeds_2026-12-25.csv')
venues=read_table('venues.csv'); units=read_table('units.csv'); amenities=read_table('amenities.csv'); prices=read_table('price_observations.csv'); sources=read_table('sources.csv')
# Remove only prior output from this importer, so reruns remain idempotent.
new_ids={f'venue-{j:03d}' for j in range(48,55)}
venues=[v for v in venues if v['venue_id'] not in new_ids]
units=[u for u in units if not (u['venue_id'] in new_ids and u['unit_id'].startswith('venue-'))]
amenities=[a for a in amenities if not (a['venue_id'] in new_ids and a['amenity_id'].startswith('venue-'))]
prices=[p for p in prices if '-gorky-price-' not in p['price_observation_id']]
sources=[s for s in sources if not s['source_id'].startswith('chat-gorky-')]
by_name={v['name']:v for v in venues}
# Explicit name alignments: related display names from the two archived tables refer to the same candidate.
alias={
 'Varilka':'Varilka','Горьковский Чан':'Горьковский Чан','Шёпот':'Шёпот','Море':'Море','Шестое чувство':'Шестое чувство',
 'Дача на Горе-море':'Дача на Горе-море','Лес Клуб Атмосфера':'Лес Клуб Атмосфера','Хвоя':'Хвоя Нижний Новгород',
 'Берег Грифона':'Берег Грифона','CampFalcon':'CampFalcon','Точка Немо Нижний':'Точка Немо Нижний','GreenLand':'GreenLand',
 'Парк-отель Рассвет':'Рассвет'
}
new_specs={
 'Рябина':{'tier':'Смежный формат','kind':'Небольшой домик для 2 гостей у Горьковского моря','lat':'56.8071','lon':'43.3445','address':'Городецкий округ, Большой Суходол, 8А','distance':'70.2','belt':'main','note':'В архиве расстояние до берега оценивалось примерно в 200–250 м; геоточку и текущий чан проверить.'},
 'Полуостров Тишь':{'tier':'Смежный формат','kind':'Загородное размещение у Горьковского моря','lat':'','lon':'','address':'Сокольский муниципальный округ, деревня Галкино, улица Набережная, 10','note':'Старая каталожная запись; координаты и береговую линию подтвердить.'},
 'Bochekin Home':{'tier':'Смежный формат','kind':'Отдельный загородный дом','lat':'','lon':'','address':'Большой Суходол, точный адрес не указан','note':'Архив: дом около 80 м², 2 спальни, до 4 гостей; пляж примерно в 200 м. Связь с отдельным объявлением купольного домика не установлена.'},
 'Геосфера / эко-дом':{'tier':'Прямой аналог','kind':'Геодезическая сфера / эко-дом','lat':'','lon':'','address':'Большой Суходол, территория 2, участок 1','note':'Архив: 32 м², до 4 гостей; в объявлении упомянут чан, связь услуги и площадки нужно подтвердить.'},
 'Идеальная дача':{'tier':'Контекст','kind':'Большой загородный дом у воды','lat':'','lon':'','address':'Большой Суходол, точный адрес не указан','note':'Архив: около 200 м², 4 спальни, до 11 гостей; не прямой формат для пары.'},
 'Дом у Море-Спорта':{'tier':'Смежный формат','kind':'Отдельный дом у спортивной базы','lat':'','lon':'','address':'Большой Суходол, точный адрес не указан','note':'Архив: около 70 м², до 8 гостей; примерно 300 м до воды. Операторская связь с базой не подтверждена.'},
 'Море Спорта':{'tier':'Контекст','kind':'Спортивно-рекреационная база с размещением','lat':'','lon':'','address':'Городецкий округ, деревня Большой Суходол, территория Большой Суходол 1, дом 101','note':'Не прямой аналог; включён как ориентир инфраструктуры и спроса в кластере.'}}
# Preserve source IDs if rerun.
venues=[v for v in venues if not v['venue_id'].startswith('venue-048')]
for j,(name,spec) in enumerate(new_specs.items(),48):
    vid=f'venue-{j:03d}'
    official={'Море Спорта':'https://moresporta.com/'}.get(name,'')
    v={'venue_id':vid,'name':name,'object_type':spec['kind'],'competitor_tier':spec['tier'],'geographic_belt':spec.get('belt','unresolved'),'distance_to_project_km_approx':spec.get('distance',''),'project_reference':'43.958965,56.273891; approximate public beach point, not plot pin','latitude':spec['lat'],'longitude':spec['lon'],'geopoint_precision':'unlocated' if not spec['lat'] else 'archive_coordinate_needs_check','operational_status':'unconfirmed','verification_status':'new_candidate','official_site_url':official,'site_status':'Официальный сайт найден' if official else 'Официальный сайт не подтверждён','last_checked':'2026-12-26','notes':spec['note'],'address':spec['address'],'address_source_status':'archival_candidate','capacity_summary':'Проверить по отдельному юниту/источнику'}
    venues.append(v); by_name[name]=v

# Build the full archive intake. Keep candidates with no coordinate; do not silently discard or geocode by guess.
intake=[]
for i,r in enumerate(nn,1): intake.append(extract_candidate(r,'nn-archive',i))
for i,r in enumerate(gorky,1): intake.append(extract_candidate(r,'gorky-archive',i))
# Link existing/alias records. Candidate aliases are only a review aid; all original spellings remain intact.
for row in intake:
    match_name=alias.get(row['name'],row['name'])
    v=by_name.get(match_name)
    if not v:
        nr=norm(row['name'])
        matches=[x for x in venues if norm(x['name'])==nr]
        if matches: v=matches[0]
    if v:
        row['map_venue_id']=v['venue_id']; row['possible_duplicate_of']=v['venue_id']; row['screening_status']='linked_to_register'
        row['screening_reason']='Кандидат сопоставлен с текущей площадкой; первичная гео- и источниковая проверка остаётся отдельной.'
    elif row['name'] in new_specs:
        v=by_name[row['name']]; row['map_venue_id']=v['venue_id']; row['screening_status']='new_map_candidate'
        row['screening_reason']='Новый кандидат из дополнительной ветки; включён в реестр с архивным статусом.'
    else:
        # Obvious format keywords enter a relevant discovery queue; general accommodation stays for scope review.
        text=' '.join((row['name'],row['object_type'],row['features'])).lower()
        keys=('глэмп','a-frame','a frame','дом на воде','плавуч','ботел','бан','чан','купол','сфера','барн','у воды','на берегу','у горьковского моря','река','озеро','домик')
        relevant=any(k in text for k in keys)
        row['screening_status']='research_candidate' if relevant else 'scope_review'
        row['screening_reason']='Есть сигналы формата/воды; подтвердить объект и соответствие критериям.' if relevant else 'В архиве тип слишком общий; проверить критерии, не публиковать как конкурент без основания.'

# Preserve each source field and each distinct archived price observation from the focused Gorky file.
existing_source_ids={s['source_id'] for s in sources}
existing_price_ids={p['price_observation_id'] for p in prices}
archival_units={
 'Горьковский Чан':[('Дома','cabin',10,None,None),('Летние сафари-тенты','safari_tent',4,None,None)],
 'Шестое чувство':[('Дома разных типов','cabin',30,None,None)],
 'Дача на Горе-море':[('Дома','cabin',14,None,None)],
 'Рябина':[('Небольшой дом','tiny_house',1,2,2)],
 'Лес Клуб Атмосфера':[('Малый дом','house',None,None,5),('Большой дом 160 м²','house',None,None,15)],
 'Хвоя':[('Малые домики','cabin',None,None,None)],
 'Берег Грифона':[('Палатки и домики','tent_or_cabin',None,None,None)],
 'CampFalcon':[('A-dome','dome',4,None,None)],
 'Точка Немо Нижний':[('Эко-дома','eco_house',None,None,None)],
 'GreenLand':[('Загородное размещение','accommodation',None,None,None)],
 'Парк-отель Рассвет':[('Загородное размещение','accommodation',None,None,None)],
 'Полуостров Тишь':[('Загородное размещение','accommodation',None,None,None)],
 'Bochekin Home':[('Отдельный дом 80 м²','house',None,None,4)],
 'Геосфера / эко-дом':[('Геодезическая сфера 32 м²','geodesic_dome',None,None,4)],
 'Идеальная дача':[('Дом 200 м², четыре спальни','house',None,None,11)],
 'Дом у Море-Спорта':[('Дом 70 м², три спальни','house',None,None,8)],
 'Море Спорта':[('Жилые корпуса спортивной базы','context_accommodation',9,None,872)]}
for i,r in enumerate(gorky,1):
    candidate=next(c for c in intake if c['batch_id']=='gorky-archive' and c['candidate_id']==f'gorky-archive-{i:03d}')
    vid=candidate['map_venue_id']
    if not vid: continue
    sid=f'chat-gorky-{i:03d}'
    venue=next(v for v in venues if v['venue_id']==vid)
    if not venue.get('address') and r.get('address'):
        venue['address']=r['address']; venue['address_source_status']='archival_candidate_requires_check'
    if not venue.get('official_site_url') and r.get('website_url'):
        venue['official_site_url']=r['website_url']; venue['site_status']='Ссылка оператора из архива; актуальность не перепроверена'
    row_claims=[('type',r.get('object_type','')),('amenity',r.get('features','')),('address',r.get('address','')),('price',r.get('price_text',''))]
    for field,value in row_claims:
        source_id=f'{sid}-{field}'
        if not value or source_id in existing_source_ids: continue
        source_url=r.get('source_url','')
        kind='prior_chat_archive'
        evidence='archival_unverified'
        notes=r.get('note','')
        if field=='amenity' and not any(k in value.lower() for k in ('чан','бан','саун','вода','берег')):
            evidence='lead_only'
        sources.append({'source_id':source_id,'venue_id':vid,'source_kind':kind,'url':source_url,'publisher':'StayScout chat branch / gorky_seeds.csv','claim_scope':f'{field}: {value}','observed_at':r.get('observed_at') or '2026-12-25','evidence_status':evidence,'notes':notes})
        existing_source_ids.add(source_id)
    if r.get('website_url'):
        sid_site=f'{sid}-operator-link'
        if sid_site not in existing_source_ids:
            sources.append({'source_id':sid_site,'venue_id':vid,'source_kind':'operator_link_from_archive','url':r['website_url'],'publisher':'StayScout chat branch / gorky_seeds.csv','claim_scope':'URL оператора из архивной выгрузки; проверить домен и факты на странице','observed_at':r.get('observed_at') or '2026-12-25','evidence_status':'lead_only','notes':'Ссылка найдена в старом реестре, не является текущей проверкой.'})
            existing_source_ids.add(sid_site)
    # Add a separate unit row only when the archived text distinguishes a product or capacity.
    for n,(unit_name,unit_type,count,cmin,cmax) in enumerate(archival_units.get(r['name'],[]),1):
        uid=f'{vid}-gorky-unit-{i:03d}-{n:02d}'
        if any(u['unit_id']==uid for u in units): continue
        units.append({'unit_id':uid,'venue_id':vid,'unit_name':unit_name,'unit_type':unit_type,'unit_count':count or '', 'capacity_min':cmin or '', 'capacity_max':cmax or '', 'capacity_basis':r.get('object_type',''),'source_id':f'{sid}-type','verification_status':'archival_unverified','notes':r.get('note','')})
    if r.get('features'):
        aid=f'{vid}-gorky-amenity-{i:03d}'
        if not any(a['amenity_id']==aid for a in amenities):
            amenities.append({'amenity_id':aid,'venue_id':vid,'amenity_type':'archival_features','amenity_name':r['features'],'source_id':f'{sid}-amenity','verification_status':'archival_unverified','notes':r.get('note','')})
    if r.get('price_text') and not r['price_text'].lower().startswith(('нет тарифа','уточнить','по запросу')):
        pid=f'{vid}-gorky-price-{i:03d}'
        if pid not in existing_price_ids:
            prices.append({'price_observation_id':pid,'venue_id':vid,'unit_id':'','price_text':r['price_text'],'currency':'RUB','basis':'Архивный тариф из отдельной выборки; тип/дата могут отличаться','guest_count':'','stay_dates':'','day_type':'','package_inclusions':'','source_id':f'{sid}-price','observed_at':r.get('observed_at') or '2026-12-25','evidence_status':'archival_unverified','notes':r.get('note','')})
            existing_price_ids.add(pid)

write_csv(ROOT/'data'/'candidate_intake.csv',intake)
write_table('venues.csv',venues); write_table('units.csv',units); write_table('amenities.csv',amenities); write_table('price_observations.csv',prices); write_table('sources.csv',sources)
print(f'candidate_intake={len(intake)} linked_or_new={sum(bool(x["map_venue_id"]) for x in intake)} added_venues={len(new_specs)}')
