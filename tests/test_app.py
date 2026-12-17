import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import app


class FakeNewsAppTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def test_health_and_metrics(self) -> None:
        h = self.client.get("/health")
        self.assertEqual(h.status_code, 200)
        self.assertEqual(h.get_json()["status"], "ok")

        m = self.client.get("/metrics")
        self.assertEqual(m.status_code, 200)
        body = m.get_json()
        self.assertGreaterEqual(len(body["benchmarks"]), 3)
        self.assertIn("telemetry", body)

    def test_predict_empty_returns_400(self) -> None:
        res = self.client.post("/predict", json={"text": ""})
        self.assertEqual(res.status_code, 400)

    def test_predict_real_and_fake_samples(self) -> None:
        fake_res = self.client.post(
            "/predict",
            json={"text": "SHOCKING HOAX EXPOSED!! Secret miracle cure banned by officials!!"},
        )
        self.assertEqual(fake_res.status_code, 200)
        self.assertEqual(fake_res.get_json()["prediction"], 0)
        self.assertIn("inference_ms", fake_res.get_json())

        real_res = self.client.post(
            "/predict",
            json={"text": "According to an official report published by university researchers, data confirmed the trend."},
        )
        self.assertEqual(real_res.status_code, 200)
        self.assertEqual(real_res.get_json()["prediction"], 1)

    def test_batch_predict_and_validation(self) -> None:
        empty_res = self.client.post("/predict/batch", json={"texts": []})
        self.assertEqual(empty_res.status_code, 400)

        too_many = self.client.post("/predict/batch", json={"texts": ["hello"] * 51})
        self.assertEqual(too_many.status_code, 400)

        ok_res = self.client.post(
            "/predict/batch",
            json={
                "texts": [
                    "According to an official report published by researchers, growth reached 3 percent.",
                    "SHOCKING HOAX!! Unbelievable secret conspiracy!!",
                ]
            },
        )
        self.assertEqual(ok_res.status_code, 200)
        body = ok_res.get_json()
        self.assertEqual(body["summary"]["total"], 2)


if __name__ == "__main__":
    unittest.main()
