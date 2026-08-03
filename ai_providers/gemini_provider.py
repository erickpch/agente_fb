"""Adaptador para Google Gemini (Generative Language API)."""

import requests

from .base import AIProvider


class GeminiProvider(AIProvider):
    API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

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
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        if not resp.ok:
            try:
                detail = resp.json()["error"]["message"]
            except (ValueError, KeyError):
                detail = resp.text
            raise requests.HTTPError(f"{resp.status_code} de Gemini: {detail}", response=resp)
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
