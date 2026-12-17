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
        self.assertGreaterEqual(len(m.get_json()["benchmarks"]), 3)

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

        real_res = self.client.post(
            "/predict",
            json={"text": "According to an official report published by university researchers, data confirmed the trend."},
        )
        self.assertEqual(real_res.status_code, 200)
        self.assertEqual(real_res.get_json()["prediction"], 1)


if __name__ == "__main__":
    unittest.main()
