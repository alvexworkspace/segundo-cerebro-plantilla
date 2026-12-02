#!/usr/bin/env python3
"""Hook Stop de Claude Code. Antes de cerrar pide dos cosas, de a una:

1. Guardar en GitHub lo que la sesion escribio y sigue sin guardar o sin subir. Solo mira los archivos
   que escribio esta sesion (nunca nombra los de otra), solo si la carpeta es un repositorio de git, y
   no guarda ni sube nada por su cuenta: devuelve la lista. Lo ignorado por git (privado/) no cuenta.
2. En una sesion larga, registrar lo concluido.

Sesion larga: 3 archivos o mas escritos dentro del proyecto. Si la sesion ya escribio en un destino del
cerebro (nucleo, memoria, biblioteca, marca/aprobadas.md, marca/guia.md, equipos o una habilidad), no pide
nada. Pide una vez y vuelve a pedir solo tras AVISO_NUEVO_TRAS archivos mas desde el ultimo aviso.
Falla abierto: ante cualquier problema deja cerrar, y si no puede escribir su marca tampoco pide (para no
pedir en bucle). Con stop_hook_active nunca bloquea.
Sale con 2 (y el texto por stderr) solo cuando pide el registro.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile

UMBRAL_DE_SESION = 3
AVISO_NUEVO_TRAS = 10
DESTINOS = ("nucleo/", "memoria/", "biblioteca/", "equipos/", "marca/aprobadas.md", "marca/guia.md",
            ".agents/skills/", ".claude/skills/")
HERRAMIENTAS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}

TEXTO = (
    "Antes de cerrar, repasa esta sesion: concluyo algo que deba quedar escrito?\n"
    "- Un dato del negocio (precio, zona, horario, oferta): al archivo de nucleo/ que le toca.\n"
    "- Como se hace una tarea (el oficio): a la habilidad que la hace.\n"
    "- Algo de la persona (como le gusta que le hablen o decidan): memoria/persona.md.\n"
    "- Un veredicto sobre una pieza visual: una fila nueva en marca/aprobadas.md.\n"
    "- Una decision con su porque: una linea nueva al final de nucleo/decisiones.md.\n"
    "Busca antes si ya existe y reemplaza en vez de agregar (menos en marca/aprobadas.md y nucleo/decisiones.md, "
    "donde solo se agregan lineas nuevas). Escribe solo lo concluido, no lo que quedo abierto. "
    "Si no concluyo nada, cierra sin decir nada."
)


def carpeta_de_marcas():
    return os.path.join(tempfile.gettempdir(), "segundo-cerebro-marcas")


def _marca(transcript_path):
    huella = hashlib.sha1(os.path.abspath(transcript_path).encode("utf-8", errors="replace")).hexdigest()[:24]
    return os.path.join(carpeta_de_marcas(), f"registro-{huella}.txt")


def _leer_marca(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            return int(f.read().strip() or 0)
    except (OSError, ValueError):
        return 0


def archivos_escritos(transcript_path, cwd):
    """Rutas absolutas que la sesion escribio o edito, en orden y sin repetir."""
    vistas = []
    with open(transcript_path, encoding="utf-8", errors="replace") as f:
        for linea in f:
            if '"tool_use"' not in linea:
                continue
            try:
                bloques = json.loads(linea)["message"]["content"]
            except (ValueError, KeyError, TypeError):
                continue
            if not isinstance(bloques, list):
                continue
            for b in bloques:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") in HERRAMIENTAS:
                    datos = b.get("input") or {}
                    ruta = datos.get("file_path") or datos.get("notebook_path")
                    if isinstance(ruta, str) and ruta:
                        absoluta = os.path.normpath(ruta if os.path.isabs(ruta) else os.path.join(cwd, ruta))
                        if absoluta not in vistas:
                            vistas.append(absoluta)
    return vistas


def _relativas_al_proyecto(rutas, proyecto):
    """Rutas relativas con / de lo que esta dentro del proyecto. Lo de afuera no cuenta."""
    base = os.path.normcase(os.path.realpath(proyecto))
    resultado = []
    for r in rutas:
        try:
            rel = os.path.relpath(os.path.normcase(os.path.realpath(r)), base).replace("\\", "/")
        except ValueError:  # otra unidad en Windows
            continue
        if rel != ".." and not rel.startswith("../"):
            resultado.append(rel)
    return resultado


def _git(proyecto, *args):
    """(codigo, salida) de un git local. Nunca lanza y no usa la red."""
    try:
        r = subprocess.run(["git", "--literal-pathspecs", "-c", "core.quotepath=off", "-C", proyecto, *args],
                           capture_output=True, timeout=15)
    except Exception:
        return 1, ""
    return r.returncode, r.stdout.decode("utf-8", errors="replace")


def sin_guardar(entrada):
    """El texto que pide guardar en GitHub lo que la sesion escribio, o None si no hay nada pendiente."""
    ruta = entrada.get("transcript_path")
    if not isinstance(ruta, str) or not ruta:
        return None
    cwd = entrada.get("cwd") or os.getcwd()
    proyecto = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or cwd)
    if not os.path.exists(os.path.join(proyecto, ".git")):
        return None
    relativas = []
    for r in archivos_escritos(ruta, cwd):
        try:
            rel = os.path.relpath(os.path.realpath(r), proyecto).replace("\\", "/")
        except ValueError:  # otra unidad en Windows
            continue
        if rel != ".." and not rel.startswith("../"):
            relativas.append(rel)
    if not relativas:
        return None
    partes = []
    codigo, salida = _git(proyecto, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--", *relativas)
    if codigo == 0:
        entradas, pendientes, i = salida.split("\0"), [], 0
        while i < len(entradas):
            e = entradas[i]
            if len(e) > 3:
                pendientes.append(e[3:])
                if e[0] in "RC" or e[1] in "RC":
                    i += 1  # un renombrado trae el nombre viejo en la entrada siguiente
            i += 1
        if pendientes:
            partes.append("Sin guardar: " + ", ".join(pendientes) + ".")
    codigo, salida = _git(proyecto, "rev-list", "--count", "@{u}..HEAD")
    if codigo == 0 and salida.strip().isdigit() and int(salida.strip()):
        partes.append(f"Cambios guardados sin subir a GitHub: {int(salida.strip())}.")
    if not partes:
        return None
    return ("Antes de cerrar: hay trabajo de esta sesion que no esta en GitHub.\n" + "\n".join(partes) + "\n"
            "Guarda cada archivo por su nombre (git add con cada ruta, nunca git add -A), con un mensaje en "
            "espanol, y subelo. Si no hay repositorio en GitHub o subirlo falla, dilo en una linea y cierra.")


def _escribir_marca(ruta, valor):
    try:
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(str(valor))
        return True
    except OSError:
        return False


def pedir_registro(entrada):
    """El texto que pide registrar, o None si no toca."""
    ruta = entrada.get("transcript_path")
    if not isinstance(ruta, str) or not ruta:
        return None
    cwd = entrada.get("cwd") or os.getcwd()
    proyecto = os.environ.get("CLAUDE_PROJECT_DIR") or cwd
    escritos = _relativas_al_proyecto(archivos_escritos(ruta, cwd), proyecto)
    if len(escritos) < UMBRAL_DE_SESION or any(e.startswith(DESTINOS) for e in escritos):
        return None
    ultimo = _leer_marca(_marca(ruta))
    if ultimo and len(escritos) < ultimo + AVISO_NUEVO_TRAS:
        return None
    if not _escribir_marca(_marca(ruta), len(escritos)):
        return None
    return TEXTO


def main(texto_de_entrada=None):
    try:
        if texto_de_entrada is None:
            texto_de_entrada = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        entrada = json.loads(texto_de_entrada)
        if not isinstance(entrada, dict) or entrada.get("stop_hook_active"):
            return 0
        registro = sin_guardar(entrada) or pedir_registro(entrada)
    except Exception:
        return 0
    if registro:
        print(registro, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
