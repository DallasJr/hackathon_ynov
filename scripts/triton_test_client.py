#!/usr/bin/env python3
"""Minimal HTTP client to test Triton phi35_financial inference."""

import json
import sys

try:
    import requests
except ImportError:
    print("Install: pip install requests")
    sys.exit(1)

TRITON_URL = "http://localhost:8000"
MODEL = "phi35_financial"
PROMPT = "Explain diversification in one sentence."


def main():
    health = requests.get(f"{TRITON_URL}/v2/health/ready", timeout=5)
    print(f"Health: {health.status_code} {health.text}")

    payload = {
        "inputs": [
            {
                "name": "text_input",
                "shape": [1, 1],
                "datatype": "BYTES",
                "data": [PROMPT],
            }
        ],
        "outputs": [{"name": "text_output"}],
    }
    resp = requests.post(
        f"{TRITON_URL}/v2/models/{MODEL}/infer",
        json=payload,
        timeout=120,
    )
    resp.raise_for_status()
    data = resp.json()
    outputs = data.get("outputs", [])
    if outputs:
        text = outputs[0].get("data", [""])[0]
        print(f"\nPrompt: {PROMPT}\nResponse: {text}")
    else:
        print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
