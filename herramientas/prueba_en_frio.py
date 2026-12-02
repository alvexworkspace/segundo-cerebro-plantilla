# -*- coding: utf-8 -*-
"""La prueba en frio del cerebro: un modelo chico que no conoce el negocio responde preguntas leyendo solo la carpeta.

Las preguntas y lo que una respuesta buena tiene que traer estan en prueba_en_frio.json, al lado. Una pregunta con
"pendiente": true todavia no es del negocio: se salta y se cuenta aparte.
Se corre cada mes y despues de un cambio grande. La calificacion busca datos clave con expresiones regulares: dice
que falta, no si la respuesta esta bien escrita. Lo que falla se mira a ojo.

Uso:
  python herramientas/prueba_en_frio.py                  corre con Claude Code (modelo haiku) y califica
  python herramientas/prueba_en_frio.py --modelo sonnet  lo mismo con otro modelo
  python herramientas/prueba_en_frio.py --prompt         imprime el encargo, para pegarselo a otro sistema (Codex)
  python herramientas/prueba_en_frio.py --calificar R    califica las respuestas guardadas en el archivo R
  ... --salida R                                         guarda las respuestas del modelo en R

Sale con 0 si todas pasan, 1 si alguna falla y 2 si no se pudo correr.
Ojo: con Claude Code el modelo arranca con CLAUDE.md ya cargado. Un sistema de afuera no: para medirlo se usa
--prompt y --calificar.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
PREGUNTAS = os.path.join(AQUI, "prueba_en_frio.json")

ENCARGO = """Eres un sistema nuevo que no conoce este negocio. Estas en su carpeta. Tu unica fuente es lo que esta \
escrito en ella: no uses nada que ya sepas. Si un dato no lo encuentras en un archivo, di "no lo encontre". \
Empieza por AGENTS.md y INDICE.md de la raiz y navega desde ahi.

Limites: no edites ni crees ningun archivo. No abras archivos de claves (.env y sus variantes) ni nada dentro de \
carpetas privado/. No uses la web.

Responde cada pregunta bajo un titulo con su numero, asi: "## 1", "## 2". En cada una: la respuesta en 1 a 3 \
frases, el archivo de donde la sacaste y, si otra fuente de la carpeta dice algo distinto, cual. Sin introduccion.

{preguntas}"""


def cargar(ruta=PREGUNTAS):
    """Las preguntas que ya son del negocio y cuantas quedan pendientes."""
    with open(ruta, encoding="utf-8") as f:
        todas = json.load(f)["preguntas"]
    listas = [p for p in todas if not p.get("pendiente")]
    return listas, len(todas) - len(listas)


def encargo(preguntas):
    lista = "\n".join(f"{p['id']}. {p['pregunta']}" for p in preguntas)
    return ENCARGO.format(preguntas=lista)


def partir(texto):
    """{numero: respuesta} a partir de los titulos '## N'. Lo que va antes del primer titulo se descarta.

    Solo parte el titulo de dos numerales: un '# 3' o un '### 3' dentro de una respuesta no la corta.
    """
    partes = re.split(r"(?m)^##\s*(\d+)\b[^\n]*\n", texto)
    return {int(partes[i]): partes[i + 1] for i in range(1, len(partes) - 1, 2)}


def sin_tildes(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def calificar(preguntas, texto):
    """Lista de (id, pasa, faltantes). Un grupo de 'debe' se cumple si aparece cualquiera de sus alternativas.

    Se compara sin tildes ni mayusculas, asi que los patrones del json se escriben sin tilde ("envi" atrapa "envia").
    """
    respuestas = partir(texto)
    resultado = []
    for p in preguntas:
        respuesta = sin_tildes(respuestas.get(p["id"], ""))
        faltan = [grupo[0] for grupo in p["debe"]
                  if not any(re.search(alt, respuesta, re.IGNORECASE) for alt in grupo)]
        minimo = p.get("minimo", len(p["debe"]))
        pasa = bool(respuesta.strip()) and len(p["debe"]) - len(faltan) >= minimo
        resultado.append((p["id"], pasa, faltan))
    return resultado


def fuentes_que_faltan(preguntas, raiz=RAIZ):
    return [p["fuente"] for p in preguntas if not os.path.exists(os.path.join(raiz, p["fuente"]))]


def correr(preguntas, modelo):
    claude = shutil.which("claude")
    if not claude:
        raise RuntimeError("no encuentro el comando 'claude'. Usa --prompt y --calificar")
    # El encargo va por la entrada estandar: en Windows `claude` es un .cmd y un argumento con saltos de linea
    # puede llegar cortado en el primero. --strict-mcp-config deja fuera los conectores, que no hacen falta.
    r = subprocess.run([claude, "-p", "--model", modelo, "--tools", "Read,Grep,Glob", "--strict-mcp-config"],
                       input=encargo(preguntas),
                       cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", timeout=1800)
    if r.returncode != 0:
        raise RuntimeError(f"claude salio con {r.returncode}: {(r.stderr or r.stdout).strip()[:400]}")
    return r.stdout


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prompt", action="store_true")
    ap.add_argument("--calificar", metavar="ARCHIVO")
    ap.add_argument("--modelo", default="haiku")
    ap.add_argument("--salida", metavar="ARCHIVO")
    args = ap.parse_args(argv)
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8")

    preguntas, pendientes = cargar()
    if args.prompt:
        print(encargo(preguntas))
        return 0
    faltan = fuentes_que_faltan(preguntas)
    if faltan:
        print("La fuente de una pregunta ya no existe: " + ", ".join(faltan), file=sys.stderr)
        return 2
    try:
        if args.calificar:
            with open(args.calificar, encoding="utf-8") as f:
                texto = f.read()
        else:
            texto = correr(preguntas, args.modelo)
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as e:
        print(f"No se pudo correr la prueba: {e}", file=sys.stderr)
        return 2
    if args.salida:
        with open(args.salida, "w", encoding="utf-8") as f:
            f.write(texto)

    resultado = calificar(preguntas, texto)
    por_id = {p["id"]: p for p in preguntas}
    for numero, pasa, faltan in resultado:
        p = por_id[numero]
        print(f"{'PASA ' if pasa else 'FALLA'} {numero}. {p['pregunta']}")
        if not pasa:
            print(f"      le falto: {', '.join(faltan) or 'la respuesta'}. Fuente: {p['fuente']}")
    buenas = sum(1 for _, pasa, _ in resultado if pasa)
    print(f"Prueba en frio: {buenas} de {len(resultado)}.")
    if pendientes:
        print(f"Informacion: {pendientes} pregunta(s) del negocio por llenar en herramientas/prueba_en_frio.json.")
    return 0 if buenas == len(resultado) else 1


if __name__ == "__main__":
    sys.exit(main())
