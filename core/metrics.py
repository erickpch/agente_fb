"""Lectura y analisis de metricas exportadas de Facebook (Meta Business Suite)."""

import re
import unicodedata
from pathlib import Path

import pandas as pd

COLUMN_CANDIDATES = {
    "datetime": ["fecha y hora", "fecha_hora", "datetime", "timestamp"],
    "date": ["fecha", "fecha de publicacion", "date", "publish date", "fecha_publicacion"],
    "time": ["hora", "hora de publicacion", "time", "publish time"],
    "reach": ["alcance", "reach", "impresiones", "impressions"],
    "engagement": ["interacciones", "engagement", "reacciones", "reactions", "me gusta", "likes"],
    "comments": ["comentarios", "comments"],
    "shares": ["veces compartido", "compartidos", "shares"],
    "type": ["tipo", "tipo de contenido", "content type", "type", "formato"],
}

WEEKDAY_NAMES = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]


def _normalize(text):
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", text.strip().lower())


def _match_columns(columns):
    normalized = {col: _normalize(col) for col in columns}
    mapping = {}
    for concept, candidates in COLUMN_CANDIDATES.items():
        norm_candidates = [_normalize(c) for c in candidates]
        for col, norm_col in normalized.items():
            if norm_col in norm_candidates:
                mapping[concept] = col
                break
    return mapping


def _read_file(path):
    if path.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(path)
    return pd.read_csv(path)


def load_metrics(metricas_dir):
    """Lee todos los CSV/XLSX de la carpeta de metricas y los combina en un
    solo DataFrame con las columnas que se lograron reconocer."""
    frames = []
    for path in sorted(Path(metricas_dir).glob("*")):
        if path.suffix.lower() not in (".csv", ".xlsx", ".xls"):
            continue
        try:
            df = _read_file(path)
        except Exception:
            continue
        mapping = _match_columns(df.columns)
        if not mapping:
            continue
        renamed = df.rename(columns={v: k for k, v in mapping.items()})
        keep = [c for c in mapping if c in renamed.columns]
        frames.append(renamed[keep])

    if not frames:
        return None
    return pd.concat(frames, ignore_index=True, sort=False)


def default_pattern():
    """Patron por defecto cuando aun no hay metricas suficientes."""
    return {
        "best_hours": [12, 18, 20],
        "best_weekdays": [4, 5, 6],  # viernes, sabado, domingo
        "avg_posts_per_day": 1.0,
        "top_types": [],
        "sample_size": 0,
    }


def analyze_pattern(df):
    """Calcula mejores horas/dias, promedio de posts por dia y temas top."""
    if df is None or df.empty:
        return default_pattern()

    dt = None
    if "datetime" in df.columns:
        dt = pd.to_datetime(df["datetime"], errors="coerce", dayfirst=True)
    elif "date" in df.columns:
        date_part = df["date"].astype(str)
        time_part = df["time"].astype(str) if "time" in df.columns else ""
        dt = pd.to_datetime((date_part + " " + time_part).str.strip(), errors="coerce", dayfirst=True)

    if dt is None or dt.isna().all():
        return default_pattern()

    df = df.copy()
    df["_dt"] = dt
    df = df.dropna(subset=["_dt"])
    if df.empty:
        return default_pattern()

    score = pd.Series(0.0, index=df.index)
    for col in ("engagement", "comments", "shares", "reach"):
        if col in df.columns:
            score = score + pd.to_numeric(df[col], errors="coerce").fillna(0)
    df["_score"] = score

    df["_hour"] = df["_dt"].dt.hour
    df["_weekday"] = df["_dt"].dt.dayofweek

    best_hours = df.groupby("_hour")["_score"].mean().sort_values(ascending=False).head(3).index.tolist()
    best_weekdays = df.groupby("_weekday")["_score"].mean().sort_values(ascending=False).head(3).index.tolist()

    posts_per_day = df.groupby(df["_dt"].dt.date).size()
    avg_posts_per_day = round(float(posts_per_day.mean()), 1) if not posts_per_day.empty else 1.0

    top_types = []
    if "type" in df.columns:
        top_types = df.groupby("type")["_score"].mean().sort_values(ascending=False).head(3).index.tolist()

    return {
        "best_hours": best_hours or [12, 18, 20],
        "best_weekdays": best_weekdays or [4, 5, 6],
        "avg_posts_per_day": max(1.0, avg_posts_per_day),
        "top_types": top_types,
        "sample_size": len(df),
    }


def summarize_pattern(pattern):
    """Texto legible del patron, para pasarselo a la IA como contexto."""
    if pattern["sample_size"] == 0:
        return (
            "No hay suficientes metricas historicas todavia; se usara un patron "
            "por defecto (publicaciones al mediodia, tarde y noche, priorizando "
            "el fin de semana)."
        )

    horas = ", ".join(f"{h}:00" for h in pattern["best_hours"])
    dias = ", ".join(WEEKDAY_NAMES[d] for d in pattern["best_weekdays"])
    tipos = ", ".join(pattern["top_types"]) if pattern["top_types"] else "sin datos suficientes"

    return (
        f"Basado en {pattern['sample_size']} publicaciones analizadas:\n"
        f"- Mejores horas historicas: {horas}\n"
        f"- Mejores dias historicos: {dias}\n"
        f"- Promedio de publicaciones por dia: {pattern['avg_posts_per_day']}\n"
        f"- Tipos/temas de contenido con mejor desempeno: {tipos}"
    )


def build_pattern(metricas_dir):
    df = load_metrics(metricas_dir)
    pattern = analyze_pattern(df)
    pattern["summary"] = summarize_pattern(pattern)
    return pattern
