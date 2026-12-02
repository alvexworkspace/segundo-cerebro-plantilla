#!/usr/bin/env python3
"""Copia .agents/skills a .claude/skills. El original es .agents/skills.

Es una copia cuidadosa: arma la nueva en una carpeta temporal y cambia al final. No toca nada si:
- el original no tiene ningun SKILL.md,
- la copia tiene algo que el original no tiene (puede ser trabajo que nadie guardo),
- un archivo de la copia cambio desde la ultima sincronizacion (alguien lo edito ahi).
Lo ultimo se sabe por una huella de lo que se copio la vez anterior, guardada en .claude/.skills-huella.json,
y no por la fecha de los archivos. Los finales de linea de Windows (CRLF) no cuentan como diferencia. Si no hay
huella, cualquier diferencia se trata como una edicion, salvo que la unica diferencia sean los marcadores de
doble llave que arrancar reemplaza por los nombres del negocio.
Ante un error de permisos deja todo como estaba y lo dice con claridad.

Uso: python herramientas/sincronizar.py [carpeta]. Sale con 0 si copio y con 1 si no.
"""
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tempfile
from pathlib import Path

IGNORAR = {".DS_Store", "Thumbs.db", "desktop.ini"}
NOMBRE_HUELLA = ".skills-huella.json"


def _archivos(base):
    return {p.relative_to(base).as_posix(): p for p in base.rglob("*") if p.is_file() and p.name not in IGNORAR}


def _contenido(ruta):
    """Los bytes del archivo con los finales de linea de Windows pasados a los de Mac y Linux, para que el
    mismo texto con CRLF (git con autocrlf) y con LF cuente como igual."""
    return ruta.read_bytes().replace(b"\r\n", b"\n")


def _sha(ruta):
    return hashlib.sha256(_contenido(ruta)).hexdigest()


_MARCADORES = ("{{NEGOCIO}}", "{{DUENO}}")


def _solo_cambian_marcadores(copia, original):
    """True si el original es la copia con cada marcador de doble llave reemplazado por un mismo nombre.

    Es lo que pasa al armar un negocio: arrancar escribe los nombres en .agents/skills y la copia aun trae los
    marcadores. No es una edicion hecha en la copia, y no hay que pedirle a nadie que borre nada."""
    try:
        a = _contenido(copia).decode("utf-8")
        b = _contenido(original).decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    if not any(m in a for m in _MARCADORES):
        return False
    patron, vistos = [], {}
    for trozo in re.split("(" + "|".join(re.escape(m) for m in _MARCADORES) + ")", a):
        if trozo in _MARCADORES:
            if trozo in vistos:
                patron.append(f"(?P={vistos[trozo]})")
            else:
                vistos[trozo] = f"n{len(vistos)}"
                patron.append(f"(?P<{vistos[trozo]}>[^\\n]{{1,100}}?)")
        else:
            patron.append(re.escape(trozo))
    return re.fullmatch("".join(patron), b, re.S) is not None


def _leer_huella(ruta):
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def _problemas(origen, destino, huella):
    """Lo que impide reemplazar la copia, o una lista vacia si se puede."""
    if not destino.exists():
        return []
    problemas = []
    en_origen = _archivos(origen)
    for rel, ruta in sorted(_archivos(destino).items()):
        if rel not in en_origen:
            problemas.append(f"{rel} esta en .claude/skills pero no en .agents/skills")
            continue
        actual = _sha(ruta)
        if actual != _sha(en_origen[rel]) and actual != huella.get(rel) \
                and not _solo_cambian_marcadores(ruta, en_origen[rel]):
            problemas.append(f"{rel} se edito en .claude/skills despues de la ultima copia")
    return problemas


def _borrar(ruta):
    """Borra una carpeta aunque tenga archivos de solo lectura."""
    def reintentar(funcion, camino, *_):
        try:
            os.chmod(camino, stat.S_IWRITE | stat.S_IREAD)
            funcion(camino)
        except OSError:
            pass

    if sys.version_info >= (3, 12):
        shutil.rmtree(ruta, onexc=reintentar)
    else:
        shutil.rmtree(ruta, onerror=reintentar)


def sincronizar(raiz):
    """(ok, mensaje). Si no es ok, no cambio nada, salvo que el mensaje diga otra cosa."""
    raiz = Path(raiz)
    origen = raiz / ".agents" / "skills"
    destino = raiz / ".claude" / "skills"
    ruta_huella = raiz / ".claude" / NOMBRE_HUELLA
    if not origen.is_dir() or not any(origen.rglob("SKILL.md")):
        return False, "En .agents/skills no hay ningun SKILL.md: no se copio nada y la copia queda como estaba."
    temporal = None
    conservar = False
    try:
        problemas = _problemas(origen, destino, _leer_huella(ruta_huella))
        if problemas:
            return False, ("No se copio nada para no perder trabajo. Pasa esto:\n  - " + "\n  - ".join(problemas)
                           + "\nPasa lo bueno a .agents/skills (o borra a mano lo que sobra en las dos carpetas) "
                             "y vuelve a correr.")
        destino.parent.mkdir(parents=True, exist_ok=True)
        temporal = Path(tempfile.mkdtemp(prefix=".skills-nuevo-", dir=destino.parent))
        nuevo, viejo = temporal / "skills", temporal / "viejo"
        shutil.copytree(origen, nuevo, ignore=shutil.ignore_patterns(*IGNORAR))
        huella = {rel: _sha(ruta) for rel, ruta in _archivos(nuevo).items()}
        movido = False
        try:
            if destino.exists():
                os.replace(destino, viejo)
                movido = True
            os.replace(nuevo, destino)
        except OSError as e:
            if movido and not destino.exists():
                try:
                    os.replace(viejo, destino)
                except OSError:
                    conservar = True  # ahi esta la copia anterior: no se borra
                    return False, (f"No se pudo cambiar la copia ({e}) y tampoco restaurar la anterior, que quedo "
                                   f"guardada en {viejo}. Tus habilidades originales estan intactas en "
                                   ".agents/skills. Cierra lo que tenga abiertas las habilidades y vuelve a correr "
                                   "este comando.")
            raise
        ruta_huella.write_text(json.dumps(huella, indent=0, sort_keys=True), encoding="utf-8")
    except PermissionError as e:
        return False, (f"Sin permiso para copiar ({e}). Cierra lo que tenga abiertas las habilidades y vuelve a "
                       "correr. La copia quedo como estaba.")
    except OSError as e:
        return False, f"No se pudo copiar ({e}). La copia quedo como estaba."
    finally:
        if temporal is not None and not conservar:
            _borrar(temporal)
    return True, ".claude/skills quedo igual a .agents/skills."


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    raiz = Path(argv[0]) if argv else Path(__file__).resolve().parent.parent
    ok, mensaje = sincronizar(raiz)
    print(("OK: " if ok else "FALLA: ") + mensaje)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
