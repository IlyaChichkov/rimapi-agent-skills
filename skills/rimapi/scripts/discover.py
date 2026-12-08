#!/usr/bin/env python3
"""Collect RIMAPI discovery artifacts using four GET requests and no retries."""

import argparse
from datetime import datetime, timezone
from http.client import HTTPException
import json
import math
from pathlib import Path
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


MAX_RESPONSE_BYTES = 16 * 1024 * 1024
ROUTES = (
    ("version", "/api/v1/version"),
    ("state", "/api/v1/game/state"),
    ("endpoints", "/api/v1/dev/endpoints"),
    ("docs", "/api/v1/docs?format=json"),
)


def origin(value):
    try:
        parts = urlsplit(value)
        valid = (
            parts.scheme in ("http", "https")
            and bool(parts.hostname)
            and parts.username is None
            and parts.password is None
            and parts.path in ("", "/")
            and not parts.query
            and not parts.fragment
        )
        parts.port  # Validate the port before making requests.
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc
    if not valid:
        raise argparse.ArgumentTypeError(
            "use an HTTP(S) server origin, e.g. http://localhost:8765, without /api/v1"
        )
    return value.rstrip("/")


def positive_timeout(value):
    timeout = float(value)
    if not math.isfinite(timeout) or timeout <= 0:
        raise argparse.ArgumentTypeError("timeout must be a positive finite number")
    return timeout


def fetch_json(url, timeout):
    record = {"url": url, "http_status": None, "ok": False}
    payload = None
    started = time.monotonic()
    try:
        request = Request(url, headers={"Accept": "application/json"}, method="GET")
        try:
            response = urlopen(request, timeout=timeout)
        except HTTPError as exc:
            response = exc  # Preserve API error bodies as evidence.
        with response:
            record["http_status"] = response.code
            body = response.read(MAX_RESPONSE_BYTES + 1)
        record["bytes"] = len(body)
        if len(body) > MAX_RESPONSE_BYTES:
            record["problem"] = "Response exceeds the 16 MiB discovery limit"
        else:
            try:
                payload = json.loads(body.decode("utf-8-sig"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                record["problem"] = "Response is not valid UTF-8 JSON"
            else:
                if not isinstance(payload, dict) or type(payload.get("success")) is not bool:
                    record["problem"] = "Response has no boolean success envelope"
                else:
                    record["api_success"] = payload["success"]
                    record["error_code"] = payload.get("error_code")
                    record["errors"] = payload.get("errors", [])
                    record["warnings"] = payload.get("warnings", [])
                    record["ok"] = 200 <= response.code < 300 and payload["success"]
    except (URLError, OSError, HTTPException, ValueError) as exc:
        record["problem"] = f"{type(exc).__name__}: {exc}"
    record["elapsed_seconds"] = round(time.monotonic() - started, 3)
    return record, payload


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def collect(base_url, output, timeout, match):
    # Refuse reuse so a failed run cannot leave apparently current older artifacts.
    output.mkdir(parents=True, exist_ok=False)
    records = []
    payloads = {}
    for name, route in ROUTES:
        record, payload = fetch_json(base_url + route, timeout)
        record["name"] = name
        if payload is not None:
            record["file"] = f"{name}.json"
            write_json(output / record["file"], payload)
        payloads[name] = payload if isinstance(payload, dict) else {}
        records.append(record)

    data = payloads["endpoints"].get("data")
    endpoints = data.get("endpoints") if isinstance(data, dict) else None
    if not isinstance(endpoints, list) or not all(isinstance(item, dict) for item in endpoints):
        endpoints = []
        records[2]["ok"] = False
        records[2]["problem"] = "Endpoint discovery did not return a data.endpoints array of objects"
    matches = [
        item for item in endpoints
        if match and match.casefold() in json.dumps(item, ensure_ascii=False).casefold()
    ]
    manifest = {
        "schema_version": 1,
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "base_url": base_url,
        "ok": all(record["ok"] for record in records),
        "requests": records,
    }
    write_json(output / "manifest.json", manifest)
    return {
        "ok": manifest["ok"],
        "output": str(output.resolve()),
        "version": payloads["version"].get("data"),
        "state": payloads["state"].get("data"),
        "endpoint_count": len(endpoints),
        "matches": matches[:40],
        "matches_truncated": len(matches) > 40,
        "failures": [record for record in records if not record["ok"]],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True, type=origin, help="confirmed server origin")
    parser.add_argument("--output", required=True, type=Path, help="new directory for discovery artifacts")
    parser.add_argument("--timeout", type=positive_timeout, default=20, help="socket timeout in seconds (default: 20)")
    parser.add_argument("--match", default="", help="case-insensitive substring for route summaries (up to 40)")
    args = parser.parse_args(argv)
    try:
        summary = collect(args.base_url, args.output, args.timeout, args.match)
    except OSError as exc:
        print(f"Cannot write discovery artifacts: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
