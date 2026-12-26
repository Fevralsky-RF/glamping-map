#!/usr/bin/env python3
"""Convert the pre-normalized glamping venue snapshot to normalized CSV tables."""
from __future__ import annotations
import csv, json, pathlib, re, urllib.parse
ROOT = pathlib.Path(__file__).resolve().parents[1]
PREFIX = 'const VENUES = '
raw = (ROOT / 'data' / 'imports' / 'venues_legacy_2026-12-25.js').read_text(encoding='utf-8')
venues = json.loads(raw[len(PREFIX):].rstrip(' ;\n'))

# Approximate project reference only: public point for the Molitovsky backwater beach,
# not the plot boundary. Replace after the project parcel pin is confirmed.
REF_LON, REF_LAT = 43.958965, 56.273891
BELTS = {
'Плавучая ива':(.8,'near'),'Тихая гавань • экопарк и ботель':(.7,'near'),'ТГО «Ока»':(2.4,'near'),
'Глэмпинг «ДК Лэнд»':(3.3,'near'),'Глэмпинг «Близко» у Гребного канала':(8.4,'near'),'Юхро':(17.1,'near'),
'Елховка SPA':(15.7,'near'),'Ривер':(24.9,'near'),'Лесной Оазис':(11.3,'near'),'Море':(67.2,'main'),
'Шёпот':(65.8,'main'),'Varilka':(62.7,'main'),'Gorkiy Village':(63.8,'main'),'Горьковский Чан':(65.7,'main'),
'Шестое чувство':(67.2,'main'),'Акватория':(67.2,'main'),'Дача на Горе-море':(68.8,'main'),'Rodina Residence':(69.0,'main'),
'Изумрудное':(69.6,'main'),'Хвоя Нижний Новгород':(70.1,'main'),'Мыс':(97.8,'main'),'Точка Немо Нижний':(97.9,'main'),
'Юркинский мыс':(98.0,'main'),'Берег Грифона':(114.6,'regional'),'CampFalcon':(124.4,'regional'),
'Горе-Море':(67.0,'main'),'Лагуна-Юг':(63.5,'main'),'Афрейм Фокино':(116.2,'regional'),
'Васильсурская слобода':(122.4,'regional'),'Точка на Волге':(44.3,'main'),'Афрейм Чилл':(44.6,'main'),
'Panorama Village':(43.7,'main'),'GreenLand':(73.9,'main'),'БарнБаш':(68.9,'main'),'Рассвет':(67.7,'main'),
'Серфлагерь':(65.2,'main'),'Лес Клуб Атмосфера':(70.3,'main'),'Узола Парк':(44.0,'main'),'ENSOPARK':(11.8,'near'),
'Усадьба Банная • Гребной канал':(8.2,'near'),'Фрегат • Гребной канал':(8.8,'near'),'Порт Тортуга':(9.0,'near'),
'Терраса Нижний':(8.9,'near'),'Три Кита':(16.3,'near'),'Зелёный островок':(18.6,'near'),
'Лесная сказка':(15.5,'near'),'Сосновый дворик':(36.1,'main')}
OFFICIAL = {x['name']:x['site_url'] for x in venues if x.get('site_url')}

# Keep the independent tables separate: one venue can have several unit types, amenities and prices.
venue_fields=['venue_id','name','object_type','competitor_tier','geographic_belt','distance_to_project_km_approx','project_reference','latitude','longitude','geopoint_precision','operational_status','verification_status','official_site_url','site_status','last_checked','notes']
unit_fields=['unit_id','venue_id','unit_name','unit_type','unit_count','capacity_min','capacity_max','capacity_basis','source_id','verification_status','notes']
amenity_fields=['amenity_id','venue_id','amenity_type','amenity_name','source_id','verification_status','notes']
price_fields=['price_observation_id','venue_id','unit_id','price_text','currency','basis','guest_count','stay_dates','day_type','package_inclusions','source_id','observed_at','evidence_status','notes']
source_fields=['source_id','venue_id','source_kind','url','publisher','claim_scope','observed_at','evidence_status','notes']

