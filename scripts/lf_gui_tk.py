#!/usr/bin/env python3
"""Frontal Tkinter de LinguaForge.

Ventana única y fina sobre `scripts/linguaforge_gui.sh --headless`.
No reimplementa el pipeline: solo recoge opciones, valida y muestra eventos.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox, ttk

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR / "lib"))


def _wine_unix_path(path: Path) -> str:
    """Convierte una ruta Windows (C:\\..., Z:\\...) a ruta Unix de Wine."""
    try:
        completed = subprocess.run(
            ["winepath", "-u", str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
        if completed.returncode == 0 and completed.stdout.strip():
            return completed.stdout.strip()
    except Exception:
        pass
    return str(path)

from linguaforge import platform as portability  # noqa: E402

from lf_gui_core import (  # noqa: E402
    EtaTracker,
    HeadlessRunner,
    build_env,
    cli_command,
    default_paths,
    harvest_command,
    inject_command,
    exit_message,
    filter_sdk_lines,
    install_command,
    is_game_folder,
    is_sdk_folder,
    load_engines,
    load_pairs,
    load_units_json,
    filter_review_units,
    REVIEW_STATUS_FILTERS,
    parse_eta_seconds,
    parse_event,
    parse_tolerant_modules,
    read_conf,
    sdk_failure_message,
    should_offer_tolerant,
    size_for,
    write_conf,
)

GUI_SCRIPT = Path(
    os.environ.get("LF_GUI_SCRIPT", SCRIPT_DIR / "linguaforge_gui.sh")
)

HELP_GAME = (
    'Elige la carpeta que contiene la carpeta "game". Es el juego original: '
    "nunca se modifica."
)
HELP_SDK = (
    "Carpeta del SDK de Ren'Py, la que contiene renpy.sh (o renpy.exe en "
    "Windows). Se recuerda para la próxima vez."
)
HELP_PAIR = (
    "Idioma del juego y al que se traducirá. Solo aparecen pares probados."
)
HELP_ENGINE = (
    "Argos: rápido y simple. OPUS-MT: suele traducir mejor. "
    '"big" tarda más y pesa más.'
)
HELP_OPEN = "Al terminar, ofrece abrir la copia jugable ya traducida."
HELP_CAPTURE = (
    "Guarda en la copia los textos que el juego intenta mostrar sin traducción. "
    "Después podrás importarlos con linguaforge harvest y volver a inyectar. "
    "No modifica el original."
)
HELP_IMAGES = (
    "Beta: detecta texto dentro de imágenes y lo traduce antes de jugar. "
    "Solo aplica etiquetas únicas de fondo plano; logos, menús compuestos y "
    "CGs se omiten para no dañar el arte. Guarda respaldo en la copia. "
    "No modifica el original ni añade lentitud al juego."
)
HELP_PERFORMANCE = (
    "Perfil de rendimiento para la traducción local. Por defecto conserva "
    "el comportamiento actual. Bajo usa un hilo; Medio y Alto usan más "
    "núcleos; GPU intenta CTranslate2 en CUDA y, si falla, se puede volver "
    "a Por defecto. En juegos con Argos el perfil no cambia el motor."
)
HELP_SHARED = (
    "Guarda y reutiliza traducciones y términos de glosario en una memoria "
    "compartida entre todos los proyectos (TM y glosario en la carpeta de "
    "datos de LinguaForge). Útil para actualizar juegos y reutilizar trabajo."
)
HELP_REVIEW = (
    "Abre el proyecto actual para revisar y corregir traducciones sin salir "
    "de LinguaForge. Los cambios se guardan como revisados y pasan a la TM "
    "como traducción humana."
)


def _cli_subprocess(
    command: list[str], **kwargs: object
) -> subprocess.CompletedProcess[str]:
    """Ejecuta la CLI desde la GUI sin consola visible ni errores de encoding."""
    env = dict(os.environ)
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.setdefault("PYTHONUNBUFFERED", "1")
    options: dict[str, object] = {
        "capture_output": True,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "check": False,
        "env": env,
    }
    if os.name == "nt":
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if flags:
            options["creationflags"] = flags
    options.update(kwargs)
    return subprocess.run(command, **options)


class LinguaForgeApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("LinguaForge")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.base_font = tkfont.nametofont("TkDefaultFont")
        self.pad = max(4, self.base_font.metrics("linespace") // 2)
        self.root.minsize(
            self.base_font.measure("M" * 78),
            self.base_font.metrics("linespace") * 27,
        )

        self.conf_path = portability.config_dir() / "launcher.conf"
        self.pairs = load_pairs(GUI_SCRIPT)
        self.engines = load_engines(GUI_SCRIPT)
        self.engine_by_display = {engine.display: engine for engine in self.engines}
        self.pair_by_label = {pair.label: pair for pair in self.pairs}

        self.runner: HeadlessRunner | None = None
        self.poll_job: str | None = None
        self.running = False
        self.result: dict[str, str] = {}
        self.last_error = None
        self.last_log = ""
        self.last_warning = ""
        self.tolerant_run = False
        self.tolerant_attempted = False
        self.tolerant_modules: list[str] = []
        self.details_lines: list[str] = []
        self.eta = EtaTracker()
        self.tooltip: tk.Toplevel | None = None
        self.details_visible = False
        self.details_var = tk.BooleanVar(value=False)
        self._install_thread: threading.Thread | None = None
        self._recommend_game = ""
        self.recommend_var = tk.StringVar(value="SDK recomendado: selecciona un juego")

        self.game_var = tk.StringVar()
        self.sdk_var = tk.StringVar()
        self.pair_var = tk.StringVar()
        self.engine_var = tk.StringVar()
        self.open_var = tk.BooleanVar(value=True)
        self.game_engine_var = tk.BooleanVar(value=False)
        self.capture_var = tk.BooleanVar(value=False)
        self.images_var = tk.BooleanVar(value=False)
        self.shared_var = tk.BooleanVar(value=False)
        self.performance_var = tk.StringVar(value="Por defecto")
        self._option_widgets: list[tk.Widget] = []
        self.stage_var = tk.StringVar(value="Preparado.")
        self.eta_var = tk.StringVar(value="--:--")

        self._build_ui()
        self._load_conf()
        self._validate()
        self.game_var.trace_add("write", lambda *_: self._validate())
        self.sdk_var.trace_add("write", lambda *_: self._validate())


    def _section(self, parent: ttk.Frame, title: str, row: int) -> ttk.LabelFrame:
        frame = ttk.LabelFrame(parent, text=title, padding=self.pad)
        frame.grid(row=row, column=0, sticky="ew", pady=(0, self.pad))
        frame.columnconfigure(1, weight=1)
        return frame

    def _help_button(
        self, parent: ttk.Frame, row: int, text: str, title: str
    ) -> None:
        button = ttk.Button(
            parent,
            text="!",
            width=2,
            command=lambda: messagebox.showinfo(title, text),
        )
        button.grid(row=row, column=4, sticky="w", padx=(self.pad, 0))
        self._attach_tooltip(button, text)

    def _attach_tooltip(self, widget: tk.Widget, text: str) -> None:
        def show(_event: tk.Event) -> None:
            if self.tooltip is not None:
                return
            tip = tk.Toplevel(widget)
            tip.wm_overrideredirect(True)
            try:
                tip.attributes("-topmost", True)
            except tk.TclError:
                pass
            ttk.Label(tip, text=text, justify="left", padding=self.pad).pack()
            x = widget.winfo_rootx() + widget.winfo_width() + self.pad
            y = widget.winfo_rooty()
            tip.geometry(f"+{x}+{y}")
            self.tooltip = tip

        def hide(_event: tk.Event) -> None:
            if self.tooltip is not None:
                self.tooltip.destroy()
                self.tooltip = None

        widget.bind("<Enter>", show, add="+")
        widget.bind("<Leave>", hide, add="+")

    def _build_ui(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main = ttk.Frame(self.root, padding=self.pad)
        main.grid(row=0, column=0, sticky="nsew")
        main.columnconfigure(0, weight=1)

        properties = self._section(main, "Propiedades del juego", 0)
        ttk.Label(properties, text="Carpeta del juego:").grid(
            row=0, column=0, sticky="w", pady=(0, self.pad)
        )
        self.game_entry = ttk.Entry(properties, textvariable=self.game_var)
        self.game_entry.grid(
            row=0, column=1, sticky="ew", pady=(0, self.pad)
        )
        ttk.Button(
            properties, text="Seleccionar", command=self.pick_game
        ).grid(row=0, column=2, padx=self.pad, pady=(0, self.pad))
        self.game_status = ttk.Label(properties, text="✘")
        self.game_status.grid(row=0, column=3, sticky="w", pady=(0, self.pad))
        self._help_button(properties, 0, HELP_GAME, "Carpeta del juego")

        ttk.Label(properties, text="Carpeta del SDK:").grid(
            row=1, column=0, sticky="w", pady=(0, self.pad)
        )
        self.sdk_entry = ttk.Entry(properties, textvariable=self.sdk_var)
        self.sdk_entry.grid(row=1, column=1, sticky="ew", pady=(0, self.pad))
        ttk.Button(properties, text="Seleccionar", command=self.pick_sdk).grid(
            row=1, column=2, padx=self.pad, pady=(0, self.pad)
        )
        self.sdk_status = ttk.Label(properties, text="✘")
        self.sdk_status.grid(row=1, column=3, sticky="w", pady=(0, self.pad))
        self._help_button(properties, 1, HELP_SDK, "Carpeta del SDK")
        ttk.Label(
            properties,
            textvariable=self.recommend_var,
            foreground="#555555",
        ).grid(
            row=2, column=0, columnspan=5, sticky="w", pady=(0, self.pad)
        )

        ttk.Label(properties, text="Idioma:").grid(
            row=3, column=0, sticky="w", pady=(0, self.pad)
        )
        self.pair_combo = ttk.Combobox(
            properties,
            textvariable=self.pair_var,
            state="readonly",
            values=[pair.label for pair in self.pairs],
        )
        self.pair_combo.grid(
            row=3, column=1, sticky="ew", pady=(0, self.pad)
        )
        self.pair_combo.bind("<<ComboboxSelected>>", lambda _e: self._validate())
        self._help_button(properties, 3, HELP_PAIR, "Idioma")

        options = self._section(main, "Opciones de traducción", 1)
        ttk.Label(options, text="Motor:").grid(
            row=0, column=0, sticky="w", pady=(0, self.pad)
        )
        self.engine_combo = ttk.Combobox(
            options,
            textvariable=self.engine_var,
            state="readonly",
            values=[engine.display for engine in self.engines],
        )
        self.engine_combo.grid(
            row=0, column=1, sticky="ew", pady=(0, self.pad)
        )
        self.engine_combo.bind(
            "<<ComboboxSelected>>", lambda _e: self._validate()
        )
        self.install_button = ttk.Button(
            options, text="Instalar", command=self.install_selected
        )
        self.install_button.grid(
            row=0, column=2, padx=self.pad, pady=(0, self.pad)
        )
        self.engine_status = ttk.Label(options, text="✘")
        self.engine_status.grid(row=0, column=3, sticky="w", pady=(0, self.pad))
        self._help_button(options, 0, HELP_ENGINE, "Motor")

        open_row = ttk.Frame(options)
        open_row.grid(row=1, column=0, columnspan=4, sticky="w", pady=(0, self.pad))
        open_check = ttk.Checkbutton(
            open_row,
            text="Abrir el juego al terminar",
            variable=self.open_var,
        )
        open_check.grid(row=0, column=0, sticky="w")
        self._option_widgets.append(open_check)
        help_button = ttk.Button(
            open_row,
            text="!",
            width=2,
            command=lambda: messagebox.showinfo("Abrir juego", HELP_OPEN),
        )
        help_button.grid(row=0, column=1, padx=(self.pad, 0))
        self._attach_tooltip(help_button, HELP_OPEN)
        game_engine_check = ttk.Checkbutton(
            options,
            text="Usar el motor del propio juego (opt-in, se copia fuera del original)",
            variable=self.game_engine_var,
        )
        game_engine_check.grid(
            row=2, column=0, columnspan=4, sticky="w", pady=(0, self.pad)
        )
        self._option_widgets.append(game_engine_check)
        capture_row = ttk.Frame(options)
        capture_row.grid(row=3, column=0, columnspan=4, sticky="w", pady=(0, self.pad))
        capture_check = ttk.Checkbutton(
            capture_row,
            text="Modo de captura (guarda textos sin traducir mientras juegas)",
            variable=self.capture_var,
        )
        capture_check.grid(row=0, column=0, sticky="w")
        self._option_widgets.append(capture_check)
        capture_help = ttk.Button(
            capture_row,
            text="!",
            width=2,
            command=lambda: messagebox.showinfo("Modo de captura", HELP_CAPTURE),
        )
        capture_help.grid(row=0, column=1, padx=(self.pad, 0))
        self._attach_tooltip(capture_help, HELP_CAPTURE)
        images_row = ttk.Frame(options)
        images_row.grid(
            row=4, column=0, columnspan=4, sticky="w", pady=(0, self.pad)
        )
        images_check = ttk.Checkbutton(
            images_row,
            text="Traducir texto de imágenes (beta)",
            variable=self.images_var,
        )
        images_check.grid(row=0, column=0, sticky="w")
        self._option_widgets.append(images_check)
        images_help = ttk.Button(
            images_row,
            text="!",
            width=2,
            command=lambda: messagebox.showinfo(
                "Traducir imágenes (beta)", HELP_IMAGES
            ),
        )
        images_help.grid(row=0, column=1, padx=(self.pad, 0))
        self._attach_tooltip(images_help, HELP_IMAGES)
        ttk.Label(options, text="Rendimiento:").grid(
            row=5, column=0, sticky="w", pady=(0, self.pad)
        )
        self.performance_combo = ttk.Combobox(
            options,
            textvariable=self.performance_var,
            state="readonly",
            values=["Por defecto", "Bajo", "Medio", "Alto", "GPU"],
        )
        self.performance_combo.grid(
            row=5, column=1, sticky="ew", pady=(0, self.pad)
        )
        self.performance_combo.bind(
            "<<ComboboxSelected>>", lambda _e: self._validate()
        )
        performance_help = ttk.Button(
            options,
            text="!",
            width=2,
            command=lambda: messagebox.showinfo(
                "Rendimiento", HELP_PERFORMANCE
            ),
        )
        performance_help.grid(
            row=5, column=4, sticky="w", padx=(self.pad, 0), pady=(0, self.pad)
        )
        self._attach_tooltip(performance_help, HELP_PERFORMANCE)
        shared_row = ttk.Frame(options)
        shared_row.grid(
            row=6, column=0, columnspan=5, sticky="w", pady=(0, self.pad)
        )
        shared_check = ttk.Checkbutton(
            shared_row,
            text="Compartir TM y glosario entre proyectos",
            variable=self.shared_var,
        )
        shared_check.grid(row=0, column=0, sticky="w")
        self._option_widgets.append(shared_check)
        shared_help = ttk.Button(
            shared_row,
            text="!",
            width=2,
            command=lambda: messagebox.showinfo(
                "Memoria compartida", HELP_SHARED
            ),
        )
        shared_help.grid(row=0, column=1, padx=(self.pad, 0))
        self._attach_tooltip(shared_help, HELP_SHARED)

        actions = ttk.Frame(main)
        actions.grid(row=2, column=0, sticky="ew", pady=(0, self.pad))
        actions.columnconfigure(1, weight=1)
        tools = ttk.Frame(actions)
        tools.grid(row=0, column=0, sticky="w")
        self.harvest_button = ttk.Button(
            tools, text="Importar captura", command=self.harvest_capture
        )
        self.harvest_button.grid(row=0, column=0, sticky="w")
        self.review_button = ttk.Button(
            tools, text="Revisar", command=self.open_review
        )
        self.review_button.grid(
            row=0, column=1, sticky="w", padx=(self.pad, 0)
        )
        self.start_button = ttk.Button(
            actions, text="EMPEZAR", command=self.start_flow
        )
        self.start_button.grid(row=0, column=2, padx=(self.pad, 0))
        self.cancel_button = ttk.Button(
            actions, text="CANCELAR", command=self.cancel_flow, state="disabled"
        )
        self.cancel_button.grid(row=0, column=3, padx=(self.pad, 0))
        ttk.Button(actions, text="Cerrar", command=self.on_close).grid(
            row=0, column=4, padx=(self.pad, 0)
        )

        self.status_frame = ttk.LabelFrame(
            main, text="Estado", padding=self.pad
        )
        self.status_frame.columnconfigure(0, weight=1)
        ttk.Label(
            self.status_frame, textvariable=self.stage_var
        ).grid(row=0, column=0, sticky="w")
        self.progress = ttk.Progressbar(
            self.status_frame, orient="horizontal", mode="determinate", maximum=100
        )
        self.progress.grid(row=1, column=0, sticky="ew", pady=self.pad)
        ttk.Label(
            self.status_frame, textvariable=self.eta_var
        ).grid(row=1, column=1, sticky="e", padx=(self.pad, 0))
        self.details_toggle = ttk.Checkbutton(
            self.status_frame,
            text="Mostrar detalles",
            variable=self.details_var,
            command=self.toggle_details,
        )
        self.details_toggle.grid(row=2, column=0, sticky="w")
        self.details_frame = ttk.Frame(self.status_frame)
        self.details_frame.grid(row=3, column=0, columnspan=2, sticky="nsew")
        self.details_frame.columnconfigure(0, weight=1)
        self.details_text = tk.Text(
            self.details_frame,
            height=8,
            wrap="word",
            state="disabled",
            font=tkfont.nametofont("TkFixedFont"),
        )
        self.details_text.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            self.details_frame, orient="vertical", command=self.details_text.yview
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.details_text.configure(yscrollcommand=scrollbar.set)
        self.details_frame.grid_remove()

        self.status_frame.grid_remove()


    def _selected_pair(self):
        return self.pair_by_label.get(self.pair_var.get().strip())

    def _selected_engine(self):
        return self.engine_by_display.get(self.engine_var.get().strip())

    def _validate(self) -> None:
        game_ok = is_game_folder(self.game_var.get().strip())
        sdk_ok = is_sdk_folder(self.sdk_var.get().strip())
        pair = self._selected_pair()
        engine = self._selected_engine()
        engine_ok = bool(engine and engine.installed)
        self.game_status.configure(
            text="✔" if game_ok else "✘", foreground="#1b7f3a" if game_ok else "#b00020"
        )
        self.sdk_status.configure(
            text="✔" if sdk_ok else "✘", foreground="#1b7f3a" if sdk_ok else "#b00020"
        )
        self.engine_status.configure(
            text="✔" if engine_ok else "✘",
            foreground="#1b7f3a" if engine_ok else "#b00020",
        )
        can_install = bool(
            engine
            and not engine.installed
            and install_command(SCRIPT_DIR, engine.id) is not None
        )
        self.install_button.configure(state="normal" if can_install else "disabled")
        valid = bool(game_ok and sdk_ok and pair and engine_ok)
        self.start_button.configure(state="normal" if valid else "disabled")
        self._refresh_recommendation()

    def _refresh_recommendation(self) -> None:
        game = self.game_var.get().strip()
        if not is_game_folder(game):
            if self._recommend_game:
                self._recommend_game = ""
                self.recommend_var.set("SDK recomendado: selecciona un juego")
            return
        if game == self._recommend_game:
            return
        self._recommend_game = game
        threading.Thread(
            target=self._load_recommendation, args=(game,), daemon=True
        ).start()

    def _load_recommendation(self, game: str) -> None:
        try:
            completed = _cli_subprocess(
                cli_command("doctor-game", game, "--json"),
                timeout=120,
            )
            data = json.loads(completed.stdout)
            recommendation = data.get("engine", {}).get("recommended_sdk")
            if recommendation:
                text = (
                    f"SDK recomendado: {recommendation['path']} "
                    f"({recommendation['version']})"
                )
                if not recommendation.get("exact"):
                    text += f" - {recommendation.get('warning', '')}"
            else:
                text = "SDK recomendado: no se pudo determinar"
        except Exception:
            text = "SDK recomendado: no disponible"
        def apply() -> None:
            if self.game_var.get().strip() == game:
                self.recommend_var.set(text)
        try:
            self.root.after(0, apply)
        except tk.TclError:
            pass

    def _all_valid(self) -> bool:
        return all(
            [
                is_game_folder(self.game_var.get().strip()),
                is_sdk_folder(self.sdk_var.get().strip()),
                self._selected_pair() is not None,
                self._selected_engine() is not None,
                bool(self._selected_engine() and self._selected_engine().installed),
            ]
        )


    def pick_game(self) -> None:
        selected = filedialog.askdirectory(
            title="Carpeta del juego (la que contiene game/)",
            initialdir=self.game_var.get().strip()
            or str(portability.projects_dir()),
        )
        if selected:
            self.game_var.set(selected)

    def pick_sdk(self) -> None:
        selected = filedialog.askdirectory(
            title="Carpeta del SDK (renpy.sh o renpy.exe)",
            initialdir=self.sdk_var.get().strip()
            or str(portability.sdk_dir()),
        )
        if selected:
            self.sdk_var.set(selected)


    def _load_conf(self) -> None:
        values = read_conf(self.conf_path)
        if is_game_folder(values.get("GAME", "")):
            self.game_var.set(values["GAME"])
        if is_sdk_folder(values.get("SDK", "")):
            self.sdk_var.set(values["SDK"])
        if not self.sdk_var.get():
            for candidate in sorted(portability.sdk_dir().glob("renpy-*-sdk")):
                if is_sdk_folder(str(candidate)):
                    self.sdk_var.set(str(candidate))
                    break
        pair_key = values.get("PAIR", "")
        for pair in self.pairs:
            if pair.key == pair_key:
                self.pair_var.set(pair.label)
                break
        engine_id = values.get("ENGINE", "")
        for engine in self.engines:
            if engine.id == engine_id:
                self.engine_var.set(engine.display)
                break
        if not self.pair_var.get() and self.pairs:
            self.pair_var.set(self.pairs[0].label)
        if not self.engine_var.get() and self.engines:
            installed = next((e for e in self.engines if e.installed), self.engines[0])
            self.engine_var.set(installed.display)
        self.shared_var.set(values.get("SHARED") == "1")

    def harvest_capture(self) -> None:
        game = self.game_var.get().strip()
        if not is_game_folder(game):
            messagebox.showinfo(
                "Importar captura", "Selecciona primero un juego."
            )
            return
        copy, project = default_paths(game)
        engine = self._selected_engine()
        if engine is not None and engine.id in {"opus_base", "opus_big"}:
            chain = "glossary,tm,opus_mt,manual"
            variant = engine.id.removeprefix("opus_")
        else:
            chain = "glossary,tm,argos,manual"
            variant = None
        try:
            completed = _cli_subprocess(
                harvest_command(
                    project,
                    chain=chain,
                    offline=True,
                    opus_variant=variant,
                ),
                cwd=str(SCRIPT_DIR.parent),
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            messagebox.showerror("Importar captura", str(exc))
            return
        output = (completed.stdout or "") + (completed.stderr or "")
        if completed.returncode != 0:
            messagebox.showerror("Importar captura", output.strip() or "Error")
            return
        messagebox.showinfo("Importar captura", output.strip() or "Hecho")
        if not messagebox.askyesno(
            "Reinyectar",
            "¿Reinyectar ahora la copia sin modo de captura para dejarla limpia?",
        ):
            return
        try:
            reinject = _cli_subprocess(
                inject_command(project, copy),
                cwd=str(SCRIPT_DIR.parent),
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            messagebox.showerror("Reinyectar", str(exc))
            return
        reinject_output = (reinject.stdout or "") + (reinject.stderr or "")
        if reinject.returncode != 0:
            messagebox.showerror("Reinyectar", reinject_output.strip() or "Error")
        else:
            messagebox.showinfo("Reinyectar", reinject_output.strip() or "Hecho")

    def _save_conf(self) -> None:
        pair = self._selected_pair()
        engine = self._selected_engine()
        values = {}
        if is_game_folder(self.game_var.get().strip()):
            values["GAME"] = self.game_var.get().strip()
        if is_sdk_folder(self.sdk_var.get().strip()):
            values["SDK"] = self.sdk_var.get().strip()
        if pair is not None:
            values["PAIR"] = pair.key
        if engine is not None:
            values["ENGINE"] = engine.id
        if self.shared_var.get():
            values["SHARED"] = "1"
        write_conf(self.conf_path, values)


    def open_review(self) -> None:
        game = self.game_var.get().strip()
        if not is_game_folder(game):
            messagebox.showinfo(
                "Revisar traducción", "Selecciona primero un juego."
            )
            return
        _copy, project = default_paths(game)
        units_path = project / "units.json"
        if not units_path.is_file():
            messagebox.showinfo(
                "Revisar traducción",
                "No hay un proyecto traducido todavía para este juego.\n\n"
                f"Proyecto esperado: {project}",
            )
            return
        try:
            units = load_units_json(units_path)
        except Exception as exc:
            messagebox.showerror(
                "Revisar traducción",
                f"No se pudo leer units.json:\n{exc}",
            )
            return
        ReviewDialog(
            self,
            project,
            units,
            shared=self.shared_var.get(),
        )


    def install_selected(self) -> None:
        engine = self._selected_engine()
        if engine is None:
            return
        command = install_command(SCRIPT_DIR, engine.id)
        if command is None:
            if engine.id in {"opus_base", "opus_big"}:
                messagebox.showinfo(
                    "Instalar motor",
                    "La instalación automática de OPUS-MT no está disponible "
                    "en este paquete. Copia el modelo en models\\opus-mt "
                    "(ver models\\LEEME_MODELOS.md).",
                )
            else:
                messagebox.showinfo(
                    "Instalar motor",
                    "Este motor no se instala desde aquí. Para Argos usa:\n"
                    "linguaforge models install argos",
                )
            return
        if not messagebox.askyesno(
            "Instalar modelo",
            f"Se instalará {engine.label}. Puede tardar y requiere red.\n\n¿Continuar?",
        ):
            return
        self.install_button.configure(state="disabled")
        self.stage_var.set(f"Instalando {engine.label}…")
        self._show_status()
        self._install_thread = threading.Thread(
            target=self._run_install, args=(command,), daemon=True
        )
        self._install_thread.start()

    def _run_install(self, command: list[str]) -> None:
        try:
            completed = _cli_subprocess(command, timeout=1800)
        except Exception as exc:
            completed = subprocess.CompletedProcess(command, 1, "", str(exc))
        try:
            self.root.after(0, lambda: self._after_install(completed))
        except tk.TclError:
            pass

    def _after_install(self, completed: subprocess.CompletedProcess[str]) -> None:
        current = self._selected_engine()
        current_id = current.id if current else ""
        self.engines = load_engines(GUI_SCRIPT)
        self.engine_by_display = {
            engine.display: engine for engine in self.engines
        }
        self.engine_combo.configure(
            values=[engine.display for engine in self.engines]
        )
        selected = None
        for engine in self.engines:
            if engine.id == current_id:
                selected = engine
                break
        if selected is None:
            selected = next(
                (engine for engine in self.engines if engine.installed),
                self.engines[0] if self.engines else None,
            )
        if selected is not None:
            self.engine_var.set(selected.display)
        self._validate()
        if completed.returncode == 0:
            messagebox.showinfo(
                "Instalación",
                "La instalación terminó. Revisa el estado del motor.",
            )
        else:
            tail = (completed.stderr or completed.stdout or "").strip().splitlines()[-8:]
            messagebox.showerror(
                "Instalación fallida",
                "No se pudo instalar el modelo.\n\n" + "\n".join(tail),
            )


    def _show_status(self) -> None:
        if not self.status_frame.winfo_ismapped():
            self.status_frame.grid(row=3, column=0, sticky="ew", pady=(0, self.pad))
            self.root.update_idletasks()

    def toggle_details(self) -> None:
        self.details_visible = bool(self.details_var.get())
        if self.details_visible:
            self.details_frame.grid()
            self.root.update_idletasks()
        else:
            self.details_frame.grid_remove()

    def show_details(self) -> None:
        self.details_visible = True
        self.details_var.set(True)
        self.details_frame.grid()
        self.root.update_idletasks()

    def _lock_fields(self, locked: bool) -> None:
        state = "disabled" if locked else "normal"
        for widget in (self.game_entry, self.sdk_entry):
            widget.configure(state=state)
        for widget in (
            self.pair_combo,
            self.engine_combo,
            self.performance_combo,
        ):
            widget.configure(state="disabled" if locked else "readonly")
        self.start_button.configure(state="disabled")
        self.cancel_button.configure(state="normal" if locked else "disabled")
        self.install_button.configure(state="disabled")
        self.harvest_button.configure(state="disabled" if locked else "normal")
        self.review_button.configure(state="disabled" if locked else "normal")
        for widget in self._option_widgets:
            widget.configure(state="disabled" if locked else "normal")
        if not locked:
            self._validate()

    def _clear_details(self) -> None:
        self.details_lines.clear()
        self.details_text.configure(state="normal")
        self.details_text.delete("1.0", "end")
        self.details_text.configure(state="disabled")

    def _append_details(self, line: str) -> None:
        self.details_lines.append(line)
        if len(self.details_lines) > 250:
            self.details_lines = self.details_lines[-250:]
            self.details_text.configure(state="normal")
            self.details_text.delete("1.0", "end")
            self.details_text.insert("end", "\n".join(self.details_lines))
            self.details_text.see("end")
            self.details_text.configure(state="disabled")
        else:
            self.details_text.configure(state="normal")
            self.details_text.insert("end", line + "\n")
            self.details_text.see("end")
            self.details_text.configure(state="disabled")

    def start_flow(
        self,
        force_reset: bool = False,
        tolerant: bool = False,
        skip_confirm: bool = False,
    ) -> None:
        if self.running or not self._all_valid():
            return
        game = self.game_var.get().strip()
        sdk = self.sdk_var.get().strip()
        pair = self._selected_pair()
        engine = self._selected_engine()
        if pair is None or engine is None:
            return
        copy, project = default_paths(game)
        self.tolerant_run = tolerant
        self.tolerant_attempted = tolerant
        self.tolerant_modules = []
        if not skip_confirm and not force_reset:
            size = size_for(game)
            if not messagebox.askyesno(
                "Confirmar traducción",
                "Se creará una copia jugable en:\n"
                f"{copy}\n\n"
                f"Tamaño estimado del juego: {size}\n\n¿Continuar?",
            ):
                return
        self._save_conf()
        self.result = {}
        self.last_error = None
        self.last_log = ""
        self.last_warning = ""
        self._clear_details()
        self.eta = EtaTracker()
        self.progress.configure(value=0)
        self.stage_var.set(
            "Extracción tolerante: puede ser parcial"
            if tolerant
            else "Preparando…"
        )
        self.eta_var.set("--:--")
        self._lock_fields(True)
        self._show_status()
        env = build_env(
            os.environ,
            game=game,
            sdk=sdk,
            engine=engine.id,
            pair=pair,
            project=project,
            copy=copy,
            force_reset=force_reset,
            game_engine=self.game_engine_var.get(),
            tolerant=tolerant,
            capture=self.capture_var.get(),
            images=self.images_var.get(),
            shared=self.shared_var.get(),
            performance={
                "Por defecto": "default",
                "Bajo": "bajo",
                "Medio": "medio",
                "Alto": "alto",
                "GPU": "gpu",
            }.get(self.performance_var.get(), "default"),
        )
        self.runner = HeadlessRunner(GUI_SCRIPT, env)
        try:
            self.runner.start()
        except Exception as exc:
            self._lock_fields(False)
            self.runner = None
            messagebox.showerror("LinguaForge", f"No se pudo iniciar el flujo:\n{exc}")
            return
        self.running = True
        self.poll_job = self.root.after(100, self._poll)

    def _poll(self) -> None:
        if self.runner is None:
            return
        for kind, payload in self.runner.poll():
            if kind == "line":
                self._handle_line(str(payload))
            elif kind == "exit":
                self._finish(int(payload))
                return
        if self.running:
            self.poll_job = self.root.after(100, self._poll)

    def _handle_line(self, line: str) -> None:
        if not line:
            return
        self._append_details(line)
        self._note_tolerant_modules(line)
        event = parse_event(line)
        if event.kind == "progress":
            if event.pct is not None:
                self.progress.configure(value=event.pct)
            self.stage_var.set(event.message)
            seconds = parse_eta_seconds(event.message)
            self.eta_var.set(
                self.eta.update(event.pct or 0)
                if seconds is None
                else f"{seconds // 60:02d}:{seconds % 60:02d}"
            )
        elif event.kind == "result":
            self.result = event.data
        elif event.kind == "error":
            self.last_error = event
            self.stage_var.set(event.message)
        elif event.kind == "warning":
            self.last_warning = event.message
            self.stage_var.set("Terminado con avisos")
        elif event.kind == "log":
            self.last_log = event.log

    def _note_tolerant_modules(self, line: str) -> None:
        for name in parse_tolerant_modules(line):
            if name not in self.tolerant_modules:
                self.tolerant_modules.append(name)

    def cancel_flow(self) -> None:
        if not self.running or self.runner is None:
            return
        self.cancel_button.configure(state="disabled")
        self.stage_var.set("Cancelando…")
        self.runner.cancel()

    def _error_details(self) -> tuple[str, list[str]]:
        log_text = ""
        if self.last_log:
            try:
                log_text = Path(self.last_log).read_text(
                    encoding="utf-8", errors="replace"
                )
            except OSError:
                log_text = ""
        if not log_text:
            log_text = "\n".join(self.details_lines)
        lines = filter_sdk_lines(log_text)
        hint = sdk_failure_message(lines)
        if hint:
            reason = hint
        elif self.last_error is not None and self.last_error.message:
            reason = self.last_error.message
        else:
            reason = exit_message(self.last_error.code if self.last_error else 1)
        return reason, lines

    def _append_log_lines(self, lines: list[str]) -> None:
        for line in lines:
            if line not in self.details_lines:
                self._append_details(line)

    def _error_dialog(
        self,
        code: int,
        reason: str,
        lines: list[str],
        allow_tolerant: bool = False,
    ) -> None:
        top = tk.Toplevel(self.root)
        title = (
            "Juego no compatible"
            if code == 9
            else "Espacio insuficiente"
            if code == 10
            else f"Error {code}"
        )
        top.title(title)
        top.transient(self.root)
        top.grab_set()
        frame = ttk.Frame(top, padding=self.pad)
        frame.pack(fill="both", expand=True)
        if code == 9:
            header = (
                f"Juego no compatible\n\n{reason}\n\n"
                f"Log: {self.last_log or 'no disponible'}"
            )
        elif code == 10:
            header = (
                f"Espacio insuficiente\n\n{reason}\n\n"
                f"Log: {self.last_log or 'no disponible'}"
            )
        else:
            header = (
                f"Error {code}: {reason}\n\n"
                f"Log: {self.last_log or 'no disponible'}"
            )
        ttk.Label(
            frame,
            text=header,
            wraplength=self.base_font.measure("M" * 70),
            justify="left",
        ).pack(anchor="w", pady=(0, self.pad))
        body = tk.Text(
            frame,
            height=12,
            wrap="word",
            font=tkfont.nametofont("TkFixedFont"),
        )
        body.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(
            frame, orient="vertical", command=body.yview
        )
        scrollbar.pack(side="right", fill="y")
        body.configure(yscrollcommand=scrollbar.set)
        body.insert("1.0", "\n".join(lines) if lines else "Sin detalles técnicos.")
        body.configure(state="disabled")
        buttons = ttk.Frame(top, padding=(self.pad, 0, self.pad, self.pad))
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Cerrar", command=top.destroy).pack(anchor="e")
        if allow_tolerant:
            def retry() -> None:
                top.destroy()
                self.start_flow(tolerant=True, skip_confirm=True)

            ttk.Button(
                buttons,
                text="Reintentar con extracción tolerante",
                command=retry,
            ).pack(side="left")
        top.wait_window()

    def _finish(self, code: int) -> None:
        self.running = False
        self.cancel_button.configure(state="disabled")
        self._lock_fields(False)
        self._save_conf()
        self.runner = None
        if code == 0:
            self.progress.configure(value=100)
            self.stage_var.set(
                "Terminado con avisos." if self.last_warning else "Terminado."
            )
            self._show_success()
            if self.open_var.get() and messagebox.askyesno(
                "Abrir juego",
                "¿Abrir la copia jugable ahora?",
            ):
                self.open_game(
                    self.result.get("copy", ""),
                    self.result.get("wrapper", ""),
                )
        elif code == 130:
            self.stage_var.set("Cancelado por el usuario")
            messagebox.showinfo(
                "Cancelado",
                "Cancelado por el usuario. El progreso se guardó y se puede reanudar.",
            )
        elif code == 8:
            reason, lines = self._error_details()
            self.show_details()
            self._append_log_lines(lines)
            self.stage_var.set("Reinicio bloqueado.")
            self._error_dialog(8, reason, lines)
            if messagebox.askyesno(
                "Forzar reinicio",
                "El proyecto contiene trabajo y reiniciarlo perdería datos "
                "sin copia.\n\n¿Quieres forzar el reinicio? Se hará una copia "
                "de seguridad antes.",
            ):
                self.start_flow(force_reset=True)
        else:
            reason, lines = self._error_details()
            self.show_details()
            self._append_log_lines(lines)
            self.stage_var.set(
                "Juego no compatible."
                if code == 9
                else "Espacio insuficiente."
                if code == 10
                else f"Error {code}."
            )
            allow_tolerant = should_offer_tolerant(
                code, self.tolerant_attempted, reason, lines
            )
            if allow_tolerant:
                self.stage_var.set(
                    "Juego no compatible; puedes reintentar con "
                    "extracción tolerante."
                )
            self._error_dialog(
                code, reason, lines, allow_tolerant=allow_tolerant
            )

    def _show_success(self) -> None:
        copy = self.result.get("copy", "")
        wrapper = self.result.get("wrapper", "")
        top = tk.Toplevel(self.root)
        top.title(
            "Traducción completada con avisos"
            if self.last_warning
            else "Traducción completada"
        )
        top.transient(self.root)
        frame = ttk.Frame(top, padding=self.pad)
        frame.pack(fill="both", expand=True)
        ttk.Label(
            frame,
            text=(
                "La copia jugable está lista, con avisos."
                if self.last_warning
                else "La copia jugable está lista."
            ),
        ).pack(anchor="w")
        if self.last_warning:
            ttk.Label(
                frame,
                text=self.last_warning,
                wraplength=self.base_font.measure("M" * 70),
                justify="left",
            ).pack(anchor="w", pady=(self.pad, 0))
        ttk.Label(frame, text=f"Copia: {copy}", wraplength=self.base_font.measure("M" * 70)).pack(anchor="w", pady=(self.pad, 0))
        ttk.Label(frame, text=f"Lanzador: {wrapper}", wraplength=self.base_font.measure("M" * 70)).pack(anchor="w")
        if self.tolerant_run:
            note = "Extracción tolerante: puede ser parcial."
            if self.tolerant_modules:
                note += (
                    " Módulos sustituidos: "
                    + ", ".join(self.tolerant_modules)
                )
            else:
                note += " No se sustituyó ningún módulo."
            ttk.Label(
                frame,
                text=note,
                wraplength=self.base_font.measure("M" * 70),
                justify="left",
            ).pack(anchor="w", pady=(self.pad, 0))
        buttons = ttk.Frame(frame)
        buttons.pack(anchor="e", pady=(self.pad, 0))
        ttk.Button(
            buttons, text="Abrir juego", command=lambda: self.open_game(copy, wrapper)
        ).pack(side="left", padx=(0, self.pad))
        ttk.Button(
            buttons, text="Abrir carpeta", command=lambda: self.open_folder(copy)
        ).pack(side="left", padx=(0, self.pad))
        ttk.Button(buttons, text="Cerrar", command=top.destroy).pack(side="left")

    def open_game(self, copy: str, wrapper: str) -> None:
        try:
            if wrapper and Path(wrapper).is_file():
                target = Path(wrapper)
                if target.suffix.lower() == ".sh":
                    if os.name == "nt":
                        if portability.is_wine():
                            subprocess.Popen(
                                [
                                    "cmd", "/c", "start", "", "/unix",
                                    "/bin/sh", _wine_unix_path(target),
                                ],
                                cwd=copy or None,
                                start_new_session=True,
                            )
                            return
                    else:
                        subprocess.Popen(
                            ["/bin/sh", str(target)],
                            cwd=copy or None,
                            start_new_session=True,
                        )
                        return
                elif portability.is_wine():
                    unix = target.with_name("jugar_es.sh")
                    if unix.is_file():
                        subprocess.Popen(
                            [
                                "cmd", "/c", "start", "", "/unix",
                                "/bin/sh", _wine_unix_path(unix),
                            ],
                            cwd=copy or None,
                            start_new_session=True,
                        )
                        return
                if os.name == "nt":
                    if target.suffix.lower() in {".bat", ".cmd"}:
                        directory = copy or str(target.parent)
                        subprocess.Popen(
                            [
                                "cmd", "/c", "start", "", "/d",
                                directory, str(target),
                            ],
                            cwd=directory,
                        )
                    else:
                        os.startfile(str(target))  # type: ignore[attr-defined]
                    return
                subprocess.Popen(
                    [str(target)], cwd=copy or None, start_new_session=True
                )
            elif copy:
                if os.name == "nt":
                    os.startfile(copy)  # type: ignore[attr-defined]
                else:
                    subprocess.Popen(
                        ["xdg-open", copy], start_new_session=True
                    )
        except OSError as exc:
            messagebox.showerror("Abrir juego", str(exc))

    def open_folder(self, copy: str) -> None:
        if not copy:
            return
        try:
            if os.name == "nt":
                os.startfile(copy)  # type: ignore[attr-defined]
            else:
                subprocess.Popen(["xdg-open", copy], start_new_session=True)
        except OSError as exc:
            messagebox.showerror("Abrir carpeta", str(exc))


    def on_close(self) -> None:
        if self.running:
            if not messagebox.askyesno(
                "Cerrar LinguaForge",
                "Hay una traducción en curso. ¿Cancelar y cerrar?",
            ):
                return
            if self.runner is not None:
                self.runner.cancel()
            self.root.after(1000, self._force_close)
            return
        self.root.destroy()

    def _force_close(self) -> None:
        if self.runner is not None:
            self.runner.cancel()
        self.root.destroy()


_REVIEW_STATUS_LABELS = {
    "pending": "pendiente",
    "glossary": "glosario",
    "tm_exact": "tm exacta",
    "tm_fuzzy": "sugerencia tm",
    "mt": "mt",
    "reviewed": "revisada",
    "error": "error",
}


class ReviewDialog(tk.Toplevel):
    """Revisión y corrección de traducciones sin exportar CSV/PO."""

    LIMIT = 300

    def __init__(
        self,
        app: LinguaForgeApp,
        project_dir: Path,
        units: list[dict[str, object]],
        *,
        shared: bool = False,
    ) -> None:
        super().__init__(app.root)
        self.app = app
        self.project_dir = project_dir
        self.shared = shared
        self.all_units = units
        self.visible: list[dict[str, object]] = []
        self.current: dict[str, object] | None = None
        self.pad = app.pad
        self.title("Revisar traducción - LinguaForge")
        self.geometry("1000x660")
        self.minsize(760, 520)
        self.transient(app.root)
        self._search_job: str | None = None
        self._status_by_label = {
            label: key for key, label in REVIEW_STATUS_FILTERS
        }
        self._build()

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        frame = ttk.Frame(self, padding=self.pad)
        frame.grid(row=0, column=0, sticky="nsew")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(2, weight=1)

        filters = ttk.Frame(frame)
        filters.grid(row=0, column=0, sticky="ew", pady=(0, self.pad))
        ttk.Label(filters, text="Buscar:").grid(row=0, column=0, sticky="w")
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(filters, textvariable=self.search_var)
        self.search_entry.grid(
            row=0, column=1, sticky="ew", padx=(self.pad, self.pad)
        )
        filters.columnconfigure(1, weight=1)
        ttk.Label(filters, text="Estado:").grid(row=0, column=2, sticky="w")
        self.filter_var = tk.StringVar(value="Todas")
        self.filter_combo = ttk.Combobox(
            filters,
            textvariable=self.filter_var,
            state="readonly",
            width=18,
            values=[label for _key, label in REVIEW_STATUS_FILTERS],
        )
        self.filter_combo.grid(row=0, column=3, sticky="w", padx=(self.pad, 0))
        self.filter_combo.bind(
            "<<ComboboxSelected>>", lambda _event: self.refresh()
        )
        self.search_var.trace_add("write", lambda *_: self._schedule_refresh())
        self.summary_var = tk.StringVar(value="")
        ttk.Label(frame, textvariable=self.summary_var).grid(
            row=1, column=0, sticky="w", pady=(0, self.pad)
        )

        table = ttk.Frame(frame)
        table.grid(row=2, column=0, sticky="nsew")
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(
            table,
            columns=("status", "speaker", "source", "target"),
            show="headings",
            selectmode="browse",
            height=16,
        )
        for column, title, width in (
            ("status", "Estado", 100),
            ("speaker", "Hablante", 110),
            ("source", "Original", 330),
            ("target", "Traducción", 330),
        ):
            self.tree.heading(column, text=title)
            self.tree.column(column, width=width, anchor="w")
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll = ttk.Scrollbar(
            table, orient="vertical", command=self.tree.yview
        )
        yscroll.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=yscroll.set)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        editor = ttk.LabelFrame(frame, text="Unidad seleccionada", padding=self.pad)
        editor.grid(row=3, column=0, sticky="ew", pady=(self.pad, 0))
        editor.columnconfigure(0, weight=1)
        self.detail_var = tk.StringVar(
            value="Selecciona una unidad de la tabla."
        )
        ttk.Label(editor, textvariable=self.detail_var).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, self.pad)
        )
        ttk.Label(editor, text="Original:").grid(row=1, column=0, sticky="nw")
        self.source_text = tk.Text(
            editor,
            height=3,
            wrap="word",
            state="disabled",
            font=tkfont.nametofont("TkFixedFont"),
        )
        self.source_text.grid(
            row=1, column=1, sticky="ew", pady=(0, self.pad)
        )
        ttk.Label(editor, text="Traducción:").grid(row=2, column=0, sticky="nw")
        self.target_text = tk.Text(
            editor,
            height=4,
            wrap="word",
            state="disabled",
            font=tkfont.nametofont("TkFixedFont"),
        )
        self.target_text.grid(row=2, column=1, sticky="ew")
        self.save_button = ttk.Button(
            editor,
            text="Guardar y marcar revisada",
            command=self.save_current,
            state="disabled",
        )
        self.save_button.grid(
            row=3, column=0, sticky="w", pady=(self.pad, 0)
        )
        self.next_button = ttk.Button(
            editor,
            text="Guardar y siguiente",
            command=self.save_and_next,
            state="disabled",
        )
        self.next_button.grid(
            row=3, column=1, sticky="e", pady=(self.pad, 0)
        )

        footer = ttk.Frame(frame)
        footer.grid(row=4, column=0, sticky="ew", pady=(self.pad, 0))
        self.review_status = tk.StringVar(value="")
        ttk.Label(footer, textvariable=self.review_status).pack(side="left")
        ttk.Button(footer, text="Cerrar", command=self.destroy).pack(
            side="right"
        )
        if self.shared:
            ttk.Label(
                footer,
                text="TM compartida activa",
                foreground="#555555",
            ).pack(side="right", padx=(0, self.pad))
        self.refresh()

    def _short(self, value: object, limit: int = 180) -> str:
        text = " ".join(str(value or "").split())
        if len(text) <= limit:
            return text
        return text[: limit - 1] + "…"

    def _status_label(self, value: object) -> str:
        return _REVIEW_STATUS_LABELS.get(str(value or "pending"), str(value or ""))

    def _schedule_refresh(self) -> None:
        if self._search_job is not None:
            try:
                self.after_cancel(self._search_job)
            except tk.TclError:
                pass
        self._search_job = self.after(180, self._run_scheduled_refresh)

    def _run_scheduled_refresh(self) -> None:
        self._search_job = None
        self.refresh()

    def refresh(self) -> None:
        label = self.filter_var.get()
        status_key = self._status_by_label.get(label, "all")
        visible, total = filter_review_units(
            self.all_units,
            self.search_var.get(),
            status_key,
            self.LIMIT,
        )
        self.visible = visible
        for item in self.tree.get_children():
            self.tree.delete(item)
        for index, unit in enumerate(visible):
            self.tree.insert(
                "",
                "end",
                iid=str(index),
                values=(
                    self._status_label(unit.get("status")),
                    str(unit.get("speaker") or ""),
                    self._short(unit.get("source")),
                    self._short(unit.get("target")),
                ),
            )
        if total > len(visible):
            self.summary_var.set(
                f"Mostrando {len(visible)} de {total} coincidencias "
                f"(de {len(self.all_units)} unidades). Afina la búsqueda."
            )
        else:
            self.summary_var.set(
                f"{total} unidades coinciden (total {len(self.all_units)})."
            )
        self._set_editable(False)
        self.current = None

    def _set_editable(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        self.save_button.configure(state=state)
        self.next_button.configure(state=state)
        self.target_text.configure(state=state)

    def _on_select(self, _event: object = None) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        try:
            unit = self.visible[int(selection[0])]
        except (ValueError, IndexError):
            return
        self.current = unit
        self.detail_var.set(
            f"id: {unit.get('id')} | estado: {self._status_label(unit.get('status'))}"
            f" | origen: {unit.get('origin') or 'desconocido'}"
        )
        self.source_text.configure(state="normal")
        self.source_text.delete("1.0", "end")
        self.source_text.insert("1.0", str(unit.get("source") or ""))
        self.source_text.configure(state="disabled")
        self.target_text.configure(state="normal")
        self.target_text.delete("1.0", "end")
        self.target_text.insert("1.0", str(unit.get("target") or ""))
        self._set_editable(True)

    def save_current(self) -> bool:
        if self.current is None:
            return False
        target = self.target_text.get("1.0", "end-1c")
        if not target.strip():
            messagebox.showwarning(
                "Revisar traducción",
                "La traducción no puede estar vacía.",
                parent=self,
            )
            return False
        unit_id = str(self.current.get("id") or "")
        from linguaforge.core.project import Project
        from linguaforge.core import pipeline

        project = Project.load(self.project_dir)
        try:
            report = pipeline.review_import(
                project,
                [{"id": unit_id, "target": target}],
                mark_unchanged=True,
                shared=self.shared,
            )
        except Exception as exc:
            messagebox.showerror(
                "Revisar traducción",
                f"No se pudo guardar la revisión:\n{exc}",
                parent=self,
            )
            return False
        finally:
            project.close()
        self.current["target"] = target
        self.current["status"] = "reviewed"
        selection = self.tree.selection()
        if selection:
            index = selection[0]
            self.tree.item(
                index,
                values=(
                    self._status_label("reviewed"),
                    str(self.current.get("speaker") or ""),
                    self._short(self.current.get("source")),
                    self._short(self.current.get("target")),
                ),
            )
        changed = bool(report.updated)
        self.review_status.set(
            "Revisión guardada." if changed else "Sin cambios (ya revisada)."
        )
        return True

    def save_and_next(self) -> None:
        if not self.save_current():
            return
        selection = self.tree.selection()
        if not selection:
            return
        children = self.tree.get_children()
        try:
            index = list(children).index(selection[0])
        except ValueError:
            return
        if index + 1 < len(children):
            self.tree.selection_set(children[index + 1])
            self.tree.see(children[index + 1])
            self.tree.event_generate("<<TreeviewSelect>>")
        else:
            self.review_status.set("Última unidad de la lista.")


def main() -> int:
    smoke = os.environ.get("LF_UI_SMOKE") == "1"
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        print(f"No se pudo abrir Tkinter: {exc}", file=sys.stderr)
        return 1
    app = LinguaForgeApp(root)
    if smoke:
        root.after(500, root.destroy)
    try:
        root.mainloop()
    except KeyboardInterrupt:
        app.on_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
