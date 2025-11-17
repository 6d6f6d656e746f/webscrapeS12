# 🌎 Cómo hacer un Webscraper para IGP Sismos - RESUMEN

## 📌 Tu Situación Actual

Necesitas scrapear datos de: **https://ultimosismo.igp.gob.pe/ultimo-sismo/sismos-reportados**

### ⚠️ Desafío Principal
Este sitio usa **JavaScript/DataTables** para cargar los datos dinámicamente, por lo que un scraper simple con `requests + BeautifulSoup` puede no funcionar.

---

## 🎯 Soluciones (3 Métodos)

### **Método 1: BeautifulSoup Simple** ⚡ (Más rápido, puede no funcionar)

**Cuándo usar:** Si el HTML contiene los datos directamente.

**Archivos:**
- `scrap_table.py` - Ya actualizado con mejoras

**Pros:** Rápido, bajo consumo de recursos  
**Contras:** No funciona si JavaScript carga los datos

**Probar:**
```bash
python debug_scraper.py  # Ver si hay datos en el HTML
python scrap_table.py    # Ejecutar scraper simple
```

---

### **Método 2: Selenium** 🌟 (Recomendado, más robusto)

**Cuándo usar:** Cuando JavaScript carga los datos (más probable en este caso).

**Archivos:**
- `scrap_table_selenium.py` - Scraper con Selenium

**Pros:** Maneja JavaScript, ve la página como un navegador real  
**Contras:** Más lento, requiere más recursos

**Instalación:**
```bash
pip install selenium webdriver-manager
```

**Ejecutar:**
```bash
python scrap_table_selenium.py
```

---

### **Método 3: API Directa** 🚀 (Ideal si existe)

**Cuándo usar:** Si encuentras el endpoint de API que usa el sitio.

**Cómo encontrarlo:**
1. Abre https://ultimosismo.igp.gob.pe/ultimo-sismo/sismos-reportados
2. Presiona **F12** → Tab **Network** (Red)
3. Filtra por **XHR** o **Fetch**
4. Recarga la página
5. Busca peticiones que devuelvan JSON con datos de sismos
6. Copia la URL y úsala directamente

**Ventajas:** Más rápido, datos estructurados en JSON, más confiable

---

## 🚀 Guía Rápida de Inicio

### Paso 1: Arreglar tu instalación de Python
```bash
# Reinstala Python desde: https://www.python.org/downloads/
# Marca "Add Python to PATH" durante la instalación
```

### Paso 2: Instalar dependencias
```bash
pip install -r requirements.txt
```

### Paso 3: Probar qué método funciona
```bash
# Primero: Diagnosticar
python debug_scraper.py

# Si encuentra datos → Usar método simple:
python scrap_table.py

# Si NO encuentra datos → Usar Selenium:
python scrap_table_selenium.py
```

---

## 📊 Estructura de Datos Obtenida

Cada sismo extraído tendrá:
```json
{
  "id": "hash-único-generado",
  "codigo_igp": "IGP/CENSIS/RS 2025-0762",
  "lugar": "8 km al E de Máncora, Talara - Piura",
  "fecha": "2025-11-17T09:15:26",
  "fecha_raw": "17/11/2025 09:15:26",
  "magnitud": "3.8",
  "fuente": "IGP"
}
```

---

## 📁 Archivos en tu Proyecto

| Archivo | Propósito |
|---------|-----------|
| `scrap_table.py` | Scraper simple (BeautifulSoup) |
| `scrap_table_selenium.py` | Scraper robusto (Selenium) |
| `debug_scraper.py` | Herramienta de diagnóstico |
| `SETUP_GUIDE.md` | Guía detallada de configuración |
| `requirements.txt` | Dependencias Python |
| `serverless.yml` | Config para AWS Lambda |

---

## 🐛 Troubleshooting

### "No se encontró tabla de sismos"
→ La página usa JavaScript. Usa `scrap_table_selenium.py`

### "No module named 'requests'"
→ Instala dependencias: `pip install -r requirements.txt`

### "python: command not found"
→ Python no está en PATH. Reinstala Python y marca "Add to PATH"

### "No se extrajeron datos"
→ Ejecuta `python debug_scraper.py` y revisa `debug_full_html.html`

### La tabla está vacía en el HTML
→ 100% confirmado que usa JavaScript. Usa Selenium o busca la API

---

## ⚡ Mejores Prácticas

1. **Respeta el servidor**: Añade delays entre requests
2. **User-Agent**: Ya configurado en el código
3. **Manejo de errores**: Implementado con try/except
4. **Logging**: Activado para debugging
5. **Rate limiting**: No scrapes cada segundo en producción

---

## 🎓 Conceptos Clave

### ¿Por qué usar Selenium?
Muchos sitios modernos cargan datos con JavaScript **después** de que el HTML inicial se carga. `requests` solo obtiene el HTML inicial (vacío), pero Selenium ejecuta el JavaScript como un navegador real.

### ¿Qué es DataTables?
Es una librería JavaScript popular para mostrar tablas interactivas. Carga los datos dinámicamente, por eso necesitas Selenium o encontrar la API.

### ID Determinístico
El código genera un ID único basado en fecha+lugar+magnitud. Esto previene duplicados en la base de datos.

---

## 📞 Próximos Pasos

1. ✅ Arregla tu instalación de Python
2. ✅ Instala dependencias: `pip install -r requirements.txt`
3. ✅ Ejecuta: `python debug_scraper.py`
4. ✅ Según el resultado, usa `scrap_table.py` o `scrap_table_selenium.py`
5. ✅ Verifica los datos en `sismos_output.json`
6. ✅ Deploy a AWS Lambda con `serverless deploy` (cuando funcione localmente)

---

## 💡 Recomendación Final

**EMPIEZA CON**: `python debug_scraper.py`

Este script te dirá exactamente qué método usar y qué problemas hay.

¡Buena suerte! 🚀
