"""Punto de entrada: agente de programacion de contenido para paginas de Facebook.

Flujo: elige pagina -> valida credenciales -> analiza metricas anteriores ->
pide fecha de inicio -> analiza cada imagen con IA (usable si/no + copy) ->
genera el calendario -> pide confirmacion -> programa en Facebook y mueve
las imagenes usadas al basurero.
"""

import sys
from datetime import date, datetime, timedelta

import config
from ai_providers import get_provider
from core import images, metrics
from core.scheduler import generate_schedule
from facebook import graph_api


def elegir_pagina():
    paginas = config.list_pages()
    if not paginas:
        print(f"No hay carpetas de pagina dentro de '{config.PAGINAS_DIR}'.")
        print(
            "Crea una carpeta por pagina (ej. paginas/Mi Pagina) con sus "
            "subcarpetas imagenes/, metricas/, basurero/ y su lineamientos.md."
        )
        sys.exit(1)

    if len(paginas) == 1:
        print(f"Pagina detectada: {paginas[0]}")
        return paginas[0]

    print("Paginas disponibles:")
    for i, nombre in enumerate(paginas, start=1):
        print(f"  {i}. {nombre}")
    while True:
        eleccion = input("Elige el numero de la pagina a trabajar: ").strip()
        if eleccion.isdigit() and 1 <= int(eleccion) <= len(paginas):
            return paginas[int(eleccion) - 1]
        print("Opcion invalida, intenta de nuevo.")


def pedir_fecha_inicio():
    while True:
        raw = input(
            "Desde que fecha quieres iniciar la programacion? (YYYY-MM-DD, enter = manana): "
        ).strip()
        if not raw:
            return date.today() + timedelta(days=1)
        try:
            return datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError:
            print("Formato invalido, usa YYYY-MM-DD.")


def confirmar(mensaje):
    return input(f"{mensaje} (si/no): ").strip().lower() in ("si", "s", "y", "yes")


def main():
    config.load_env()

    nombre_pagina = elegir_pagina()
    paths = config.PagePaths(nombre_pagina)
    paths.ensure()

    print(f"\n=== Trabajando con la pagina: {nombre_pagina} ===\n")

    ai_config = config.get_ai_config()
    provider = get_provider(ai_config)

    page_id, access_token = config.get_page_credentials(nombre_pagina)
    print("Validando token de Facebook...")
    info = graph_api.validate_token(page_id, access_token)
    print(f"Token valido para la pagina: {info.get('name', page_id)}\n")

    if not paths.lineamientos.exists():
        print(
            f"No existe {paths.lineamientos}. Crea ese archivo con los "
            "lineamientos de contenido de la pagina antes de continuar."
        )
        sys.exit(1)
    lineamientos = paths.lineamientos.read_text(encoding="utf-8")

    print("Analizando metricas de publicaciones anteriores...")
    pattern = metrics.build_pattern(paths.metricas)
    print(pattern["summary"], "\n")

    disponibles = images.list_available_images(paths.imagenes)
    if not disponibles:
        print(f"No hay imagenes disponibles en {paths.imagenes}.")
        sys.exit(1)
    print(f"Imagenes disponibles: {len(disponibles)}\n")

    fecha_inicio = pedir_fecha_inicio()
    max_dias = config.get_max_schedule_days()

    print(f"\nAnalizando imagenes con IA ({ai_config['provider']} / {ai_config['model']})...\n")
    aceptadas = []
    for img_path in disponibles:
        print(f"  - {img_path.name} ... ", end="", flush=True)
        try:
            resultado = provider.analyze_image(img_path, lineamientos, pattern["summary"])
        except Exception as exc:
            print(f"ERROR ({exc}), se deja para la proxima corrida.")
            continue

        if resultado["usable"] and resultado["copy"]:
            print("usable.")
            aceptadas.append({"image_path": img_path, "copy": resultado["copy"]})
        else:
            print(f"descartada ({resultado['reason'] or 'sin razon'}), se deja en imagenes/.")

    if not aceptadas:
        print("\nNinguna imagen fue considerada usable. No hay nada que programar.")
        sys.exit(0)

    plan = generate_schedule(aceptadas, fecha_inicio, pattern, max_dias)

    print(f"\n=== Plan propuesto ({len(plan)} publicaciones, tope {max_dias} dias) ===\n")
    for item in plan:
        fecha_txt = item["scheduled_at"].strftime("%Y-%m-%d %H:%M")
        copy_corto = item["copy"][:80].replace("\n", " ")
        print(f"  [{fecha_txt}] {item['image_path'].name} -> {copy_corto}...")

    print()
    if not confirmar("Confirmas programar estas publicaciones en Facebook?"):
        print("Cancelado. No se publico ni se movio ninguna imagen.")
        return

    print("\nProgramando publicaciones...\n")
    exitosas = 0
    for item in plan:
        try:
            resultado = graph_api.schedule_photo_post(
                page_id, access_token, item["image_path"], item["copy"], item["scheduled_at"]
            )
            images.move_to_basurero(item["image_path"], paths.basurero)
            exitosas += 1
            print(f"  OK    {item['image_path'].name} -> {item['scheduled_at']} (id: {resultado.get('id') or resultado.get('post_id')})")
        except Exception as exc:
            print(f"  ERROR {item['image_path'].name}: {exc} (se deja en imagenes/)")

    print(f"\nListo: {exitosas}/{len(plan)} publicaciones programadas correctamente.")


if __name__ == "__main__":
    main()
