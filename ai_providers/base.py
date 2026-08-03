"""Interfaz comun que debe cumplir cualquier proveedor de IA.

Cada proveedor solo necesita implementar _call_model(image_path, prompt):
llamar a su API con la imagen + el prompt y devolver el texto crudo de la
respuesta. El armado del prompt y el parseo de la respuesta son comunes.
"""

import base64
import re
from abc import ABC, abstractmethod
from pathlib import Path

MIME_BY_EXT = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}


class AIProvider(ABC):
    def __init__(self, api_key, model):
        self.api_key = api_key
        self.model = model

    def analyze_image(self, image_path, lineamientos, metrics_summary):
        """Analiza la imagen y devuelve {"usable": bool, "copy": str, "reason": str}."""
        prompt = self._build_prompt(lineamientos, metrics_summary)
        raw = self._call_model(image_path, prompt)
        return self._parse_response(raw)

    @staticmethod
    def _build_prompt(lineamientos, metrics_summary):
        return (
            "Eres el redactor de contenido de una pagina de Facebook. Analiza "
            "la imagen adjunta y decide si es apta para publicarse ahora, "
            "tomando en cuenta los lineamientos de la pagina y el patron de "
            "metricas.\n\n"
            "=== LINEAMIENTOS DE LA PAGINA ===\n"
            f"{lineamientos}\n\n"
            "=== PATRON DE METRICAS RECIENTES ===\n"
            f"{metrics_summary}\n\n"
            "Responde EXACTAMENTE en este formato, sin texto adicional antes o despues:\n"
            "USABLE: SI o NO\n"
            "COPY: texto final del post en espanol, respetando tono y reglas de "
            "los lineamientos (vacio si USABLE es NO)\n"
            "RAZON: breve razon solo si USABLE es NO"
        )

    @staticmethod
    def _parse_response(raw_text):
        usable_match = re.search(r"USABLE:\s*(\w+)", raw_text, re.IGNORECASE)
        copy_match = re.search(r"COPY:[ \t]*(.*?)(?:\n\s*RAZON:|\Z)", raw_text, re.IGNORECASE | re.DOTALL)
        reason_match = re.search(r"RAZON:\s*(.*)", raw_text, re.IGNORECASE | re.DOTALL)

        usable = bool(usable_match) and usable_match.group(1).strip().upper().startswith("SI")
        copy_text = copy_match.group(1).strip() if copy_match else ""
        reason = reason_match.group(1).strip() if reason_match else ""
        return {"usable": usable, "copy": copy_text, "reason": reason}

    @staticmethod
    def encode_image(image_path):
        return base64.b64encode(Path(image_path).read_bytes()).decode("utf-8")

    @staticmethod
    def guess_mime(image_path):
        return MIME_BY_EXT.get(Path(image_path).suffix.lower(), "image/jpeg")

    @abstractmethod
    def _call_model(self, image_path, prompt):
        """Llama a la API del proveedor con la imagen y el prompt. Devuelve el texto crudo."""
        raise NotImplementedError
