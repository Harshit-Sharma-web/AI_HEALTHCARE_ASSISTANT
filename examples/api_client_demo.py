"""Minimal client for the Chatbot Assistant API using requests."""

import argparse
import json
import sys

import requests


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000/chat")
    parser.add_argument("--user-id", type=int, required=True)
    parser.add_argument(
        "--message",
        default="Fever, headache, sore throat, and body aches for two days.",
    )
    args = parser.parse_args()
    payload = {"user_id": args.user_id, "message": args.message, "session_id": "cli"}
    try:
        r = requests.post(args.url, json=payload, timeout=180)
    except requests.RequestException as exc:
        print(f"Request failed: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
    print(r.status_code)
    try:
        print(json.dumps(r.json(), indent=2))
    except Exception:  # noqa: BLE001
        print(r.text)


if __name__ == "__main__":
    main()
