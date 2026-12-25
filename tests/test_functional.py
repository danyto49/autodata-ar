import unittest
from fastapi.testclient import TestClient
from autodata.main import app

class Functional(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)
    def test_docs(self):
        self.assertEqual(self.client.get("/docs").status_code,200)
        self.assertIn("/v1/transferencias",self.client.get("/openapi.json").json()["paths"])
    def test_catalog(self):
        self.assertEqual(self.client.get("/v1/vehiculos").json()["total"],3)
    def test_catalog_filter(self):
        self.assertEqual(self.client.get("/v1/vehiculos",params={"marca":"volkswagen"}).json()["total"],1)
    def test_pagination(self):
        first=self.client.get("/v1/vehiculos",params={"limit":1}).json()
        second=self.client.get("/v1/vehiculos",params={"limit":1,"offset":1}).json()
        self.assertEqual(first["total"],second["total"])
        self.assertNotEqual(first["resultados"],second["resultados"])
    def test_national(self):
        obj=self.client.get("/v1/transferencias",params={"marca":"volkswagen","modelo":"GOL TREND 1.6 MSI","anio":2017}).json()
        self.assertEqual(obj["suma_observada"],4067)
        self.assertEqual(len(obj["serie"]),11)
        self.assertTrue(obj["total_exacto"])
    def test_regional(self):
        obj=self.client.get("/v1/transferencias",params={"marca":"CHEVROLET","modelo":"PRISMA JOY 4P 1.4 N LS MT","anio":2017,"provincia":"Ciudad Autónoma de Buenos Aires"}).json()
        self.assertEqual(obj["suma_observada"],50)
        self.assertFalse(obj["total_exacto"])
        self.assertEqual(sum(m["tramites"] is None for m in obj["serie"]),2)
    def test_missing_national(self):
        obj=self.client.get("/v1/transferencias",params={"marca":"ALFA ROMEO","modelo":"145 TS GT 1.8 16V","anio":1998}).json()
        self.assertEqual(obj["suma_observada"],32)
        self.assertIsNone(obj["serie"][6]["tramites"])
        self.assertFalse(obj["total_exacto"])
    def test_date_range(self):
        obj=self.client.get("/v1/transferencias",params={"marca":"VOLKSWAGEN","modelo":"GOL TREND 1.6 MSI","anio":2017,"desde":"2026-01","hasta":"2026-01"}).json()
        self.assertEqual(obj["suma_observada"],391)
        self.assertEqual(len(obj["serie"]),1)
    def test_attribution(self):
        self.assertEqual(self.client.get("/v1/fuente").json()["licencia"],"CC BY 4.0")
