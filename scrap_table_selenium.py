"""Scraper para últimos sismos reportados por el IGP usando Selenium.

Esta versión usa Selenium para manejar contenido cargado dinámicamente con JavaScript.
Requiere: pip install selenium webdriver-manager

Uso local:
    python scrap_table_selenium.py

Para Lambda, considera usar AWS Lambda Layers con Chrome/Chromium.
"""
import os
import hashlib
import json
import logging
from datetime import datetime
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import boto3
from dateutil import parser as dateparser

logger = logging.getLogger()
logger.setLevel(logging.INFO)

IGP_URL = "https://ultimosismo.igp.gob.pe/ultimo-sismo/sismos-reportados"


def make_id(record):
    """Crear id determinístico a partir de datos clave."""
    key = f"{record.get('fecha','')}-{record.get('lugar','')}-{record.get('magnitud','')}"
    return hashlib.sha1(key.encode('utf-8')).hexdigest()


def fetch_page_selenium(url=IGP_URL, timeout=30, headless=True):
    """Obtiene el HTML de la página usando Selenium para manejar JavaScript.
    
    Args:
        url: URL a scrapear
        timeout: Tiempo máximo de espera en segundos
        headless: Si True, ejecuta Chrome sin interfaz gráfica
    
    Returns:
        HTML de la página después de que JavaScript haya cargado
    """
    chrome_options = Options()
    
    if headless:
        chrome_options.add_argument("--headless")
    
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
    
    # Inicializar driver
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    
    try:
        logger.info(f"Cargando página: {url}")
        driver.get(url)
        
        # Esperar a que la tabla se cargue
        # Buscar elemento que indique que los datos están cargados
        wait = WebDriverWait(driver, timeout)
        
        # Estrategia 1: Esperar a que aparezca la tabla
        try:
            wait.until(EC.presence_of_element_located((By.TAG_NAME, "table")))
            logger.info("Tabla encontrada")
        except:
            logger.warning("No se encontró tabla con timeout")
        
        # Estrategia 2: Esperar un poco más para asegurar que DataTables termine
        time.sleep(3)
        
        # Obtener HTML completo
        html = driver.page_source
        logger.info(f"HTML obtenido: {len(html)} caracteres")
        
        return html
        
    finally:
        driver.quit()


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
    
    logger.info(f"Tablas encontradas: {len(candidate_tables)}")
    
    for i, t in enumerate(candidate_tables):
        # Buscar por estructura de DataTable o contenido típico
        text_content = t.get_text(' ', strip=True).lower()
        logger.info(f"Tabla {i} preview: {text_content[:200]}")
        
        if 'magnitud' in text_content or 'igp/censis' in text_content or 'sismo' in text_content:
            table = t
            logger.info(f"Usando tabla {i}")
            break
    
    if table is None:
        logger.error("No se encontró tabla de sismos. La página puede no haber cargado correctamente.")
        # Guardar HTML para debugging
        with open('debug_html.html', 'w', encoding='utf-8') as f:
            f.write(html)
        logger.info("HTML guardado en debug_html.html para inspección")
        return []
    
    results = []
    tbody = table.find('tbody')
    if tbody:
        rows = tbody.find_all('tr')
    else:
        rows = table.find_all('tr')
    
    logger.info(f"Filas encontradas: {len(rows)}")
    
    for idx, row in enumerate(rows):
        cells = row.find_all(['td', 'th'])
        if not cells or len(cells) < 3:
            continue
        
        # Extraer valores de las celdas
        cell_texts = [c.get_text(' ', strip=True) for c in cells]
        
        logger.debug(f"Fila {idx}: {cell_texts}")
        
        # Detectar si es fila de encabezado
        if any('magnitud' in txt.lower() or 'fecha' in txt.lower() or 'lugar' in txt.lower() for txt in cell_texts):
            logger.debug(f"Saltando encabezado: {cell_texts}")
            continue
        
        record = {}
        
        # Identificar columnas por contenido
        codigo_igp = None
        lugar = None
        fecha_hora = None
        magnitud = None
        
        for i, txt in enumerate(cell_texts):
            if not txt or txt.strip() == '':
                continue
                
            txt_lower = txt.lower()
            
            # Código IGP (contiene IGP/CENSIS/RS)
            if 'igp/censis' in txt_lower or (txt.startswith('IGP') and 'RS' in txt):
                codigo_igp = txt
                record['codigo_igp'] = txt
            
            # Fecha (contiene / y :, formato típico DD/MM/YYYY HH:MM:SS)
            elif '/' in txt and ':' in txt and not fecha_hora:
                fecha_hora = txt
                try:
                    dt = dateparser.parse(txt, dayfirst=True)
                    record['fecha'] = dt.isoformat()
                    record['fecha_raw'] = txt
                except Exception as e:
                    logger.warning(f"No se pudo parsear fecha '{txt}': {e}")
                    record['fecha'] = txt
                    record['fecha_raw'] = txt
            
            # Magnitud (número decimal pequeño, típicamente 2.0-9.0)
            elif not magnitud:
                try:
                    mag_float = float(txt.replace(',', '.'))
                    if 2.0 <= mag_float <= 10.0:
                        magnitud = txt
                        record['magnitud'] = txt
                except:
                    pass
            
            # Lugar (texto descriptivo, contiene "km", "al", ubicación)
            elif ('km' in txt_lower or 'al' in txt_lower.split()) and not lugar and len(txt) > 10:
                lugar = txt
                record['lugar'] = txt
        
        # Validar que tengamos datos mínimos
        if not record or len(record) < 2:
            logger.debug(f"Fila {idx} descartada por datos insuficientes: {cell_texts}")
            continue
        
        # Añadir metadata
        record['fuente'] = 'IGP'
        
        # Limpiar strings
        for k, v in list(record.items()):
            if isinstance(v, str):
                record[k] = v.strip()
        
        # Generar ID determinístico
        record['id'] = make_id(record)
        
        results.append(record)
        logger.info(f"Registro {len(results)}: {record.get('lugar', 'N/A')} - Mag: {record.get('magnitud', 'N/A')}")
        
        if len(results) >= limit:
            break
    
    if not results:
        logger.warning("No se extrajeron datos. Revisa debug_html.html")
    else:
        logger.info(f"Total de registros extraídos: {len(results)}")
    
    return results


