"""Reviewed seller JSONL feed, dry-run by default; no URL fetching or trust registration."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.core.commerce import STORE_SOURCE
from app.core.taxonomy import normalize
from app.db.session import SessionLocal
from app.importers.domestic_crawls import check_model_qualifiers
from app.importers.offer_quality import import_captures
from app.importers.refresh_stores import LOCAL_STOCK_REVIEW
from app.importers.store_links import normalize_url
from app.models.catalog import Shoe
from app.schemas.offers import OfferInput, StockItem
from app.services.offers import fingerprint, map_product, refresh_offers


class PartnerRow(BaseModel):
    model_config=ConfigDict(extra='forbid')
    shoe_id:int=Field(gt=0)
    shoe_name:str=Field(max_length=240)
    brand:str=Field(max_length=120)
    retailer_id:str=Field(max_length=120)
    retailer:str=Field(max_length=200)
    url:str=Field(max_length=8192)
    product_title:str=Field(min_length=1,max_length=2000)
    variant_key:str|None=None
    price_toman:int=Field(gt=0,le=1000000000)
    checked_at:AwareDatetime
    availability:str
    inventory:list[StockItem]=Field(default_factory=list,max_length=500)
    seller_quality_statement:str|None=Field(default=None,max_length=12000)
    shipping_cost_toman:int|None=Field(default=None,ge=0,le=1000000000)
    shipping_scope:str='unknown'
    return_policy_url:str|None=None
    return_window_days:int|None=Field(default=None,ge=0,le=365)
    delivery_days_max:int|None=Field(default=None,ge=0,le=365)


def ingest(session, rows):
    keys=set()
    count=0
    for row in rows:
        if row.retailer_id in LOCAL_STOCK_REVIEW:
            raise ValueError('Domestic inventory requires independent local stock review')
        shoe=session.get(Shoe,row.shoe_id)
        if shoe is None or (normalize(shoe.name),normalize(shoe.brand))!=(normalize(row.shoe_name),normalize(row.brand)):
            raise ValueError('Feed model identity does not match canonical catalog')
        url=normalize_url(row.url)
        marker=re.sub(r'[\W_]+',' ',normalize(shoe.name)).strip()
        source_marker=re.sub(r'[\W_]+',' ',normalize(row.product_title+' '+unquote(urlsplit(url).path))).strip()
        if not re.search(r'(?<!\w)'+re.escape(marker)+r'(?!\w)',source_marker):
            raise ValueError('Exact model marker missing from title/URL; independent mapping review required')
        check_model_qualifiers(row.product_title,url,shoe.name)
        product=f'{row.shoe_id}:model' if row.variant_key is None else f'{row.shoe_id}:variant:{row.variant_key}'
        value=OfferInput(source=STORE_SOURCE,external_id=fingerprint(['iran','IR',url]),
                         source_product_id=product,retailer_id=row.retailer_id,retailer=row.retailer,
                         variant_key=row.variant_key,price=row.price_toman,currency='IRT',market='iran',country='IR',
                         url=url,checked_at=row.checked_at,snapshot=row.checked_at,availability=row.availability,
                         inventory=row.inventory,url_type='direct_product',match_status='reviewed_exact_model',
                         verification_status='reviewed_partner_snapshot',store_product_title=row.product_title,
                         shipping_cost_toman=row.shipping_cost_toman,shipping_scope=row.shipping_scope,
                         shipping_checked_at=row.checked_at if row.shipping_cost_toman is not None else None,
                         return_policy_url=row.return_policy_url,return_window_days=row.return_window_days,
                         delivery_days_max=row.delivery_days_max)
        if value.key in keys:
            raise ValueError('Duplicate listing in seller feed')
        keys.add(value.key)
        map_product(session,STORE_SOURCE,product,shoe.id,row.variant_key)
        result=refresh_offers(session,shoe.id,STORE_SOURCE,[value.model_dump(mode='json',exclude={'key','price_amount'})])
        if result['rejected']:
            raise ValueError('Seller feed refresh rejected')
        if row.seller_quality_statement:
            import_captures(session,[dict(shoe_id=shoe.id,offer_key=value.key,source_url=url,
                             captured_at=row.checked_at.isoformat(),product_text=row.seller_quality_statement,
                             identity_reviewed=True)])
        count+=1
    return dict(processed=count,unique_listings=len(keys),source=STORE_SOURCE,missing_rows_retired=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file',type=Path)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    if args.file.stat().st_size>10_000_000:
        parser.error('Feed exceeds 10MB')
    rows=[PartnerRow.model_validate_json(line) for line in args.file.read_text().splitlines() if line.strip()]
    if not 1<=len(rows)<=1000:
        parser.error('Provide 1..1000 reviewed listings')
    with SessionLocal() as session:
        result=ingest(session,rows)
        if args.apply:
            session.commit()
        else:
            session.rollback()
    print(json.dumps(dict(result,applied=args.apply),default=str))


if __name__=='__main__':
    main()
