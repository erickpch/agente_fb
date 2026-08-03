"""Manejo de la cola de imagenes: listar disponibles y mover usadas a basurero."""

import shutil
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def list_available_images(imagenes_dir):
    imagenes_dir = Path(imagenes_dir)
    if not imagenes_dir.exists():
        return []
    return sorted(
        p for p in imagenes_dir.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS
    )


def move_to_basurero(image_path, basurero_dir):
    """Mueve la imagen ya usada al basurero, evitando colisiones de nombre."""
    basurero_dir = Path(basurero_dir)
    basurero_dir.mkdir(parents=True, exist_ok=True)

    destino = basurero_dir / Path(image_path).name
    if destino.exists():
        stem, suffix = destino.stem, destino.suffix
        i = 1
        while (basurero_dir / f"{stem}_{i}{suffix}").exists():
            i += 1
        destino = basurero_dir / f"{stem}_{i}{suffix}"

    shutil.move(str(image_path), str(destino))
    return destino
