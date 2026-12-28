"""Chamada à API do Gemini. A chave vem do .env, nunca do código."""
import json
import os
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = "https://generativelanguage.googleapis.com/v1beta/models/"


def load_env(path: str = ".env") -> None:
    if Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.startswith("#"):
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())


FALLBACKS = ["gemini-flash-lite-latest", "gemini-3.5-flash-lite"]


class Ocupado(OSError):
    """Erro passageiro ou modelo indisponível: vale tentar outro."""


def ask(prompt: str, video_url: str | None = None, as_json: bool = False) -> str:
    """Tenta o modelo do .env e, se estiver ocupado, os reservas."""
    first = os.environ.get("GEMINI_MODEL") or "gemini-flash-lite-latest"
    models = list(dict.fromkeys([first] + FALLBACKS))
    for i, model in enumerate(models):
        try:
            return _call(model, prompt, video_url, as_json)
        except (Ocupado, TimeoutError) as error:
            if i == len(models) - 1:
                raise
            print(f"{model} falhou ({str(error)[:60]}). Tentando {models[i + 1]}...")
            time.sleep(10)


def _call(model: str, prompt: str, video_url: str | None = None, as_json: bool = False) -> str:
    parts = [{"file_data": {"file_uri": video_url}}] if video_url else []
    body = {"contents": [{"parts": parts + [{"text": prompt}]}]}
    if as_json:
        body["generationConfig"] = {"responseMimeType": "application/json"}
    request = Request(
        f"{BASE}{model}:generateContent",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "x-goog-api-key": os.environ["GEMINI_API_KEY"]},
    )
    try:
        with urlopen(request, timeout=300 if video_url else 120) as response:
            data = json.load(response)
    except HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:300]
        kind = Ocupado if error.code in (404, 429, 500, 503) else OSError
        raise kind(f"Gemini {error.code} (modelo {model}): {detail}") from error
    candidates = data.get("candidates") or [{}]
    text = "".join(p.get("text", "") for p in candidates[0].get("content", {}).get("parts", []))
    if not text:
        raise ValueError("Gemini não devolveu texto")
    return text
