# AutoData AR 🇦🇷

API REST de consulta de **actividad registral automotor en Argentina**, construida con FastAPI, Pydantic y SQLite. Una demostración reproducible con datos oficiales abiertos: explora modelos exactos y series mensuales con cobertura explícita, sin inventar valores faltantes.

> **Alcance:** tres descripciones registrales y tres jurisdicciones seleccionadas, enero–noviembre de 2026. No es un censo de modelos ni una plataforma de tasación. Los registros administrativos no equivalen a ventas cerradas, cantidad de vehículos únicos, demanda comercial ni precios.

## Arrancar

Requiere Python 3.12. Desde la raíz:

```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn autodata.main:app --host 127.0.0.1 --port 8000
```

Abrir <http://127.0.0.1:8000/docs> para la documentación interactiva Swagger o <http://127.0.0.1:8000/redoc> para ReDoc.

| Ruta | Uso |
|---|---|
| GET /health | Estado básico del servicio |
| GET /v1/fuente | Cobertura, procedencia, licencia y advertencias |
| GET /v1/vehiculos | Catálogo exacto, filtro por marca y paginación |
| GET /v1/transferencias | Serie mensual por marca, modelo, año y provincia opcional |

Ejemplo (cualquier shell con curl; en PowerShell usar curl.exe):

```bash
curl -G http://127.0.0.1:8000/v1/transferencias \
  --data-urlencode "marca=VOLKSWAGEN" \
  --data-urlencode "modelo=GOL TREND 1.6 MSI" \
  --data-urlencode "anio=2017"
```

La consulta devuelve 4.067 trámites registrados a nivel nacional en los once meses de la muestra. Cada resultado incluye procedencia, estado y los meses observados. Para una jurisdicción o versión no disponible no se inventan registros; las jurisdicciones admitidas figuran en /v1/fuente.

**Interpretación:** `null` significa que no existe una observación utilizable (no equivale a cero); una cifra provincial es una cota inferior por supresión previa de celdas pequeñas, aunque tenga los once meses. No se deben sumar provincias para obtener el total nacional. Una descripción nacional con meses no observados tiene `total_exacto=false`. No se fusionan modelos que sólo se parecen. Una consulta con modelo fuera de muestra recibe HTTP 404 y parámetros inválidos reciben 422.

## Arquitectura

- Esquema OpenAPI generado automáticamente, límites de paginación y filtros tipados.
- Consultas SQL parametrizadas. CSV inmutable y validado al iniciar, con SQLite en memoria por consulta: sin credenciales o instalación de un servidor.
- Modelo relacional simple y claves compuestas para una futura migración a PostgreSQL; esa migración aún no está implementada.
- API de sólo lectura, sin datos personales ni operaciones financieras. Demo local: no hay autenticación ni despliegue público, y no debe exponerse sin una revisión de infraestructura, limitación de tasa y seguridad.

## Datos y atribución

Fuente: **Dirección Nacional de los Registros Nacionales de la Propiedad del Automotor y Créditos Prendarios (DNRPA), Ministerio de Justicia de Argentina**. [Transferencias de autos](https://datos.jus.gob.ar/es_AR/dataset/transferencias-de-autos), actualización 11/12/2026, corte 30/11/2026. [Creative Commons BY 4.0](https://creativecommons.org/licenses/by/4.0/). AutoData AR no está afiliado a la DNRPA.

Transformaciones: extracción de tres descripciones exactas de una instantánea agregada previamente por mes, código, descripción, año y tipo. Las celdas provinciales de 1–2 trámites habían sido suprimidas. Se agruparon los códigos con la misma descripción, marca y año; no se incorporaron datos de titulares. Se retienen solamente Buenos Aires, CABA y Córdoba para el detalle regional. La muestra nacional conserva las tres descripciones exactas.

`data/sample.csv` contiene 96 filas agregadas reales. Su SHA-256 es `a9087a1579568b559338cd9f38d68ffda3084be79fa1afce5fdd1596c8f85f6c`. El script `scripts/build_sample.py` reproduce exactamente la extracción desde el ZIP agregado de origen (no incluido), identificado por hash SHA-256 verificado en el script. El portal oficial publica datos más amplios; este repositorio no descarga ni replica sus registros individuales. El conjunto abierto transformado conserva CC BY 4.0.

## Pruebas y CI

```bash
python -m pip install -r requirements-dev.txt
python -m unittest tests.test_functional -v
python -m unittest tests.test_adversarial -v
python -m unittest discover -v
```

El workflow de GitHub Actions repite la suite en Python 3.12. Consulte QA.md para las verificaciones realizadas localmente.

## Próximos pasos

Importación periódica desde agregados autorizados y versionados, PostgreSQL e índices para el conjunto grande, autenticación y límites de tasa según uso. Ninguna de estas funciones se afirma como implementada.
