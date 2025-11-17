"""Scraper para últimos 10 sismos reportados por el IGP.

Este módulo expone `lambda_handler` para usarse en Lambda/Serverless
y funciones auxiliares para facilitar testing local.

Salida: lista de objetos con al menos: id, fecha, latitud, longitud, profundidad, magnitud, lugar, fuente
"""
import os
import hashlib
import json
import logging
from datetime import datetime

import requests
from bs4 import BeautifulSoup
import boto3
from dateutil import parser as dateparser

logger = logging.getLogger()
logger.setLevel(logging.INFO)


IGP_URL = "https://ultimosismo.igp.gob.pe/ultimo-sismo/sismos-reportados"


def fetch_page(url=IGP_URL, timeout=10):
    resp = requests.get(url, timeout=timeout)
    resp.raise_for_status()
    return resp.text


def make_id(record):
    # Crear id determinístico a partir de fecha+lat+lon+magnitud
    key = f"{record.get('fecha','')}-{record.get('lat','')}-{record.get('lon','')}-{record.get('magnitud','') }"
    return hashlib.sha1(key.encode('utf-8')).hexdigest()


def parse_igp_html(html, limit=10):
    """Parsea el HTML de la página IGP y devuelve hasta `limit` registros.

    Se intenta ser tolerante a cambios en la estructura: busca la primera tabla
    con encabezados que contengan palabras clave como 'Hora', 'Magnitud', 'Lat', 'Lon', 'Profundidad'.
    """
    soup = BeautifulSoup(html, 'html.parser')

    # Buscar tabla que parezca contener sismos
    candidate_tables = soup.find_all('table')
    table = None
    for t in candidate_tables:
        headers = [th.get_text(strip=True).lower() for th in t.find_all('th')]
        header_join = ' '.join(headers)
        if any(k in header_join for k in ('magnitud', 'profundidad', 'lat', 'lon', 'hora', 'fecha', 'lugar')):
            table = t
            break

    if table is None:
        # fallback: maybe rows are in divs
        rows = []
        for li in soup.select('li'):
            text = li.get_text(' ', strip=True)
            if 'magnitud' in text.lower():
                rows.append({'raw': text})
        return rows[:limit]

    headers = [th.get_text(strip=True).lower() for th in table.find_all('th')]
    results = []
    for row in table.find_all('tr'):
        cells = row.find_all(['td', 'th'])
        if not cells or len(cells) < 2:
            continue
        # align cells to headers if possible
        if len(headers) and len(cells) >= len(headers):
            item = {}
            for i, h in enumerate(headers):
                text = cells[i].get_text(' ', strip=True)
                item[h] = text
        else:
            # generic: join cell texts
            item = {'cols': [c.get_text(' ', strip=True) for c in cells]}

        # normalize common fields
        record = {}
        # Fecha / Hora
        for k in ('fecha', 'hora', 'fecha/hora', 'fecha y hora'):
            if k in item:
                try:
                    dt = dateparser.parse(item[k], dayfirst=True)
                    record['fecha'] = dt.isoformat()
                except Exception:
                    record['fecha'] = item[k]
                break

        # Lat / Lon
        for k in ('lat', 'latitud', 'latitude'):
            if k in item:
                record['lat'] = item[k]
                break
        for k in ('lon', 'long', 'longitud', 'longitude'):
            if k in item:
                record['lon'] = item[k]
                break

        # profundidad
        for k in ('profundidad', 'depth'):
            if k in item:
                record['profundidad'] = item[k]
                break

        # magnitud
        for k in ('magnitud', 'mag', 'magnitude'):
            if k in item:
                record['magnitud'] = item[k]
                break

        # lugar / ubicacion
        for k in ('lugar', 'ubicación', 'ubicacion', 'lugar/ubicación'):
            if k in item:
                record['lugar'] = item[k]
                break

        # if any key missing, try to extract from cols
        if 'cols' in item and not record:
            cols = item['cols']
            # best-effort mapping by common positions
            try:
                record['fecha'] = dateparser.parse(cols[0], dayfirst=True).isoformat()
            except Exception:
                record['fecha'] = cols[0]
            if len(cols) >= 6:
                record.setdefault('lat', cols[1])
                record.setdefault('lon', cols[2])
                record.setdefault('profundidad', cols[3])
                record.setdefault('magnitud', cols[4])
                record.setdefault('lugar', cols[5])

        # source
        record['fuente'] = 'IGP'
        # clean strings
        for k, v in list(record.items()):
            if isinstance(v, str):
                record[k] = v.strip()

        # id determinístico
        record['id'] = make_id(record)

        results.append(record)
        if len(results) >= limit:
            break

    return results


def store_to_dynamodb(items, table_name=None):
    table_name = table_name or os.environ.get('DDB_TABLE', 'IGP_Sismos')
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table(table_name)
    with table.batch_writer() as batch:
        for it in items:
            # ensure id is present
            if 'id' not in it:
                it['id'] = make_id(it)
            batch.put_item(Item=it)


def lambda_handler(event, context):
    """Lambda entrypoint: scrapea la página y guarda hasta 10 últimos sismos en DynamoDB."""
    try:
        html = fetch_page()
        items = parse_igp_html(html, limit=10)
        store_to_dynamodb(items)
        return {
            'statusCode': 200,
            'body': json.dumps({'count': len(items), 'items': items}, default=str)
        }
    except Exception as e:
        logger.exception('Error en scraping/almacenamiento')
        return {'statusCode': 500, 'body': str(e)}


if __name__ == '__main__':
    # Ejecutar localmente para prueba rápida
    html = fetch_page()
    items = parse_igp_html(html, limit=10)
    print(json.dumps(items, indent=2, ensure_ascii=False))
