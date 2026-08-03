"""Genera el calendario de publicacion: fecha/hora por item, cantidad variable
por dia (minimo 1), priorizando los mejores dias/horas segun el patron de
metricas. Se detiene al agotar los items o al llegar a max_days."""

import random
from datetime import datetime, timedelta


def _posts_for_day(pattern, weekday, rng):
    avg = pattern["avg_posts_per_day"]
    es_buen_dia = weekday in pattern["best_weekdays"]
    base = avg * 1.3 if es_buen_dia else avg * 0.8
    cantidad = round(base + rng.uniform(-0.4, 0.4))
    return max(1, cantidad)


def _pick_times(pattern, cantidad, rng):
    horas_base = pattern["best_hours"] or [12, 18, 20]
    horarios = []
    for _ in range(cantidad):
        hora = max(0, min(23, rng.choice(horas_base) + rng.choice([-1, 0, 0, 1])))
        minuto = rng.randint(0, 59)
        horarios.append((hora, minuto))
    return sorted(horarios)


def generate_schedule(items, start_date, pattern, max_days, seed=None):
    """items: lista de dicts (uno por imagen aceptada, con al menos 'copy' e
    'image_path'). Devuelve una nueva lista, en orden de publicacion, con
    'scheduled_at' (datetime) agregado a cada item."""
    rng = random.Random(seed)
    plan = []
    current_day = start_date
    idx = 0
    dias_usados = 0

    while idx < len(items) and dias_usados < max_days:
        weekday = current_day.weekday()
        cantidad = min(_posts_for_day(pattern, weekday, rng), len(items) - idx)

        for hora, minuto in _pick_times(pattern, cantidad, rng):
            item = dict(items[idx])
            item["scheduled_at"] = datetime.combine(current_day, datetime.min.time()).replace(
                hour=hora, minute=minuto
            )
            plan.append(item)
            idx += 1

        current_day += timedelta(days=1)
        dias_usados += 1

    return plan
