"""API read-only for an explicitly limited official-data sample."""
from contextlib import closing
from pathlib import Path
from typing import Annotated
import csv
import sqlite3

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

SOURCE = {
    "organismo": "DNRPA – Ministerio de Justicia de Argentina",
    "url": "https://datos.jus.gob.ar/es_AR/dataset/transferencias-de-autos",
    "licencia": "CC BY 4.0",
    "licencia_url": "https://creativecommons.org/licenses/by/4.0/",
    "actualizacion": "2026-12-11", "corte": "2026-11-30",
    "cobertura": "muestra de tres descripciones registrales exactas; tres jurisdicciones seleccionadas",
    "transformacion": "agregación por descripción, año, mes y jurisdicción; celdas provinciales de 1–2 trámites suprimidas antes de agrupar",
    "aviso": "Trámites registrales administrativos; no ventas, vehículos únicos, demanda comercial ni precios.",
}
MONTHS = tuple(f"2026-{m:02}" for m in range(1, 12))
PROVINCES = ("Buenos Aires", "Ciudad Autónoma de Buenos Aires", "Córdoba")
DATA = Path(__file__).resolve().parent.parent / "data" / "sample.csv"
def load_sample(path: Path = DATA):
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != ["mes","marca","modelo","anio","provincia","tramites"]:
            raise ValueError("Esquema inválido")
        rows = []
        seen = set()
        for row in reader:
            month, brand, model, province = (row[k] for k in ("mes","marca","modelo","provincia"))
            year, count = int(row["anio"]), int(row["tramites"])
            key = month, brand, model, year, province
            if (month not in MONTHS or not brand or not model or year < 1886 or year > 2026
                or (province and province not in PROVINCES) or count < (3 if province else 1)
                or key in seen):
                raise ValueError(f"Registro inválido o repetido: {key}")
            seen.add(key)
            rows.append((*key,count))
        if not rows:
            raise ValueError("Muestra vacía")
        return tuple(rows)
ROWS = load_sample()

def db():
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE activity (
      mes TEXT NOT NULL, marca TEXT NOT NULL, modelo TEXT NOT NULL,
      anio INTEGER NOT NULL, provincia TEXT NOT NULL, tramites INTEGER NOT NULL,
      PRIMARY KEY(mes,marca,modelo,anio,provincia))""")
    con.executemany("INSERT INTO activity VALUES (?,?,?,?,?,?)", ROWS)
    return con

class Vehicle(BaseModel):
    marca: str
    modelo: str
    anio: int
class MonthCount(BaseModel):
    mes: str
    tramites: int | None
    estado: str
class Series(BaseModel):
    vehiculo: Vehicle
    provincia: str | None
    serie: list[MonthCount]
    suma_observada: int | None
    meses_observados: int
    total_exacto: bool
    fuente: dict[str, str]
class ListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    resultados: list[Vehicle]
    fuente: dict[str,str]

app = FastAPI(title="AutoData AR", version="1.0.0",
              description="Muestra oficial de actividad registral. No representa precios o ventas.")
Short = Annotated[str, Query(min_length=1, max_length=120)]
Month = Annotated[str, Query(pattern=r"^2026-(0[1-9]|1[01])$")]
Year = Annotated[int, Query(ge=1886, le=2026)]
@app.get("/health")
def health():
    return {"status":"ok"}
@app.get("/v1/fuente")
def source():
    return {**SOURCE, "meses":MONTHS, "jurisdicciones":PROVINCES}
@app.get("/v1/vehiculos", response_model=ListResponse)
def vehicles(marca: Annotated[str | None, Query(max_length=120,min_length=1)] = None,
             limit: Annotated[int, Query(ge=1,le=100)] = 20,
             offset: Annotated[int, Query(ge=0,le=10000)] = 0):
    where = "provincia = ''"
    params = []
    if marca is not None:
        where += " AND marca = ?"
        params.append(marca.strip().upper())
    query = "SELECT DISTINCT marca,modelo,anio FROM activity WHERE " + where
    with closing(db()) as con:
        count = con.execute("SELECT COUNT(*) FROM (" + query + ")",params).fetchone()[0]
        rows = con.execute(query+" ORDER BY marca,modelo,anio LIMIT ? OFFSET ?",[*params,limit,offset]).fetchall()
    return {"total":count,"limit":limit,"offset":offset,"resultados":[dict(r) for r in rows],"fuente":SOURCE}

@app.get("/v1/transferencias", response_model=Series)
def series(marca: Short, modelo: Short, anio: Year,
           desde: Month = "2026-01", hasta: Month = "2026-11",
           provincia: Annotated[str | None, Query(min_length=1,max_length=100)] = None):
    if desde > hasta:
        raise HTTPException(422,"El inicio debe ser menor o igual al fin.")
    brand, model = marca.strip().upper(), modelo.strip().upper()
    if provincia is not None and provincia not in PROVINCES:
        raise HTTPException(422,"Jurisdicción fuera de la muestra; consultar /v1/fuente.")
    with closing(db()) as con:
        if not con.execute("SELECT 1 FROM activity WHERE marca=? AND modelo=? AND anio=? AND provincia='' LIMIT 1",
                           (brand,model,anio)).fetchone():
            raise HTTPException(404,"Descripción exacta fuera de la muestra; consultar /v1/vehiculos.")
        values = dict(con.execute("SELECT mes,tramites FROM activity WHERE marca=? AND modelo=? AND anio=? AND provincia=? AND mes BETWEEN ? AND ?",
                  (brand,model,anio,provincia or "",desde,hasta)).fetchall())
    series = []
    for month in MONTHS:
        if desde <= month <= hasta:
            series.append({"mes":month,"tramites":values.get(month),
                           "estado":("cota_inferior" if provincia else "observado") if month in values else "sin_observacion"})
    exact = provincia is None and len(values) == len(series)
    return {"vehiculo": {"marca":brand,"modelo":model,"anio":anio},
            "provincia":provincia,"serie":series,"suma_observada":sum(values.values()) if values else None,
            "meses_observados":len(values),"total_exacto":exact,"fuente":SOURCE}
