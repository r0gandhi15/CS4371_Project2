import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests

CACHE_DIR = Path("cache/llm")
MIN_CALL_INTERVAL_SEC = 1.0

PROVIDERS = {
    "groq": {
        "url": "https://api.groq.com/openai/v1/chat/completions",
        "model": "openai/gpt-oss-120b",
        "env_key": "GROQ_API_KEY",
    },
    "openrouter": {
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "model": "openai/gpt-oss-120b:free",  # update if another :free backup is preferred
        "env_key": "OPENROUTER_API_KEY",
    },
    "ollama": {
        "url": "http://localhost:11434/v1/chat/completions",
        "model": "llama3.2",
        "env_key": "LLAMA_API_KEY",
    },
}

_last_call_times: dict[str, float] = {}


def _cache_path(provider: str, model: str, system_prompt: str, user_prompt: str) -> Path:
    payload = json.dumps(
        {"provider": provider, "model": model, "system": system_prompt, "user": user_prompt},
        sort_keys=True,
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{provider}_{digest}.json"


def _throttle(provider: str) -> None:
    now = time.monotonic()
    elapsed = now - _last_call_times.get(provider, 0.0)
    if elapsed < MIN_CALL_INTERVAL_SEC:
        time.sleep(MIN_CALL_INTERVAL_SEC - elapsed)
    _last_call_times[provider] = time.monotonic()


def call_llm(
    system_prompt: str,
    user_prompt: str,
    provider: str = "groq",
    model: Optional[str] = None,
    use_cache: bool = True,
    timeout: int = 60,
) -> dict:
    """
    Send a temperature=0 chat completion request with disk caching and throttling.
    Returns: {"content": str, "cached": bool, "retrieved_at": str, "provider": str, "model": str}
    """
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown provider '{provider}'. Choose from {list(PROVIDERS)}.")

    cfg = PROVIDERS[provider]
    model_name = model or cfg["model"]
    cache_file = _cache_path(provider, model_name, system_prompt, user_prompt)

    if use_cache and cache_file.exists():
        saved = json.loads(cache_file.read_text(encoding="utf-8"))
        return {
            "content": saved["content"],
            "cached": True,
            "retrieved_at": saved["retrieved_at"],
            "provider": provider,
            "model": model_name,
        }

    headers = {"Content-Type": "application/json"}
    if cfg["env_key"]:
        api_key = os.getenv(cfg["env_key"])
        if not api_key:
            raise EnvironmentError(f"Missing required environment variable: {cfg['env_key']}")
        headers["Authorization"] = f"Bearer {api_key}"

    body = {
        "model": model_name,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    _throttle(provider)
    resp = requests.post(cfg["url"], headers=headers, json=body, timeout=timeout)
    resp.raise_for_status()
    data = resp.json()

    content = data["choices"][0]["message"]["content"]
    retrieved_at = datetime.now(timezone.utc).isoformat()

    cache_payload = {
        "retrieved_at": retrieved_at,
        "provider": provider,
        "model": model_name,
        "content": content,
        "raw_response": data,
    }
    cache_file.write_text(json.dumps(cache_payload, indent=2), encoding="utf-8")

    return {
        "content": content,
        "cached": False,
        "retrieved_at": retrieved_at,
        "provider": provider,
        "model": model_name,
    }