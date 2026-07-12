#!/usr/bin/env python3
"""
Quick connectivity test for OpenAI-compatible chat APIs (e.g. Highland).

The Streamlit app picks the chat model in the sidebar — not from .env.
This script only needs a model id to form a valid API request; pass it
explicitly or set LLM_MODEL for one-off CLI tests.

Usage:
  python test_api.py --model <your-provider-model-id>
  python test_api.py   # uses LLM_MODEL from .env if set

Environment (from .env or the shell):
  LLM_API_KEY       — Bearer token (required)
  LLM_API_BASE_URL  — e.g. https://www.highland-api.top/v1 (no trailing slash)
  LLM_MODEL         — optional default when --model is omitted
  LLM_NO_PROXY      — set to 1 to bypass Windows/system proxy (e.g. dead Clash on 7897)

Fallback: OPENROUTER_API_KEY is used if LLM_API_KEY is unset (legacy).
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from dotenv import load_dotenv

load_dotenv()

DEFAULT_BASE = "https://www.highland-api.top/v1"


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke-test LLM chat completions HTTP API.")
    parser.add_argument(
        "--model",
        "-m",
        metavar="ID",
        help="Provider model id (same ids you list in the app sidebar). Overrides LLM_MODEL.",
    )
    parser.add_argument(
        "--no-proxy",
        action="store_true",
        help="Ignore system/Windows proxy (use when local proxy e.g. 127.0.0.1:7897 is down).",
    )
    args = parser.parse_args()

    api_key = os.getenv("LLM_API_KEY") or os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("Error: set LLM_API_KEY (or OPENROUTER_API_KEY) in .env or the environment.", file=sys.stderr)
        return 1

    base = (os.getenv("LLM_API_BASE_URL") or DEFAULT_BASE).rstrip("/")
    model = args.model or os.getenv("LLM_MODEL")
    if not model:
        print(
            "Error: pass --model <id> (or set LLM_MODEL for CLI tests only).\n"
            "Note: the Streamlit app uses the sidebar model — not LLM_MODEL.",
            file=sys.stderr,
        )
        return 1

    url = f"{base}/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": 'Reply with exactly this JSON: {"status": "ok"}'}
        ],
        "temperature": 0.0,
        "max_tokens": 80,
    }

    timeout = float(os.getenv("LLM_API_TIMEOUT", "30"))

    try:
        import requests
    except ImportError:
        print("Error: install requests: pip install requests", file=sys.stderr)
        return 1

    no_proxy = args.no_proxy or os.getenv("LLM_NO_PROXY", "").strip().lower() in ("1", "true", "yes")
    session = requests.Session()
    if no_proxy:
        session.trust_env = False

    print(f"POST {url}")
    print(f"model={model!r} timeout={timeout}s")
    if no_proxy:
        print("proxy=disabled (--no-proxy or LLM_NO_PROXY=1)")

    def _post(use_session: requests.Session) -> requests.Response:
        return use_session.post(url, headers=headers, json=payload, timeout=timeout)

    try:
        r = _post(session)
        r.raise_for_status()
    except requests.RequestException as e:
        err = str(e).lower()
        proxy_error = "proxy" in err or "ssleoferror" in err.replace(" ", "")
        if not no_proxy and proxy_error:
            print(
                "Proxy/SSL error via system proxy — retrying without proxy "
                "(start your local proxy or pass --no-proxy).",
                file=sys.stderr,
            )
            direct = requests.Session()
            direct.trust_env = False
            try:
                r = _post(direct)
                r.raise_for_status()
            except requests.RequestException as retry_e:
                print(f"Request failed: {retry_e}", file=sys.stderr)
                if getattr(retry_e, "response", None) is not None and retry_e.response is not None:
                    print(retry_e.response.text[:2000], file=sys.stderr)
                return 1
        else:
            print(f"Request failed: {e}", file=sys.stderr)
            if getattr(e, "response", None) is not None and e.response is not None:
                print(e.response.text[:2000], file=sys.stderr)
            return 1

    try:
        result = r.json()
    except json.JSONDecodeError:
        print("Error: response is not JSON:", file=sys.stderr)
        print(r.text[:2000], file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2, ensure_ascii=False)[:4000])
    if len(json.dumps(result)) > 4000:
        print("... (truncated)")

    choices = result.get("choices")
    if not choices:
        print("Error: no 'choices' in response.", file=sys.stderr)
        return 1

    msg = choices[0].get("message") or {}
    content = msg.get("content")
    print("\n--- Assistant content ---")
    print(content if content is not None else "(null)")

    usage = result.get("usage")
    if usage:
        print("\n--- usage ---")
        print(usage)

    print("\nOK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
