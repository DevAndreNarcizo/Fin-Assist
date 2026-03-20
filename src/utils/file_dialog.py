"""
File dialog helper que usa zenity (GTK) quando disponível para
um dialog nativo moderno, com fallback para tkinter.filedialog.
"""
import subprocess
import shutil
from tkinter import filedialog


def _zenity_available():
    return shutil.which("zenity") is not None


def _build_zenity_filter(filetypes):
    """Converte filetypes do tkinter para formato zenity.
    Ex: [("CSV files", "*.csv")] -> ["--file-filter=CSV files | *.csv"]
    """
    filters = []
    for label, pattern in filetypes:
        filters.append(f"--file-filter={label} | {pattern}")
    return filters


def save_file(title="Salvar como...", defaultextension="", filetypes=None):
    """Abre dialog para salvar arquivo. Retorna path ou string vazia."""
    filetypes = filetypes or []

    if _zenity_available():
        cmd = [
            "zenity", "--file-selection", "--save",
            "--confirm-overwrite", f"--title={title}"
        ]
        cmd.extend(_build_zenity_filter(filetypes))

        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=120
            )
            if result.returncode == 0:
                path = result.stdout.strip()
                if defaultextension and not path.endswith(defaultextension):
                    path += defaultextension
                return path
            return ""
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass

    return filedialog.asksaveasfilename(
        defaultextension=defaultextension,
        filetypes=filetypes,
        title=title
    )


def open_file(title="Abrir arquivo...", filetypes=None):
    """Abre dialog para selecionar arquivo. Retorna path ou string vazia."""
    filetypes = filetypes or []

    if _zenity_available():
        cmd = ["zenity", "--file-selection", f"--title={title}"]
        cmd.extend(_build_zenity_filter(filetypes))

        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=120
            )
            if result.returncode == 0:
                return result.stdout.strip()
            return ""
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass

    return filedialog.askopenfilename(
        filetypes=filetypes,
        title=title
    )
