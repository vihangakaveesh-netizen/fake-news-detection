import sys
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def test_home_serves_html(self) -> None:
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("text/html", res.headers["Content-Type"])
        res.close()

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

    def test_predict_url_rejects_unsafe_urls(self) -> None:
        for bad in (
            "http://127.0.0.1/",
            "http://localhost:7860/health",
            "http://169.254.169.254/latest/meta-data/",
            "http://10.0.0.5/",
            "http://[::1]/",
            "file:///etc/passwd",
            "ftp://example.com/a",
            "http://user:pw@example.com/",
        ):
            res = self.client.post("/predict/url", json={"url": bad})
            self.assertEqual(res.status_code, 400, bad)

    def test_predict_url_missing_url(self) -> None:
        self.assertEqual(self.client.post("/predict/url", json={}).status_code, 400)

    def test_predict_url_extracts_paragraphs_from_mock_html(self) -> None:
        html = (
            "<html><head><style>p{color:red}</style></head><body>"
            "<script>var p='<p>ignored</p>';</script><nav>menu text</nav>"
            "<p>According to an official report published by university researchers,</p>"
            "<p>data confirmed the <b>trend</b>.</p></body></html>"
        )
        with patch("app._fetch_html", return_value=html):
            res = self.client.post("/predict/url", json={"url": "https://example.com/story"})
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["prediction"], 1)
        self.assertIn("top_tokens", body)
        self.assertNotIn("menu text", body["excerpt"])
        self.assertNotIn("ignored", body["excerpt"])
        self.assertIn("data confirmed the trend.", body["excerpt"])

    def test_predict_url_no_paragraphs_returns_422(self) -> None:
        with patch("app._fetch_html", return_value="<html><body><div>x</div></body></html>"):
            res = self.client.post("/predict/url", json={"url": "https://example.com/"})
        self.assertEqual(res.status_code, 422)

    def test_resolver_blocks_private_dns_results(self) -> None:
        fake = [(2, 1, 6, "", ("192.168.1.10", 80))]
        with patch("app.socket.getaddrinfo", return_value=fake):
            res = self.client.post("/predict/url", json={"url": "http://internal.example.com/"})
        self.assertEqual(res.status_code, 400)


if __name__ == "__main__":
    unittest.main()
