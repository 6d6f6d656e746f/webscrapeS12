"""Script de debugging para entender la estructura de la página IGP.

Este script te ayuda a:
1. Ver el HTML crudo que devuelve la página
2. Identificar si los datos se cargan con JavaScript
3. Encontrar la estructura exacta de la tabla

Uso:
    python debug_scraper.py
"""
import requests
from bs4 import BeautifulSoup

IGP_URL = "https://ultimosismo.igp.gob.pe/ultimo-sismo/sismos-reportados"

def main():
    print("=" * 80)
    print("🔍 DEBUG - Scraper IGP Sismos")
    print("=" * 80)
    print(f"\n📡 Obteniendo página: {IGP_URL}\n")
    
    # Headers para simular navegador
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'es-PE,es;q=0.9,en;q=0.8',
    }
    
    try:
        response = requests.get(IGP_URL, headers=headers, timeout=15)
        response.raise_for_status()
        html = response.text
        
        print(f"✅ Página obtenida: {len(html)} caracteres\n")
        print("=" * 80)
        
        # Guardar HTML completo
        with open('debug_full_html.html', 'w', encoding='utf-8') as f:
            f.write(html)
        print("💾 HTML completo guardado en: debug_full_html.html")
        
        # Analizar con BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        
        # Buscar todas las tablas
        print("\n" + "=" * 80)
        print("📊 TABLAS ENCONTRADAS")
        print("=" * 80)
        
        tables = soup.find_all('table')
        print(f"\nNúmero de tablas: {len(tables)}\n")
        
        for i, table in enumerate(tables):
            print(f"\n--- TABLA {i+1} ---")
            print(f"Clases: {table.get('class', 'N/A')}")
            print(f"ID: {table.get('id', 'N/A')}")
            
            # Encabezados
            headers = table.find_all('th')
            if headers:
                print(f"Encabezados ({len(headers)}):")
                for h in headers:
                    print(f"  - {h.get_text(strip=True)}")
            
            # Filas
            rows = table.find_all('tr')
            print(f"Filas: {len(rows)}")
            
            # Mostrar primeras 3 filas
            print("\nPrimeras 3 filas:")
            for j, row in enumerate(rows[:3]):
                cells = row.find_all(['td', 'th'])
                if cells:
                    cell_texts = [c.get_text(strip=True) for c in cells]
                    print(f"  Fila {j+1}: {cell_texts}")
            
            # Texto completo (preview)
            text = table.get_text(' ', strip=True)
            print(f"\nTexto (primeros 300 caracteres):")
            print(f"  {text[:300]}...")
        
        # Verificar si hay DataTables o JavaScript
        print("\n" + "=" * 80)
        print("🔬 ANÁLISIS DE JAVASCRIPT")
        print("=" * 80)
        
        scripts = soup.find_all('script')
        print(f"\nScripts encontrados: {len(scripts)}")
        
        datatable_found = False
        ajax_found = False
        
        for script in scripts:
            script_text = script.get_text()
            if 'DataTable' in script_text or 'dataTable' in script_text:
                datatable_found = True
                print("\n⚠️  DataTable detectado - La tabla puede cargarse dinámicamente")
            if 'ajax' in script_text.lower() or 'fetch' in script_text.lower():
                ajax_found = True
                print("⚠️  AJAX/Fetch detectado - Los datos pueden venir de una API")
        
        if datatable_found or ajax_found:
            print("\n" + "=" * 80)
            print("⚠️  ADVERTENCIA: Contenido Dinámico Detectado")
            print("=" * 80)
            print("\nLa página usa JavaScript para cargar datos.")
            print("Opciones:")
            print("  1. Usar Selenium: python scrap_table_selenium.py")
            print("  2. Buscar la API en DevTools (F12 → Network → XHR)")
            print("  3. Revisar debug_full_html.html para más detalles")
        else:
            print("\n✅ No se detectó JavaScript complejo - BeautifulSoup debería funcionar")
        
        # Buscar posibles endpoints de API
        print("\n" + "=" * 80)
        print("🔍 BUSCANDO POSIBLES APIs")
        print("=" * 80)
        
        for script in scripts:
            if script.get('src'):
                print(f"  Script externo: {script['src']}")
        
        # Buscar enlaces o referencias a APIs
        links = soup.find_all(['a', 'link'])
        api_keywords = ['api', 'json', 'data', 'sismos']
        print("\nEnlaces con keywords (api, json, data):")
        for link in links:
            href = link.get('href', '')
            if any(keyword in href.lower() for keyword in api_keywords):
                print(f"  {href}")
        
        print("\n" + "=" * 80)
        print("✅ ANÁLISIS COMPLETO")
        print("=" * 80)
        print("\nArchivos generados:")
        print("  - debug_full_html.html (revisar en navegador)")
        print("\nPróximos pasos:")
        print("  1. Abrir debug_full_html.html en un navegador")
        print("  2. Buscar la tabla de sismos manualmente")
        print("  3. Si la tabla está vacía, usar scrap_table_selenium.py")
        print("  4. O buscar el endpoint de API en DevTools del navegador")
        
    except requests.RequestException as e:
        print(f"❌ Error al obtener la página: {e}")
    except Exception as e:
        print(f"❌ Error inesperado: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
