"""Adaptador para Google Gemini (Generative Language API)."""

import re
import time

import requests

from .base import AIProvider

# 503 = modelo saturado momentaneamente, 429 = cuota/RPM excedida: ambos son
# transitorios en el tier gratuito, asi que vale la pena reintentar con backoff
# antes de darle la imagen por perdida.
RETRYABLE_STATUS = {429, 503}
MAX_RETRIES = 4
BASE_DELAY_SECONDS = 5

# Espacio minimo entre llamadas a la API para no acercarse al limite de
# solicitudes por minuto del tier gratuito.
REQUEST_PACING_SECONDS = 10

# Cuando Gemini indica cuanto esperar ("Please retry in 28.28s"), se respeta
# ese tiempo (mas un colchon) en vez del backoff fijo, que puede quedarse corto.
RETRY_AFTER_RE = re.compile(r"retry in (\d+(?:\.\d+)?)\s*s", re.IGNORECASE)
RETRY_AFTER_EXTRA_SECONDS = 5


class GeminiProvider(AIProvider):
    API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._last_request_at = None

    def _respect_pacing(self):
        if self._last_request_at is not None:
            faltante = REQUEST_PACING_SECONDS - (time.monotonic() - self._last_request_at)
            if faltante > 0:
                time.sleep(faltante)

    def _call_model(self, image_path, prompt):
        b64 = self.encode_image(image_path)
        mime = self.guess_mime(image_path)

        url = self.API_URL.format(model=self.model)
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {"inline_data": {"mime_type": mime, "data": b64}},
                    ]
                }
            ]
        }
        headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}

        for attempt in range(MAX_RETRIES + 1):
            self._respect_pacing()
            resp = requests.post(url, headers=headers, json=payload, timeout=60)
            self._last_request_at = time.monotonic()
            if resp.ok:
                data = resp.json()
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()

            try:
                detail = resp.json()["error"]["message"]
            except (ValueError, KeyError):
                detail = resp.text

            if resp.status_code in RETRYABLE_STATUS and attempt < MAX_RETRIES:
                match = RETRY_AFTER_RE.search(detail)
                if match:
                    time.sleep(float(match.group(1)) + RETRY_AFTER_EXTRA_SECONDS)
                else:
                    time.sleep(BASE_DELAY_SECONDS * (2 ** attempt))
                continue

            raise requests.HTTPError(f"{resp.status_code} de Gemini: {detail}", response=resp)
