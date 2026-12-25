"""Extract a fixed, openly licensed aggregated sample; never process individual records."""
import argparse
import collections
import csv
import hashlib
import io
import pathlib
import zipfile

PIN = "ed1e71033f6749c85969f8cd1270c30a14b88f97c6861ed76c188052daabbf17"
MODELS = {("ALFA ROMEO", "145 TS GT 1.8 16V", 1998),
          ("CHEVROLET", "PRISMA JOY 4P 1.4 N LS MT", 2017),
          ("VOLKSWAGEN", "GOL TREND 1.6 MSI", 2017)}
FIELDS = ["mes", "marca", "modelo", "anio", "provincia", "tramites"]
PROVINCES = {"Buenos Aires", "Ciudad Autónoma de Buenos Aires", "Córdoba"}
def build(source: pathlib.Path, target: pathlib.Path):
    if hashlib.sha256(source.read_bytes()).hexdigest() != PIN:
        raise ValueError("El archivo no coincide con la versión agregada documentada.")
    sums = collections.Counter()
    with zipfile.ZipFile(source) as archive:
        for regional, name in [(False, "transferencias_modelo_anio_mes.csv"),
                               (True, "transferencias_modelo_anio_provincia_mes.csv")]:
            with archive.open("dnrpa_actividad_2026/" + name) as file:
                for row in csv.DictReader(io.TextIOWrapper(file, encoding="utf-8-sig"), delimiter=";"):
                    model = (row["marca"], row["modelo"], int(row["anio_modelo"]))
                    if model not in MODELS:
                        continue
                    province = row.get("provincia_registro", "")
                    if regional and province not in PROVINCES:
                        continue
                    sums[(row["mes"], *model, province)] += int(row["tramites_registrados"])
    with target.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows([*k, n] for k, n in sorted(sums.items()))
if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("aggregate_zip", type=pathlib.Path)
    p.add_argument("--output", type=pathlib.Path, default=pathlib.Path("data/sample.csv"))
    args = p.parse_args()
    build(args.aggregate_zip, args.output)
