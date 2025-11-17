# 🌎 Web Scraper - IGP Sismos Perú

Scraper automatizado de datos sísmicos del Instituto Geofísico del Perú (IGP).

**URL objetivo:** https://ultimosismo.igp.gob.pe/ultimo-sismo/sismos-reportados

---

## 🚀 Inicio Rápido

### 1️⃣ Instalar Dependencias

```cmd
pip install -r requirements.txt
```

### 2️⃣ Diagnosticar el Sitio

```cmd
python debug_scraper.py
```

Este script te dirá:
- ✅ Si los datos están en el HTML (usa `scrap_table.py`)
- ⚠️ Si se cargan con JavaScript (usa `scrap_table_selenium.py`)
- 🔍 Estructura de las tablas encontradas

### 3️⃣ Ejecutar el Scraper

**Opción A - Simple (si los datos están en HTML):**
```cmd
python scrap_table.py
```

**Opción B - Selenium (si hay JavaScript):**
```cmd
pip install selenium webdriver-manager
python scrap_table_selenium.py
```

---

## 📁 Archivos del Proyecto

| Archivo | Descripción |
|---------|-------------|
| **`scrap_table.py`** | Scraper simple con BeautifulSoup |
| **`scrap_table_selenium.py`** | Scraper robusto con Selenium (maneja JavaScript) |
| **`debug_scraper.py`** | Herramienta de diagnóstico - EMPIEZA AQUÍ |
| **`serverless.yml`** | Configuración para AWS Lambda |
| **`requirements.txt`** | Dependencias Python |
| **`QUICK_START.md`** | 📖 Guía rápida ilustrada |
| **`SETUP_GUIDE.md`** | 📚 Guía detallada de configuración |

---

## 📊 Datos Extraídos

Cada registro incluye:
```json
{
  "id": "hash-único",
  "codigo_igp": "IGP/CENSIS/RS 2025-0762",
  "lugar": "8 km al E de Máncora, Talara - Piura",
  "fecha": "2025-11-17T09:15:26",
  "magnitud": "3.8",
  "fuente": "IGP"
}
```

---

## 🔧 Métodos Disponibles

### Método 1: BeautifulSoup (Rápido)
✅ Rápido y ligero  
❌ No funciona si JavaScript carga los datos

```cmd
python scrap_table.py
```

### Método 2: Selenium (Recomendado)
✅ Maneja JavaScript y contenido dinámico  
✅ Ve la página como un navegador real  
❌ Más lento y pesado

```cmd
python scrap_table_selenium.py
```

### Método 3: API Directa (Ideal)
Si encuentras el endpoint de API:
1. Abre DevTools (F12) → Network → XHR
2. Busca peticiones JSON con datos de sismos
3. Usa esa URL directamente con `requests`

---

## ☁️ Deploy a AWS Lambda

### Configurar Credenciales AWS
```cmd
aws configure
```

### Deploy con Serverless Framework
```cmd
npm install -g serverless
serverless deploy
```

**Nota:** Para usar Selenium en Lambda, necesitas:
- Lambda Layer con Chromium/ChromeDriver
- O usar contenedor Docker con Chrome

---

## 🐛 Troubleshooting

| Problema | Solución |
|----------|----------|
| "No se encontró tabla" | Usa `scrap_table_selenium.py` |
| "No module named X" | `pip install -r requirements.txt` |
| "python not found" | Reinstala Python y marca "Add to PATH" |
| Datos vacíos | Ejecuta `debug_scraper.py` primero |

---

## 📚 Documentación

- **QUICK_START.md** - Lee esto primero
- **SETUP_GUIDE.md** - Guía detallada paso a paso

---

## ⚙️ Configuración

### Variables de Entorno

```bash
DDB_TABLE=IGP_Sismos  # Nombre de tabla DynamoDB (default)
```

### Modificar Límite de Registros

En `scrap_table.py` o `scrap_table_selenium.py`:
```python
items = parse_igp_html(html, limit=20)  # Cambiar de 10 a 20
```

---

## 📝 Notas Importantes

1. **Respeta el servidor**: No hagas scraping excesivo
2. **User-Agent**: Ya configurado en el código
3. **JavaScript**: El sitio IGP probablemente usa DataTables (JavaScript)
4. **Alternativa**: Busca si IGP tiene una API oficial

---

## 🎯 Recomendación

**EMPIEZA CON:**
```cmd
python debug_scraper.py
```

Este script te guiará sobre qué método usar.

---

## 📞 Soporte

Para más detalles, consulta:
- `QUICK_START.md` - Guía visual rápida
- `SETUP_GUIDE.md` - Guía completa de configuración
- `debug_scraper.py` - Herramienta de diagnóstico
