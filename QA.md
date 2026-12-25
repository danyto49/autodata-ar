# Verificación de AutoData AR 1.0.0

Fecha de comprobación: 25/12/2026. Python 3.12, FastAPI 0.141.1, Starlette 1.6.0, Pydantic 2.13.4, Uvicorn 0.52.1, HTTPX 0.28.1 en el entorno local.

| Pasada | Resultado |
|---|---|
| 1. Funcional | 9/9: catálogo, paginación, filtro, fechas, documentación, atribución y resultados conocidos de fuente. |
| 2. Adversarial | 9/9: inyección SQL, límites, fechas inválidas, año, modelo no exacto, provincia fuera de cobertura, métodos mutables, ausencia y CSV mal formado o repetido. |
| 3. Regresión e integración | 18/18; servidor Uvicorn local: HTTP 200 en salud y serie real con total 4.067. |
| Datos | Hash ZIP de fuente coincidente; reconstrucción de la muestra idéntica byte a byte; 96 filas agregadas. |
| Dependencias | pip check: no se detectaron requisitos rotos. |

Observaciones reales: Starlette emitió una advertencia de deprecación de HTTPX para TestClient; las pruebas pasaron. No se instaló HTTPX2. No se verificó disponibilidad externa de las versiones fijadas ni se ejecutó el workflow remoto de GitHub. Swagger/ReDoc requieren los recursos web de sus interfaces; el esquema OpenAPI y la API funcionan localmente. No se realizaron pruebas de carga ni de despliegue en Internet.

No se afirma cobertura nacional completa para todos los modelos. La muestra no contiene precios ni información individual.
