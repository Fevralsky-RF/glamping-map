#!/usr/bin/env python3
"""Import GlampingINFO article entries as sourced candidates and venues."""
from __future__ import annotations
import csv, json, pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
MANIFEST=ROOT/'data/imports/glampinginfo_article_2026-12-26.json'
VENUE_IDS={f'article-{i:03d}':f'venue-{i+54:03d}' for i in range(1,18)}
REFERENCE='43.958965,56.273891; approximate public beach point, not plot pin'
CRITERIA=[('water_access','Доступ к воде'),('privacy','Приватность'),('architecture','Необычная архитектура'),('couple_product','Продукт для пары'),('year_round','Круглогодичность'),('spa_bath','Баня, чан или SPA'),('service_level','Уровень сервиса'),('price_segment','Ценовой сегмент'),('proximity','Близость к Нижнему Новгороду')]

def read_csv(name):
    with (ROOT/'data'/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write_csv(path,rows,fields=None):
    if fields is None:fields=list(rows[0]) if rows else []
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore',lineterminator='\n');w.writeheader();w.writerows(rows)
def read_table(name):return read_csv(name)
def write_table(name,rows):write_csv(ROOT/'data'/name,rows)

def main():
    manifest=json.loads(MANIFEST.read_text(encoding='utf-8'))
    venues=read_table('venues.csv'); units=read_table('units.csv'); amenities=read_table('amenities.csv'); prices=read_table('price_observations.csv'); sources=read_table('sources.csv'); intake=read_table('candidate_intake.csv'); fit=read_table('fit_assessments.csv')
    new_ids=set(VENUE_IDS.values())
    venues=[v for v in venues if v['venue_id'] not in new_ids]
    units=[u for u in units if u['venue_id'] not in new_ids]
    amenities=[a for a in amenities if a['venue_id'] not in new_ids]
    prices=[p for p in prices if p['venue_id'] not in new_ids]
    sources=[s for s in sources if not s['source_id'].startswith('glampinginfo-')]
    fit=[a for a in fit if a['venue_id'] not in new_ids]
    by_candidate={c['candidate_id']:c for c in intake}
    # The base archive importer rewrites these rows; this importer makes the linkage explicit.
    for article in manifest:
        aid=article['article_id']; vid=VENUE_IDS[aid]
        if article.get('archive_candidate_id'):
            cand=by_candidate.get(article['archive_candidate_id'])
            if cand:
                cand['map_venue_id']=vid; cand['possible_duplicate_of']=article.get('possible_duplicate_of','')
                cand['screening_status']='duplicate_review' if article.get('possible_duplicate_of') else 'linked_to_register'
                cand['screening_reason']='Сопоставлен со статьёй GlampingINFO; значения и уникальность сверяются по источникам площадки.'
        else:
            cid='glampinginfo-'+aid
            c={'candidate_id':cid,'batch_id':'glampinginfo-article-2026-12-26','name':article['name'],'source':'GlampingINFO: глэмпинги Нижегородской области','source_url':'https://glampinginfo.ru/glempingi-nizhegorodskoy-oblasti/','operator_url':article.get('site',''),'address':article.get('address',''),'phone':'','latitude':article.get('latitude',''),'longitude':article.get('longitude',''),'object_type':article.get('object_type',''),'features':article.get('description',''),'price_text':' | '.join(p['text'] for p in article.get('prices',[])),'note':article.get('notes',''),'observed_at':'2026-12-26','screening_status':'duplicate_review' if article.get('possible_duplicate_of') else 'new_map_candidate','possible_duplicate_of':article.get('possible_duplicate_of',''),'map_venue_id':vid,'screening_reason':'Кандидат добавлен из статьи; статья является вторичным источником, проверить оператора и геоточку.'}
            intake.append(c)
        article_sid=f'glampinginfo-{aid}-article'
        sources.append({'source_id':article_sid,'venue_id':vid,'source_kind':'catalog_article','url':'https://glampinginfo.ru/glempingi-nizhegorodskoy-oblasti/','publisher':'GlampingINFO','claim_scope':f"Включение в подборку и краткое описание: {article['description']}",'observed_at':'2026-12-26','evidence_status':'secondary_unverified','notes':'Подборка-каталог; использовать как направление проверки, а не как первичное подтверждение.'})
        site=article.get('site','')
        site_sid=''
        if site:
            site_sid=f'glampinginfo-{aid}-operator'
            sources.append({'source_id':site_sid,'venue_id':vid,'source_kind':'operator_channel' if 't.me/' in site else 'operator_site','url':site,'publisher':'Оператор','claim_scope':'Страница/канал оператора, подтверждает только опубликованные на ней сведения.','observed_at':'2026-12-26','evidence_status':'operator_source_found','notes':'Приоритетный источник; конкретные факты дополнены отдельными строками ниже.'})
        reference_url=article.get('reference_url','')
        if reference_url:
            sources.append({'source_id':f'glampinginfo-{aid}-reference','venue_id':vid,'source_kind':'secondary_listing','url':reference_url,'publisher':article.get('reference_publisher','Secondary source'),'claim_scope':'Additional listing page for later verification.','observed_at':'2026-12-26','evidence_status':'secondary_unverified','notes':article.get('notes','')})
        geo=article.get('geopoint_precision','unlocated')
        if article.get('latitude') and article.get('longitude'):
            coord_sid=f'glampinginfo-{aid}-coordinate'
            coordinate_kind='operator_pin' if geo=='operator_pin' else ('secondary_coordinate' if article.get('coordinate_source_url') else 'prior_archive_coordinate')
            coordinate_url=article.get('coordinate_source_url','')
            coordinate_publisher='Оператор' if geo=='operator_pin' else ('Каталог' if coordinate_url else 'Архив исходных кандидатов')
            coordinate_evidence='operator_verified' if geo=='operator_pin' else ('secondary_unverified' if coordinate_url else 'archival_unverified')
            sources.append({'source_id':coord_sid,'venue_id':vid,'source_kind':coordinate_kind,'url':coordinate_url,'publisher':coordinate_publisher,'claim_scope':f"Координаты площадки: {article['latitude']}, {article['longitude']}",'observed_at':'2026-12-26','evidence_status':coordinate_evidence,'notes':article.get('notes','')})
        status='duplicate_review' if article.get('possible_duplicate_of') else ('sources_found' if site else 'new_candidate')
        op='operator_presence_found' if site and article['article_id']!='article-005' else 'unconfirmed'
        venues.append({'venue_id':vid,'name':article['name'],'object_type':article['object_type'],'competitor_tier':article['tier'],'geographic_belt':article.get('belt','unresolved'),'distance_to_project_km_approx':article.get('distance',''),'project_reference':REFERENCE,'latitude':article.get('latitude',''),'longitude':article.get('longitude',''),'geopoint_precision':geo,'operational_status':op,'verification_status':status,'official_site_url':site,'site_status':'Сайт/канал оператора найден' if site else 'Официальный сайт не подтверждён','last_checked':'2026-12-26','notes':article.get('notes',''),'address':article.get('address',''),'address_source_status':'secondary_or_archive' if not site else 'operator_or_catalog_source_found','capacity_summary':article.get('capacity_summary','Проверить по отдельному юниту/источнику')})
        for n,u in enumerate(article.get('units',[]),1):
            sid=site_sid if article.get('unit_source')=='operator' and site_sid else article_sid
            units.append({'unit_id':f'{vid}-article-unit-{n:02d}','venue_id':vid,'unit_name':u['name'],'unit_type':u['type'],'unit_count':u.get('count',''),'capacity_min':u.get('min',''),'capacity_max':u.get('max',''),'capacity_basis':article.get('capacity_summary',''),'source_id':sid,'verification_status':'source_specific' if article.get('unit_source')=='operator' and site_sid else 'secondary_unverified','notes':article.get('notes','')})
        for n,a in enumerate(article.get('amenities',[]),1):
            amenities.append({'amenity_id':f'{vid}-article-amenity-{n:02d}','venue_id':vid,'amenity_type':'article_or_operator_described','amenity_name':a,'source_id':site_sid if article.get('amenity_source')=='operator' and site_sid else article_sid,'verification_status':'operator_source_found' if article.get('amenity_source')=='operator' and site_sid else 'secondary_unverified','notes':article.get('notes','')})
        for n,p in enumerate(article.get('prices',[]),1):
            sid=f'glampinginfo-{aid}-price-{n:02d}'
            sources.append({'source_id':sid,'venue_id':vid,'source_kind':'operator_price' if p['status']=='operator_page' else ('prior_archive_price' if p['status']=='archival_unverified' else 'secondary_price'),'url':p.get('url',''),'publisher':'Оператор' if p['status']=='operator_page' else 'Каталог/архив','claim_scope':f"Цена: {p['text']}",'observed_at':p.get('observed_at','2026-12-26'),'evidence_status':p['status'],'notes':p.get('basis','')})
            prices.append({'price_observation_id':f'{vid}-article-price-{n:02d}','venue_id':vid,'unit_id':'','price_text':p['text'],'currency':'RUB','basis':p.get('basis',''),'guest_count':'','stay_dates':'','day_type':'','package_inclusions':'','source_id':sid,'observed_at':p.get('observed_at','2026-12-26'),'evidence_status':p['status'],'notes':p.get('basis','')})
        for key,label in CRITERIA:
            fit.append({'venue_id':vid,'dimension':key,'dimension_label':label,'score_0_to_2':'','assessment_status':'not_assessed','source_id':'','rationale':''})
    write_table('venues.csv',venues); write_table('units.csv',units); write_table('amenities.csv',amenities); write_table('price_observations.csv',prices); write_table('sources.csv',sources); write_table('candidate_intake.csv',intake); write_table('fit_assessments.csv',fit)
    print(f'article_entries={len(manifest)} added_venues={len(new_ids)} venues={len(venues)} mapped={sum(bool(v["latitude"] and v["longitude"]) for v in venues)} unlocated={sum(not(v["latitude"] and v["longitude"]) for v in venues)} candidates={len(intake)} units={len(units)} amenities={len(amenities)} prices={len(prices)} sources={len(sources)} fit_assessments={len(fit)}')
if __name__=='__main__':main()
