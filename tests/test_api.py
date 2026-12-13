import base64
import unittest

from fastapi.testclient import TestClient

from api import app


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_reject_invalid_request(self):
        for body in ({"turns": ["x"] * 13}, {"mode": "oops"}, {"photo": "abcd"},
                     {"photo": "?"}, {"turns": ["only black"]}):
            self.assertEqual(self.client.post("/api/search", json=body).status_code, 422)
        self.assertEqual(self.client.get("/frames/invalid.png").status_code, 404)

    def test_local_image_and_constraints(self):
        image = self.client.get("/frames/FS001.png")
        self.assertEqual(image.status_code, 200)
        request = {"photo": base64.b64encode(image.content).decode(), "turns": ["under 1500"]}
        response = self.client.post("/api/search", json=request)
        self.assertEqual(response.status_code, 200)
        products = response.json()["items"]
        self.assertEqual(products[0]["id"], "FS001")
        self.assertTrue(all(p["available"] and p["price_inr"] < 1500 for p in products))

    def test_multimodal(self):
        response = self.client.post("/api/search", json={"mode":"multi","turns":["vintage titanium under 1500"]})
        self.assertEqual(response.status_code, 200)
        products = response.json()["items"]
        self.assertTrue(products)
        self.assertTrue(all(p["material"] == "titanium" and p["price_inr"] < 1500 for p in products))

    def test_studio_page_and_download(self):
        from catalogue import CSV
        self.assertEqual(self.client.get("/studio.csv").content, CSV.read_bytes())
        first = self.client.post("/api/search", json={"studio": True, "limit": 18}).json()
        second = self.client.post("/api/search", json={"studio": True, "limit": 18, "offset": 18}).json()
        self.assertEqual(first["total"], 9104)
        self.assertEqual(len({p["id"] for p in first["items"] + second["items"]}), 36)
        self.assertTrue(all(p["source"] == "synthetic" for p in first["items"]))

    def test_studio_vectors(self):
        import numpy as np
        from studio_vectors import vectors
        from engine import STUDIO, retrieve
        from illustrations import illustration
        lookup, vision, text = vectors()
        self.assertEqual(set(lookup), {p["design_id"] for p in STUDIO})
        for array, width in ((vision, 512), (text, 384)):
            self.assertEqual(array.shape, (5000, width))
            np.testing.assert_allclose(np.linalg.norm(array, axis=1), 1, atol=1e-5)
        example = next(p for p in STUDIO if p["available"])
        results = retrieve([], "visual", illustration(example), studio=True)["items"]
        self.assertEqual(results[0]["design_id"], example["design_id"])
        for mode in ("hybrid", "multi", "auto"):
            items = retrieve(["vintage teal under 2000"], mode, studio=True)["items"]
            self.assertTrue(items)
            for item in items:
                self.assertTrue(item["available"])
                self.assertLess(item["price_inr"], 2000)
                self.assertIn("teal", (item["primary_color"], item["secondary_color"]))

    def test_live_server_and_filters(self):
        url = "/api/search"
        origin = "http://127.0.0.1:5500"
        response = self.client.post(url, headers={"Origin": origin}, json={
            "studio": True, "shape": "round", "material": "metal", "max_price": 2000,
            "order": "low", "limit": 5})
        self.assertEqual(response.headers["access-control-allow-origin"], origin)
        data = response.json()
        self.assertGreater(data["total"], 5)
        items = data["items"]
        prices = [item["price_inr"] for item in items]
        self.assertEqual(prices, sorted(prices))
        self.assertTrue(all(p["shape"] == "round" and p["material"] == "metal"
                            and p["price_inr"] <= 2000 for p in items))
        result = self.client.post(url, headers={"Origin": "https://example.com"},
                                  json={"studio": True, "saved": [items[-1]["id"]]})
        self.assertNotIn("access-control-allow-origin", result.headers)
        self.assertEqual(result.json()["items"], [items[-1]])