def store_to_dynamodb(items, table_name=None):
    """Guarda items en DynamoDB."""
    table_name = table_name or os.environ.get('DDB_TABLE', 'IGP_Sismos')
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table(table_name)
    
    with table.batch_writer() as batch:
        for it in items:
            if 'id' not in it:
                it['id'] = make_id(it)
            batch.put_item(Item=it)
    
    logger.info(f"{len(items)} items guardados en DynamoDB tabla {table_name}")


def lambda_handler(event, context):
    """Lambda entrypoint: scrapea la página y guarda hasta 10 últimos sismos en DynamoDB.
    
    NOTA: Para usar Selenium en Lambda, necesitas:
    1. Lambda Layer con Chromium y ChromeDriver
    2. O usar imagen de contenedor Docker con Chrome preinstalado
    """
    try:
        html = fetch_page_selenium()
        items = parse_igp_html(html, limit=10)
        
        if items:
            store_to_dynamodb(items)
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'count': len(items),
                'items': items
            }, default=str, ensure_ascii=False)
        }
    except Exception as e:
        logger.exception('Error en scraping/almacenamiento')
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }


if __name__ == '__main__':
    # Configurar logging para ver detalles
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    print("=" * 80)
    print("🌎 Scraper de Sismos IGP - Versión Selenium")
    print("=" * 80)
    
    try:
        html = fetch_page_selenium(headless=False)  # headless=False para ver el navegador
        items = parse_igp_html(html, limit=10)
        
        print("\n" + "=" * 80)
        print(f"✅ {len(items)} sismos extraídos:")
        print("=" * 80)
        print(json.dumps(items, indent=2, ensure_ascii=False))
        
        # Guardar a archivo
        with open('sismos_output.json', 'w', encoding='utf-8') as f:
            json.dump(items, f, indent=2, ensure_ascii=False)
        
        print("\n" + "=" * 80)
        print("📄 Datos guardados en sismos_output.json")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        logger.exception("Error en ejecución")
