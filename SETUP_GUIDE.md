# Guía de Configuración - Webscraper IGP Sismos

## 🎯 Objetivo
Scrape datos de sismos desde https://ultimosismo.igp.gob.pe/ultimo-sismo/sismos-reportados

## 📋 Requisitos Previos

### 1. Instalar Python correctamente
- Descarga Python 3.8+ desde https://www.python.org/downloads/
- **IMPORTANTE**: Durante la instalación, marca "Add Python to PATH"
- Verifica la instalación: `python --version` o `py --version`

### 2. Instalar dependencias

```bash
# Opción 1: Si python funciona
python -m pip install -r requirements.txt

# Opción 2: Si py funciona
py -m pip install -r requirements.txt

# Opción 3: Instalar manualmente
pip install beautifulsoup4 requests boto3 python-dateutil
```

## 🔧 Problema Actual & Solución

### El sitio IGP usa JavaScript para cargar datos

La página **carga los datos dinámicamente** con JavaScript/DataTables, por lo que el HTML inicial puede estar vacío.

### Soluciones:

#### **Opción A: Usar Selenium (Recomendado)**

Selenium simula un navegador real y espera a que el JavaScript cargue los datos.

**Instalar Selenium:**
```bash
pip install selenium webdriver-manager
```

**Código mejorado:**
Ver `scrap_table_selenium.py`

#### **Opción B: Buscar la API subyacente**

El sitio puede tener un endpoint JSON que sirve los datos. Inspecciona la pestaña Network en DevTools del navegador:

1. Abre https://ultimosismo.igp.gob.pe/ultimo-sismo/sismos-reportados
2. Presiona F12 → Tab "Network" (Red)
3. Filtra por "XHR" o "Fetch"
4. Busca peticiones que devuelvan JSON con los datos de sismos
5. Usa esa URL directamente en el scraper

#### **Opción C: Usar la API oficial del IGP (si existe)**

Verifica si IGP tiene una API pública documentada.

## 🚀 Cómo Ejecutar

### Test Local (BeautifulSoup - actual):
```bash
python scrap_table.py
```

### Test Local (con Selenium):
```bash
python scrap_table_selenium.py
```

### Deploy a AWS Lambda:
```bash
serverless deploy
```

## 📊 Estructura de Datos Esperada

Cada registro debe tener:
```json
{
  "id": "hash-único",
  "codigo_igp": "IGP/CENSIS/RS 2025-0762",
  "lugar": "8 km al E de Máncora, Talara - Piura",
  "fecha": "2025-11-17T09:15:26",
  "fecha_raw": "17/11/2025 09:15:26",
  "magnitud": "3.8",
  "fuente": "IGP"
}
```

## 🐛 Debugging

Si no se extraen datos:

1. **Verifica que la página cargó correctamente:**
   ```python
   html = fetch_page()
   print(html[:1000])  # Ver primeros 1000 caracteres
   ```

2. **Inspecciona las tablas encontradas:**
   ```python
   soup = BeautifulSoup(html, 'html.parser')
   tables = soup.find_all('table')
   print(f"Tablas encontradas: {len(tables)}")
   for i, t in enumerate(tables):
       print(f"Tabla {i}: {t.get_text()[:200]}")
   ```

3. **Usa Selenium si el HTML está vacío**

## ⚡ Mejores Prácticas

1. **Respeta el sitio**: Añade delays entre requests
2. **Usa User-Agent**: Ya implementado en el código
3. **Maneja errores**: El código tiene try/except
4. **Caché**: No scrapes más seguido de lo necesario
5. **Rate limiting**: Para producción, limita las peticiones

## 📝 Notas

- La tabla puede tener diferentes números de columnas según la versión del sitio
- El código es tolerante a cambios en la estructura
- Si el scraper falla, revisa primero si el HTML de la página cambió
- Considera usar la API oficial si está disponible
