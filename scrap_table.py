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
    """Obtiene el HTML de la página IGP con headers apropiados."""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'es-PE,es;q=0.9,en;q=0.8',
    }
    resp = requests.get(url, headers=headers, timeout=timeout)
    resp.raise_for_status()
    return resp.text


def make_id(record):
    # Crear id determinístico a partir de fecha+lat+lon+magnitud
    key = f"{record.get('fecha','')}-{record.get('lat','')}-{record.get('lon','')}-{record.get('magnitud','') }"
    return hashlib.sha1(key.encode('utf-8')).hexdigest()


def parse_igp_html(html, limit=10):
    """Parsea el HTML de la página IGP y devuelve hasta `limit` registros.

    El sitio IGP muestra una tabla con columnas:
    - Código IGP (ej: IGP/CENSIS/RS 2025-0762)
    - Lugar/Ubicación
    - Fecha/Hora
    - Magnitud
    - Link al reporte
    """
    soup = BeautifulSoup(html, 'html.parser')

    # Buscar tabla que parezca contener sismos
    candidate_tables = soup.find_all('table')
    table = None
    for t in candidate_tables:
        # Buscar por estructura de DataTable o contenido típico
        text_content = t.get_text(' ', strip=True).lower()
        if 'magnitud' in text_content or 'igp/censis' in text_content:
            table = t
            break

    if table is None:
        logger.warning("No se encontró tabla de sismos. La página puede cargar datos dinámicamente.")
        return []

    results = []
    tbody = table.find('tbody')
    if tbody:
        rows = tbody.find_all('tr')
    else:
        rows = table.find_all('tr')
    
    for row in rows:
        cells = row.find_all(['td', 'th'])
        if not cells or len(cells) < 4:
            continue
        
        # Extraer valores de las celdas
        cell_texts = [c.get_text(' ', strip=True) for c in cells]
        
        # Detectar si es fila de encabezado
        if any('magnitud' in txt.lower() or 'fecha' in txt.lower() for txt in cell_texts):
            continue
        
        record = {}
        
        # Estructura esperada: [Código IGP, Lugar, Fecha/Hora, Magnitud, Link]
        # O puede variar según la versión del sitio
        
        if len(cell_texts) >= 4:
            # Intento 1: Identificar columnas por contenido
            codigo_igp = None
            lugar = None
            fecha_hora = None
            magnitud = None
            
            for i, txt in enumerate(cell_texts):
                txt_lower = txt.lower()
                
                # Código IGP (contiene IGP/CENSIS/RS)
                if 'igp/censis' in txt_lower or 'rs 20' in txt_lower:
                    codigo_igp = txt
                    record['codigo_igp'] = txt
                
                # Fecha (contiene / y :)
                elif '/' in txt and ':' in txt and not fecha_hora:
                    fecha_hora = txt
                    try:
                        dt = dateparser.parse(txt, dayfirst=True)
                        record['fecha'] = dt.isoformat()
                        record['fecha_raw'] = txt
                    except Exception as e:
                        logger.warning(f"No se pudo parsear fecha '{txt}': {e}")
                        record['fecha'] = txt
                
                # Magnitud (número decimal pequeño, típicamente 3.0-9.0)
                elif txt.replace('.', '').replace(',', '').isdigit() and not magnitud:
                    try:
                        mag_float = float(txt.replace(',', '.'))
                        if 2.0 <= mag_float <= 10.0:
                            magnitud = txt
                            record['magnitud'] = txt
                    except:
                        pass
                
                # Lugar (texto descriptivo, contiene "km", "al", ubicación)
                elif 'km' in txt_lower and not lugar:
                    lugar = txt
                    record['lugar'] = txt
            
            # Si no se identificó por contenido, usar posiciones estándar
            if not record:
                # Formato común: [vacio/codigo, lugar, fecha, magnitud, link]
                if len(cell_texts) == 5:
                    record['codigo_igp'] = cell_texts[0]
                    record['lugar'] = cell_texts[1]
                    record['fecha_raw'] = cell_texts[2]
                    record['magnitud'] = cell_texts[3]
                    try:
                        dt = dateparser.parse(cell_texts[2], dayfirst=True)
                        record['fecha'] = dt.isoformat()
                    except:
                        record['fecha'] = cell_texts[2]
                elif len(cell_texts) == 4:
                    # Sin columna de código
                    record['lugar'] = cell_texts[0]
                    record['fecha_raw'] = cell_texts[1]
                    record['magnitud'] = cell_texts[2]
                    try:
                        dt = dateparser.parse(cell_texts[1], dayfirst=True)
                        record['fecha'] = dt.isoformat()
                    except:
                        record['fecha'] = cell_texts[1]
        
        # Añadir metadata
        if record and ('lugar' in record or 'magnitud' in record):
            record['fuente'] = 'IGP'
            
            # Limpiar strings
            for k, v in list(record.items()):
                if isinstance(v, str):
                    record[k] = v.strip()
            
            # Generar ID determinístico
            record['id'] = make_id(record)
            
            results.append(record)
            
            if len(results) >= limit:
                break
    
    if not results:
        logger.warning(f"No se extrajeron datos. HTML preview: {html[:500]}")
    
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
