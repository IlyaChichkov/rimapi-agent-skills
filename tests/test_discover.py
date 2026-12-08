"""Exercise discovery over real local HTTP without a running game."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/rimapi/scripts/discover.py"
SPEC = importlib.util.spec_from_file_location("rimapi_discover", SCRIPT)
DISCOVER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DISCOVER)


def envelope(data):
    return {"success": True, "data": data, "errors": [], "warnings": []}


@contextmanager
def server(overrides=None):
    endpoints = [
        {"method": "GET", "path": "/api/v1/dev/debug-actions", "description": "Тесты"},
        {"method": "POST", "path": "/api/v1/dev/debug-actions/run"},
        {"method": "GET", "path": "/api/v1/maps"},
    ]
    responses = {
        "/api/v1/version": (200, envelope({"mod_version": "2.0.0-preview", "api_version": "v1"})),
        "/api/v1/game/state": (200, envelope({"program_state": "NotInitialized", "game_tick": 0})),
        "/api/v1/dev/endpoints": (200, envelope({"endpoints": endpoints})),
        "/api/v1/docs?format=json": (200, envelope({"sections": [{"name": "Тесты"}]})),
    }
    responses.update(overrides or {})
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append((self.command, self.path))
            status, payload = responses.get(self.path, (404, {"success": False}))
            body = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_port}", requests
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2)


class DiscoveryTests(unittest.TestCase):
    def run_cli(self, base_url, output, *extra):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--base-url", base_url, "--output", str(output), *extra],
            text=True, capture_output=True, timeout=10,
        )

    def test_discovers_with_only_four_gets_and_preserves_artifacts(self):
        with tempfile.TemporaryDirectory() as temp, server() as (base_url, requests):
            output = Path(temp) / "run"
            result = self.run_cli(base_url + "/", output, "--match", "DEBUG-ACTIONS")
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            summary = json.loads(result.stdout)
            self.assertTrue(summary["ok"])
            self.assertEqual(summary["endpoint_count"], 3)
            self.assertEqual(len(summary["matches"]), 2)
            self.assertEqual(summary["state"]["program_state"], "NotInitialized")
            self.assertEqual(requests, [("GET", route) for _, route in DISCOVER.ROUTES])
            docs = json.loads((output / "docs.json").read_text())
            self.assertEqual(docs["data"]["sections"][0]["name"], "Тесты")
            manifest = json.loads((output / "manifest.json").read_text())
            self.assertTrue(manifest["ok"])
            self.assertTrue(all(record["http_status"] == 200 for record in manifest["requests"]))

    def test_http_failure_preserves_custom_error_and_continues_without_retry(self):
        failure = {"success": False, "error_code": "mod_specific_error", "errors": ["unavailable"]}
        with tempfile.TemporaryDirectory() as temp, server({"/api/v1/game/state": (500, failure)}) as (base_url, requests):
            output = Path(temp) / "run"
            result = self.run_cli(base_url, output)
            self.assertEqual(result.returncode, 1, result.stderr)
            summary = json.loads(result.stdout)
            self.assertEqual(summary["failures"][0]["http_status"], 500)
            self.assertEqual(summary["failures"][0]["error_code"], "mod_specific_error")
            self.assertEqual(json.loads((output / "state.json").read_text()), failure)
            self.assertEqual(len(requests), 4)
            self.assertTrue((output / "docs.json").exists())

    def test_http_success_with_api_failure_is_not_reported_as_success(self):
        failure = {"success": False, "errors": ["not ready"], "warnings": ["partial"]}
        with tempfile.TemporaryDirectory() as temp, server({"/api/v1/game/state": (200, failure)}) as (base_url, _):
            result = self.run_cli(base_url, Path(temp) / "run")
            self.assertEqual(result.returncode, 1)
            failed = json.loads(result.stdout)["failures"][0]
            self.assertFalse(failed["api_success"])
            self.assertEqual(failed["warnings"], ["partial"])

    def test_invalid_json_and_wrong_envelope_are_failures(self):
        for body in (b"<html>not RIMAPI</html>", {"status": "healthy"}):
            with self.subTest(body=body), tempfile.TemporaryDirectory() as temp, server({"/api/v1/docs?format=json": (200, body)}) as (base_url, requests):
                result = self.run_cli(base_url, Path(temp) / "run")
                self.assertEqual(result.returncode, 1)
                self.assertIn("problem", json.loads(result.stdout)["failures"][0])
                self.assertEqual(len(requests), 4)

    def test_missing_endpoint_array_is_not_a_complete_discovery(self):
        with tempfile.TemporaryDirectory() as temp, server({"/api/v1/dev/endpoints": (200, envelope({}))}) as (base_url, _):
            result = self.run_cli(base_url, Path(temp) / "run")
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["failures"][0]["name"], "endpoints")

    def test_existing_output_is_preserved_and_no_requests_are_sent(self):
        with tempfile.TemporaryDirectory() as temp, server() as (base_url, requests):
            output = Path(temp)
            existing = output / "state.json"
            existing.write_text("previous evidence")
            result = self.run_cli(base_url, output)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(existing.read_text(), "previous evidence")
            self.assertEqual(requests, [])

    def test_base_url_with_api_path_or_credentials_is_rejected(self):
        for url in ("http://localhost:8765/api/v1", "http://user:password@localhost:8765", "file:///tmp/server"):
            with self.subTest(url=url), tempfile.TemporaryDirectory() as temp:
                result = self.run_cli(url, Path(temp) / "run")
                self.assertEqual(result.returncode, 2)
                self.assertFalse((Path(temp) / "run").exists())

    def test_oversized_response_is_not_parsed(self):
        with server() as (base_url, requests), patch.object(DISCOVER, "MAX_RESPONSE_BYTES", 8):
            record, payload = DISCOVER.fetch_json(base_url + "/api/v1/version", 1)
            self.assertFalse(record["ok"])
            self.assertIsNone(payload)
            self.assertIn("limit", record["problem"])
            self.assertEqual(len(requests), 1)


if __name__ == "__main__":
    unittest.main()