def write_csv(name, fields, rows):
    with (ROOT/'data'/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore',lineterminator='\n'); w.writeheader(); w.writerows(rows)

source_rows=[]; venue_rows=[]; unit_rows=[]; amenity_rows=[]; price_rows=[]
for v in venues:
    vid=v['id']; nm=v['name']; distance,belt=BELTS[nm]
    official=OFFICIAL.get(nm,'')
    direct_source_id=f'{vid}-official' if official else ''
    archive_id=f'{vid}-archive'
    search_id=f'{vid}-search'
    # The old KML is provenance for inherited candidate rows, not independent current verification.
    source_rows.append({'source_id':archive_id,'venue_id':vid,'source_kind':'prior_research_archive','url':'','publisher':'NN Research Update KML (25.12.2026)','claim_scope':'Наличие карточки, архивная формулировка цены и архивная координата; по отдельности не подтверждают текущую работу или факт','observed_at':'2026-12-25','evidence_status':'archival_unverified','notes':'Внутренний исторический источник; URL не переносится в открытую базу.'})
    if official:
        source_rows.append({'source_id':direct_source_id,'venue_id':vid,'source_kind':'operator_site_or_channel','url':official,'publisher':'Оператор','claim_scope':'Официальная страница объекта; подтверждает только опубликованные на ней факты','observed_at':'2026-12-26','evidence_status':'operator_source_found','notes':'Не считать подтверждением цены/вместимости, если конкретное утверждение не указано на странице.'})
    search_url=v.get('source_url','')
    if search_url:
        source_rows.append({'source_id':search_id,'venue_id':vid,'source_kind':'discovery_search','url':search_url,'publisher':'Поисковый запрос','claim_scope':'Поисковая ссылка для продолжения проверки, не доказательство факта','observed_at':'2026-12-26','evidence_status':'lead_only','notes':'Не цитировать как источник установленного факта.'})
    status='sources_found' if official else 'new_candidate'
    active='unconfirmed'
    if official and nm in {'Тихая гавань • экопарк и ботель','Юхро','Ривер','Море','Шёпот','Горьковский Чан','Varilka','Фрегат • Гребной канал','Порт Тортуга','Елховка SPA'}: active='operator_presence_found'
    geo='archive_coordinate_needs_check'
    if 'конфликт' in v.get('note','').lower(): geo='conflicting_coordinate'
    venue_rows.append({'venue_id':vid,'name':nm,'object_type':v.get('kind',''),'competitor_tier':v.get('tier',''),'geographic_belt':belt,'distance_to_project_km_approx':distance,'project_reference':'43.958965,56.273891; approximate public beach point, not plot pin','latitude':v.get('lat',''),'longitude':v.get('lon',''),'geopoint_precision':geo,'operational_status':active,'verification_status':status,'official_site_url':official,'site_status':v.get('site_status','Official URL not verified'),'last_checked':'2026-12-26','notes':v.get('note','')})

    cap=v.get('capacity','Не указана в доступной карточке; уточнить у оператора')
    # Structured accommodation unit rows only where the inherited record or a current operator page distinguishes one.
    unit_specs={
      'Глэмпинг «Близко» у Гребного канала':[('Домик','bar house',None,2,4,'Каталог; вторичный источник')],
      'Елховка SPA':[('Домик','house',3,None,None,'Операторский Telegram: три домика; вместимость не указана')],
      'Ривер':[('A-frame','A-frame',4,2,4,'Официальный сайт: A-frame до 4 гостей; 4 домика')],
      'Море':[('A-frame / панорамный дом','cabin',None,2,4,'Каталог: 2–4 на дом; площадка до 46 гостей')],
      'Шёпот':[('A-frame','A-frame',None,2,4,'Официальный сайт'),('Большой A-frame / barn','cabin',None,2,6,'Официальный сайт')],
      'Горьковский Чан':[('Дома разных типов','cabin',5,2,15,'Каталог: 5 домов, диапазон зависит от типа; не суммировать')],
      'Varilka':[('Отдельный дом','cabin',4,None,None,'Официальный сайт: четыре дома; вместимость отдельных домов не указана')],
      'Тихая гавань • экопарк и ботель':[('Ботель / экодом','botel_or_eco_home',None,None,None,'Оператор подтверждает тип, вместимость не указана')],
    }
    for i,(un,ut,count,cmin,cmax,basis) in enumerate(unit_specs.get(nm,[]),1):
        sid=direct_source_id or archive_id
        unit_rows.append({'unit_id':f'{vid}-unit-{i:02d}','venue_id':vid,'unit_name':un,'unit_type':ut,'unit_count':count or '', 'capacity_min':cmin or '', 'capacity_max':cmax or '', 'capacity_basis':basis,'source_id':sid,'verification_status':'source_specific' if direct_source_id else 'secondary_or_archival','notes':'Вместимость отдельного типа размещения; не равна вместимости всей площадки.'})
    if nm=='Юхро':
        unit_rows.append({'unit_id':f'{vid}-service-bath','venue_id':vid,'unit_name':'Банный комплекс с юртой и чаном','unit_type':'service_not_accommodation','unit_count':1,'capacity_min':'','capacity_max':10,'capacity_basis':'Официальная страница банного комплекса: до 10 человек','source_id':direct_source_id or archive_id,'verification_status':'source_specific','notes':'Услуга, не единица ночного размещения.'})

    note=(v.get('note','')+' '+v.get('kind','')).lower()
    known=[]
    for needle,amenity in [('чан','чан'),('бан','баня'),('саун','сауна'),('плавуч','размещение на воде'),('ботел','ботель'),('вода','у воды'),('река','у воды'),('озер','у воды'),('мор','у воды')]:
        if needle in note and amenity not in known: known.append(amenity)
    for i,amenity in enumerate(known,1):
        amenity_rows.append({'amenity_id':f'{vid}-amenity-{i:02d}','venue_id':vid,'amenity_type':amenity,'amenity_name':amenity,'source_id':archive_id,'verification_status':'archival_unverified','notes':'Из предварительной карточки; сверить по источнику оператора.'})

    price_text=v.get('price','Цена не найдена; запросить у оператора')
    price_source_id=direct_source_id if v.get('price_source_type')=='Официальный сайт' else archive_id
    evidence='operator_page' if v.get('price_source_type')=='Официальный сайт' else ('not_found' if price_text.startswith('Цена не найдена') else 'archival_unverified')
    price_rows.append({'price_observation_id':f'{vid}-price-001','venue_id':vid,'unit_id':'','price_text':price_text,'currency':'RUB','basis':v.get('price_basis',''),'guest_count':'','stay_dates':'','day_type':'','package_inclusions':'','source_id':price_source_id,'observed_at':v.get('checked_at','2026-12-25'),'evidence_status':evidence,'notes':'Тарифы по разным домам/датам не объединять. Архивная цифра не является действующим предложением.'})

write_csv('venues.csv',venue_fields,venue_rows)
write_csv('units.csv',unit_fields,unit_rows)
write_csv('amenities.csv',amenity_fields,amenity_rows)
write_csv('price_observations.csv',price_fields,price_rows)
write_csv('sources.csv',source_fields,source_rows)
print(f'venues={len(venue_rows)} units={len(unit_rows)} amenities={len(amenity_rows)} prices={len(price_rows)} sources={len(source_rows)}')
