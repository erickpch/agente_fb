"""Carga de configuracion: .env, paginas disponibles y credenciales por pagina."""

import os
import re
from pathlib import Path

from dotenv import load_dotenv, set_key

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
PAGINAS_DIR = BASE_DIR / "paginas"

AI_PROVIDERS = {
    "openai": {"key_var": "OPENAI_API_KEY", "model_var": "OPENAI_MODEL", "default_model": "gpt-4o"},
    "gemini": {"key_var": "GEMINI_API_KEY", "model_var": "GEMINI_MODEL", "default_model": "gemini-2.0-flash"},
    "anthropic": {"key_var": "ANTHROPIC_API_KEY", "model_var": "ANTHROPIC_MODEL", "default_model": "claude-sonnet-5"},
}

META_MAX_SCHEDULE_DAYS = 75
DEFAULT_MAX_SCHEDULE_DAYS = 30


def load_env():
    load_dotenv(ENV_PATH, override=True)


def _persist(key, value):
    """Guarda la variable en el proceso actual y en el archivo .env."""
    os.environ[key] = value
    if not ENV_PATH.exists():
        ENV_PATH.touch()
    set_key(str(ENV_PATH), key, value)


def sanitize_prefix(name):
    return re.sub(r"[^A-Za-z0-9]+", "_", name.strip()).strip("_").upper()


def list_pages():
    if not PAGINAS_DIR.exists():
        return []
    return sorted(p.name for p in PAGINAS_DIR.iterdir() if p.is_dir())


class PagePaths:
    def __init__(self, page_name):
        self.name = page_name
        self.root = PAGINAS_DIR / page_name
        self.imagenes = self.root / "imagenes"
        self.metricas = self.root / "metricas"
        self.basurero = self.root / "basurero"
        self.lineamientos = self.root / "lineamientos.md"

    def ensure(self):
        for d in (self.imagenes, self.metricas, self.basurero):
            d.mkdir(parents=True, exist_ok=True)


def get_page_credentials(page_name, interactive=True):
    """Devuelve (page_id, access_token) de la pagina. Si faltan y se permite
    interaccion, las pide por consola y las guarda en .env."""
    prefix = sanitize_prefix(page_name)
    id_var = f"{prefix}_FB_PAGE_ID"
    token_var = f"{prefix}_FB_ACCESS_TOKEN"

    page_id = os.getenv(id_var, "").strip()
    token = os.getenv(token_var, "").strip()

    if (not page_id or not token) and interactive:
        print(f"\nFaltan credenciales de Facebook para la pagina '{page_name}'.")
        print(f"Se guardaran en tu .env como {id_var} y {token_var}.\n")
        if not page_id:
            page_id = input(f"Pega el Page ID de '{page_name}': ").strip()
            _persist(id_var, page_id)
        if not token:
            token = input(f"Pega el Page Access Token de '{page_name}': ").strip()
            _persist(token_var, token)

    if not page_id or not token:
        raise RuntimeError(
            f"Faltan credenciales de Facebook para '{page_name}' ({id_var} / {token_var} en .env)."
        )
    return page_id, token


def get_ai_config(interactive=True):
    provider = os.getenv("AI_PROVIDER", "").strip().lower()
    if provider not in AI_PROVIDERS and interactive:
        options = "/".join(AI_PROVIDERS)
        provider = input(f"Elige proveedor de IA ({options}): ").strip().lower()
        _persist("AI_PROVIDER", provider)
    if provider not in AI_PROVIDERS:
        raise RuntimeError(f"AI_PROVIDER invalido: '{provider}'. Debe ser uno de: {', '.join(AI_PROVIDERS)}")

    spec = AI_PROVIDERS[provider]
    api_key = os.getenv(spec["key_var"], "").strip()
    if not api_key and interactive:
        api_key = input(f"Pega tu {spec['key_var']}: ").strip()
        _persist(spec["key_var"], api_key)
    if not api_key:
        raise RuntimeError(f"Falta {spec['key_var']} para el proveedor '{provider}'.")

    model = os.getenv(spec["model_var"], "").strip() or spec["default_model"]
    return {"provider": provider, "api_key": api_key, "model": model}


def get_max_schedule_days():
    raw = os.getenv("MAX_SCHEDULE_DAYS", "").strip()
    try:
        value = int(raw)
    except ValueError:
        value = DEFAULT_MAX_SCHEDULE_DAYS
    if value <= 0:
        value = DEFAULT_MAX_SCHEDULE_DAYS
    return min(value, META_MAX_SCHEDULE_DAYS)
