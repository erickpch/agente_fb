"""Adaptador para OpenAI (Chat Completions con vision)."""

import requests

from .base import AIProvider


class OpenAIProvider(AIProvider):
    API_URL = "https://api.openai.com/v1/chat/completions"

    def _call_model(self, image_path, prompt):
        b64 = self.encode_image(image_path)
        mime = self.guess_mime(image_path)

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                    ],
                }
            ],
            "max_tokens": 400,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        resp = requests.post(self.API_URL, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()
