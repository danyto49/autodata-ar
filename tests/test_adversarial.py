import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from autodata.main import app, load_sample
class Adversarial(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)
        self.valid={"marca":"VOLKSWAGEN","modelo":"GOL TREND 1.6 MSI","anio":2017}
    def test_injection(self):
        self.assertEqual(self.client.get("/v1/vehiculos",params={"marca":"' OR 1=1 --"}).json()["total"],0)
        self.assertEqual(self.client.get("/v1/transferencias",params={**self.valid,"modelo":"' OR 1=1 --"}).status_code,404)
    def test_invalid_limits(self):
        for p in [{"limit":0},{"limit":101},{"offset":-1},{"offset":10001}]:
            self.assertEqual(self.client.get("/v1/vehiculos",params=p).status_code,422)
    def test_date_errors(self):
        for p in [{"desde":"2026-12"},{"desde":"2026-00"},{"desde":"2025-01"},{"desde":"2026-11","hasta":"2026-01"}]:
            self.assertEqual(self.client.get("/v1/transferencias",params={**self.valid,**p}).status_code,422)
    def test_wrong_exact_model(self):
        self.assertEqual(self.client.get("/v1/transferencias",params={**self.valid,"modelo":"GOL TREND"}).status_code,404)
    def test_wrong_year(self):
        for p in [{"anio":1800},{"anio":2027},{"anio":"foo"}]:
            self.assertEqual(self.client.get("/v1/transferencias",params={**self.valid,**p}).status_code,422)
    def test_wrong_province(self):
        self.assertEqual(self.client.get("/v1/transferencias",params={**self.valid,"provincia":"Mendoza"}).status_code,422)
    def test_read_only(self):
        self.assertEqual(self.client.post("/v1/vehiculos",json={}).status_code,405)
    def test_region_without_observations(self):
        obj=self.client.get("/v1/transferencias",params={"marca":"ALFA ROMEO","modelo":"145 TS GT 1.8 16V","anio":1998,"provincia":"Ciudad Autónoma de Buenos Aires","desde":"2026-07","hasta":"2026-07"}).json()
        self.assertIsNone(obj["suma_observada"])
        self.assertEqual(obj["serie"][0]["estado"],"sin_observacion")
    def test_invalid_csv(self):
        header="mes,marca,modelo,anio,provincia,tramites\n"
        line="2026-01,A,B,2000,,1\n"
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"invalid.csv"
            for contents in ["wrong\n",header,header+line+line,header+"2026-01,A,B,2000,Córdoba,2\n"]:
                path.write_text(contents,encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_sample(path)
