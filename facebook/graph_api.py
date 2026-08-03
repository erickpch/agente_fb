"""Cliente minimo para la Graph API de Meta: valida el token y crea
publicaciones de foto programadas (no publicadas) en una pagina."""

import json
from datetime import datetime, timedelta

import requests

GRAPH_API_VERSION = "v19.0"
GRAPH_API_BASE = f"https://graph.facebook.com/{GRAPH_API_VERSION}"

MIN_MINUTES_AHEAD = 10
MAX_DAYS_AHEAD = 75


class ScheduleTimeError(ValueError):
    pass


def _raise_detailed(resp, contexto):
    if resp.ok:
        return
    try:
        detail = resp.json()["error"]["message"]
    except (ValueError, KeyError):
        detail = resp.text
    raise requests.HTTPError(f"{resp.status_code} {contexto}: {detail}", response=resp)


def validate_token(page_id, access_token):
    """Verifica que el token de acceso tenga permisos sobre la pagina."""
    url = f"{GRAPH_API_BASE}/{page_id}"
    resp = requests.get(url, params={"fields": "id,name", "access_token": access_token}, timeout=30)
    _raise_detailed(resp, f"al validar token para la pagina {page_id}")
    return resp.json()


def _validate_schedule_time(scheduled_datetime):
    now = datetime.now()
    if scheduled_datetime < now + timedelta(minutes=MIN_MINUTES_AHEAD):
        raise ScheduleTimeError(
            f"La hora programada ({scheduled_datetime}) debe ser al menos "
            f"{MIN_MINUTES_AHEAD} minutos en el futuro."
        )
    if scheduled_datetime > now + timedelta(days=MAX_DAYS_AHEAD):
        raise ScheduleTimeError(
            f"La hora programada ({scheduled_datetime}) supera el maximo de "
            f"{MAX_DAYS_AHEAD} dias que permite la API de Meta."
        )


def schedule_photo_post(page_id, access_token, image_path, message, scheduled_datetime):
    """Crea una publicacion programada (no publicada) con una foto adjunta.

    Facebook no programa posts reales contra /photos directamente: eso solo
    deja la foto subida y sin publicar, sin ningun post que la referencie
    (no aparece en Business Suite ni en ningun lado). El flujo correcto es
    subir la foto sin publicar para obtener su id, y despues crear el post
    en /feed adjuntandola via attached_media. Lanza ScheduleTimeError si la
    fecha no es valida para la API, o requests.HTTPError si Facebook
    rechaza alguna de las dos peticiones."""
    _validate_schedule_time(scheduled_datetime)

    photos_url = f"{GRAPH_API_BASE}/{page_id}/photos"
    with open(image_path, "rb") as f:
        files = {"source": f}
        data = {"published": "false", "access_token": access_token}
        resp = requests.post(photos_url, data=data, files=files, timeout=60)
    _raise_detailed(resp, f"al subir la foto {image_path}")
    photo_id = resp.json()["id"]

    feed_url = f"{GRAPH_API_BASE}/{page_id}/feed"
    data = {
        "message": message,
        "published": "false",
        "scheduled_publish_time": int(scheduled_datetime.timestamp()),
        "attached_media[0]": json.dumps({"media_fbid": photo_id}),
        "access_token": access_token,
    }
    resp = requests.post(feed_url, data=data, timeout=60)
    _raise_detailed(resp, f"al crear el post programado para la foto {photo_id}")
    return resp.json()
