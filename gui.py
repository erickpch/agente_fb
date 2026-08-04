"""Interfaz grafica simple (Tkinter) para el agente de contenido.

No reimplementa la logica de `main.py`: sube imagenes en bulk a la
carpeta `imagenes/` de la pagina elegida, y para "iniciar el agente" corre
`main.py` como subproceso mostrando su salida en vivo y dejando escribir
respuestas a sus prompts (fecha de inicio, confirmacion "si/no", etc.) —
asi se conserva intacto el gate de confirmacion antes de tocar Facebook.
"""

import queue
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

import config

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp", ".gif")


class AgenteGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Agente de contenido - Facebook")
        self.geometry("780x580")
        self.minsize(600, 400)

        self.proceso = None
        self.output_queue = queue.Queue()

        self._build_widgets()
        self._refresh_paginas()
        self.after(100, self._poll_output)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_widgets(self):
        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")

        ttk.Label(top, text="Pagina:").pack(side="left")
        self.pagina_var = tk.StringVar()
        self.pagina_combo = ttk.Combobox(top, textvariable=self.pagina_var, state="readonly", width=28)
        self.pagina_combo.pack(side="left", padx=(5, 10))

        ttk.Button(top, text="Refrescar", command=self._refresh_paginas).pack(side="left")
        ttk.Button(top, text="Subir imagenes...", command=self._subir_imagenes).pack(side="left", padx=(10, 0))

        self.iniciar_btn = ttk.Button(top, text="Iniciar agente", command=self._iniciar_agente)
        self.iniciar_btn.pack(side="left", padx=(10, 0))
        self.detener_btn = ttk.Button(top, text="Detener", command=self._detener_agente, state="disabled")
        self.detener_btn.pack(side="left", padx=(5, 0))

        self.status_var = tk.StringVar(value="Listo.")
        ttk.Label(self, textvariable=self.status_var, padding=(10, 4)).pack(fill="x")

        self.output = scrolledtext.ScrolledText(self, state="disabled", wrap="word", bg="#111", fg="#ddd")
        self.output.pack(fill="both", expand=True, padx=10, pady=(0, 5))

        bottom = ttk.Frame(self, padding=(10, 0, 10, 10))
        bottom.pack(fill="x")
        self.input_var = tk.StringVar()
        self.input_entry = ttk.Entry(bottom, textvariable=self.input_var, state="disabled")
        self.input_entry.pack(side="left", fill="x", expand=True)
        self.input_entry.bind("<Return>", lambda e: self._enviar_input())
        self.enviar_btn = ttk.Button(bottom, text="Enviar", command=self._enviar_input, state="disabled")
        self.enviar_btn.pack(side="left", padx=(5, 0))

    # -- paginas / imagenes -------------------------------------------------

    def _refresh_paginas(self):
        paginas = config.list_pages()
        self.pagina_combo["values"] = paginas
        if paginas and self.pagina_var.get() not in paginas:
            self.pagina_var.set(paginas[0])
        elif not paginas:
            self.pagina_var.set("")

    def _pagina_seleccionada(self):
        pagina = self.pagina_var.get()
        if not pagina:
            messagebox.showwarning("Sin pagina", "Elige o crea una pagina primero (carpeta en paginas/).")
            return None
        return pagina

    def _subir_imagenes(self):
        pagina = self._pagina_seleccionada()
        if not pagina:
            return
        archivos = filedialog.askopenfilenames(
            title=f"Elige imagenes para '{pagina}'",
            filetypes=[("Imagenes", "*.jpg *.jpeg *.png *.webp *.gif"), ("Todos los archivos", "*.*")],
        )
        if not archivos:
            return

        paths = config.PagePaths(pagina)
        paths.ensure()

        copiadas = 0
        omitidas = []
        for origen in archivos:
            origen_path = Path(origen)
            if origen_path.suffix.lower() not in IMAGE_EXTENSIONS:
                omitidas.append(origen_path.name)
                continue
            destino = self._nombre_disponible(paths.imagenes / origen_path.name)
            shutil.copy2(origen_path, destino)
            copiadas += 1

        mensaje = f"{copiadas} imagen(es) copiadas a '{pagina}/imagenes/'."
        if omitidas:
            mensaje += f" Omitidas (extension no soportada): {', '.join(omitidas)}"
        self.status_var.set(mensaje)
        messagebox.showinfo("Subida completa", mensaje)

    @staticmethod
    def _nombre_disponible(path):
        if not path.exists():
            return path
        base, suffix = path.stem, path.suffix
        i = 1
        candidato = path.with_name(f"{base}_{i}{suffix}")
        while candidato.exists():
            i += 1
            candidato = path.with_name(f"{base}_{i}{suffix}")
        return candidato

    # -- iniciar/detener el agente -------------------------------------------

    def _iniciar_agente(self):
        if self.proceso is not None:
            messagebox.showwarning("En ejecucion", "El agente ya esta corriendo.")
            return
        pagina = self._pagina_seleccionada()
        if not pagina:
            return

        # main.py numera las paginas en el mismo orden que config.list_pages(),
        # asi que si hay mas de una le mandamos ya el numero elegido aqui para
        # no obligar a repetir la seleccion dentro de la consola embebida.
        paginas = config.list_pages()
        indice = paginas.index(pagina) + 1 if len(paginas) > 1 else None

        self._append_output(f"\n=== Iniciando agente para '{pagina}' ===\n\n")
        try:
            self.proceso = subprocess.Popen(
                [sys.executable, "-u", "main.py"],
                cwd=str(config.BASE_DIR),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
        except OSError as exc:
            messagebox.showerror("Error", f"No se pudo iniciar main.py: {exc}")
            return

        self.iniciar_btn["state"] = "disabled"
        self.detener_btn["state"] = "normal"
        self.input_entry["state"] = "normal"
        self.enviar_btn["state"] = "normal"
        self.input_entry.focus_set()

        threading.Thread(target=self._leer_salida, args=(self.proceso,), daemon=True).start()

        if indice is not None:
            self._enviar_al_proceso(str(indice))

    def _leer_salida(self, proceso):
        # Lectura caracter a caracter: main.py imprime varios prompts sin
        # salto de linea final (input()), y leer por lineas se quedaria
        # bloqueado esperando un '\n' que nunca llega hasta que el usuario
        # responde, ocultando el prompt en la GUI.
        stdout = proceso.stdout
        try:
            for ch in iter(lambda: stdout.read(1), ""):
                self.output_queue.put(ch)
        finally:
            stdout.close()
            codigo = proceso.wait()
            self.output_queue.put(f"\n\n=== Proceso terminado (codigo {codigo}) ===\n")
            self.output_queue.put("__DONE__")

    def _poll_output(self):
        try:
            while True:
                item = self.output_queue.get_nowait()
                if item == "__DONE__":
                    self._on_proceso_terminado()
                else:
                    self._append_output(item)
        except queue.Empty:
            pass
        self.after(100, self._poll_output)

    def _on_proceso_terminado(self):
        self.proceso = None
        self.iniciar_btn["state"] = "normal"
        self.detener_btn["state"] = "disabled"
        self.input_entry["state"] = "disabled"
        self.enviar_btn["state"] = "disabled"

    def _append_output(self, texto):
        self.output["state"] = "normal"
        self.output.insert("end", texto)
        self.output.see("end")
        self.output["state"] = "disabled"

    def _enviar_input(self):
        if self.proceso is None:
            return
        texto = self.input_var.get()
        self.input_var.set("")
        self._enviar_al_proceso(texto)

    def _enviar_al_proceso(self, texto):
        if self.proceso is None or self.proceso.stdin is None:
            return
        self._append_output(f"{texto}\n")
        try:
            self.proceso.stdin.write(texto + "\n")
            self.proceso.stdin.flush()
        except (BrokenPipeError, OSError):
            pass

    def _detener_agente(self):
        if self.proceso is None:
            return
        if not messagebox.askyesno(
            "Detener",
            "Seguro que quieres detener el agente?\n\n"
            "Si ya se programaron publicaciones en Facebook antes de "
            "detenerlo, esas NO se cancelan.",
        ):
            return
        self.proceso.terminate()

    def _on_close(self):
        if self.proceso is not None and not messagebox.askyesno(
            "Salir", "El agente sigue corriendo. Salir de todas formas?"
        ):
            return
        if self.proceso is not None:
            self.proceso.terminate()
        self.destroy()


def main():
    config.load_env()
    app = AgenteGUI()
    app.mainloop()


if __name__ == "__main__":
    main()
