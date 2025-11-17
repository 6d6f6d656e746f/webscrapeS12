# API Web Scraping - IGP últimos sismos

Este proyecto contiene una función Lambda (Serverless Framework) que hace web scraping de los últimos 10 sismos reportados por el Instituto Geofísico del Perú (IGP) en
https://ultimosismo.igp.gob.pe/ultimo-sismo/sismos-reportados y almacena los registros en una tabla DynamoDB llamada `IGP_Sismos`.

Archivos clave:
- `scrap_table.py`: scraper y Lambda handler.
- `serverless.yml`: definición de la función y recurso DynamoDB.
- `requirements.txt`: dependencias Python.

Uso local (pruebas):

1. Crear un entorno virtual e instalar dependencias:

```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

2. Ejecutar localmente el scraper (imprime resultados):

```cmd
python scrap_table.py
```

Despliegue Serverless:

- Configura tus credenciales AWS (CLI / environment variables).
- Instala serverless CLI y despliega:

```cmd
npm install -g serverless
serverless deploy
```

Notas:
- La función por defecto intentará usar la tabla `IGP_Sismos`. Puedes cambiarla usando la variable de entorno `DDB_TABLE`.
- Si quieres usar un Role existente en `serverless.yml`, reemplaza `iamRoleStatements` por `iam.role: arn:aws:iam::ACCOUNT:role/YourRole`.
