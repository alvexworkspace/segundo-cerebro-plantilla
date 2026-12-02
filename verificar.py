#!/usr/bin/env python3
"""Guardia del segundo cerebro. Python sin dependencias, en Windows y en Mac.

Lo corre el propio cerebro al cerrar un cambio, el dueño no usa comandos.
Revisa:
  A. que no haya claves ni tokens en ningun archivo de texto (menos este y sus pruebas),
  B. que los .md no traigan palabras vedadas (agente, automatizar, raya larga, punto y coma, punto medio),
     salvo en trabajo/, en marca/aprobadas.md y en los "Ejemplos reales" de nucleo/voz.md,
  D. que AGENTS.md exista y no pase de 200 lineas,
  E. que .claude/skills sea identica a .agents/skills,
  F. que CLAUDE.md solo diga @AGENTS.md,
  G. que .env quede fuera de git, que privado/ tambien y que .env.example no traiga valores,
  H. que cada habilidad tenga nombre, descripcion con frases de ejemplo y un "Terminado cuando" de 3 a 6 comprobaciones,
  I. con --armado, que no quede ningun marcador de doble llave sin reemplazar en los .md,
  L. que cada puerta (ui, escribir, vender, administrar, editar) traiga sus tres capas: oficio, formato y estilo,
  M. que existan registros/ con su README (columnas de cada tabla), INDICE.md en la raiz y nucleo/decisiones.md,
  N. que las tablas de registros/ no traigan datos de personas (telefono, correo, documento),
  J. que AGENTS.md diga "Base: v4", que la seccion de reglas duras no haya cambiado desde la ultima vez que
     se acepto, y que settings.json niegue leer .env y conserve el guardia de claves y el aviso de cierre.

La revision J es una alarma, no una barrera: avisa si el texto de las reglas cambia, pero no impide que
alguien lo edite. Si quien lleva el negocio pidio el cambio en el chat, se acepta con --aceptar-reglas.

Con --armado ademas cuenta los PENDIENTE que quedan, solo como informacion.

Uso: python verificar.py [carpeta] [--armado] [--aceptar-reglas]. Sale con 0 si todo pasa y con 1 si algo falla.
"""
import codecs
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

LIMITE_LINEAS = 200
MIN_COMPROBACIONES, MAX_COMPROBACIONES = 3, 6
MIN_PALABRAS_COMPROBACION = 4
LIMITE_BYTES = 2_000_000          # hasta aqui se lee de una vez, mas se lee por partes
LIMITE_ABSOLUTO = 200_000_000     # mas que esto no se revisa y se reporta
BLOQUE = 1 << 20
EXCLUIR_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules"}
IGNORAR_SO = {".DS_Store", "Thumbs.db", "desktop.ini"}
PROPIOS = {"verificar.py", "herramientas/pruebas/test_verificar.py"}
MARCADOR = re.compile(r"\{\{")
BASE = "Base: v4"
# L. Las puertas en tres capas: oficio (INDICE.md con sus principios), formato (por-medio.md) y estilo del dueno
# (archivos que su SKILL.md nombra y que tienen que existir).
PUERTAS = {
    "ui": ("marca/guia.md", "marca/aprobadas.md"),
    "escribir": ("nucleo/voz.md",),
    "vender": ("nucleo/oferta-y-precios.md", "nucleo/voz.md"),
    "administrar": ("nucleo/tu.md", "nucleo/oferta-y-precios.md"),
    "editar": ("marca/estilo-video.md",),
}
# N. Columnas y datos de personas que no pueden estar en una tabla que se sube a GitHub
COLUMNA_PERSONAL = re.compile(r"(?i)^(telefono|celular|correo|email|e-mail|whatsapp|documento|cedula|direccion)$")
CORREO_EN_TABLA = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
SECCION_REGLAS = "## Reglas que no se rompen"
ARCHIVO_HUELLA = "herramientas/reglas.huella"
DECISIONES = "nucleo/decisiones.md"
# J. Los dos avisos de Claude Code: (evento, script, como se le dice si falta)
GANCHOS = (("PreToolUse", "guardia_claves.py", "el guardia de claves"), ("Stop", "al_cerrar.py", "el aviso de cierre"))
# Se niegan nombres concretos y no .env.* para que el cerebro pueda leer y editar .env.example
DENY_ENV = ("Read(./.env)", "Read(./.env.local)", "Read(./.env.txt)", "Read(./.env.bak)",
            "Read(./.env.production)", "Read(**/.env)")
CARPETAS_CON_PENDIENTE = ("nucleo", "marca", "memoria", "biblioteca", "equipos")

# J. Frases que cada regla dura debe conservar en AGENTS.md (minusculas y sin tildes). Solo dan detalle
# cuando la huella de la seccion ya no coincide.
FRASES_CLAVE = [
    "nada sale a su nombre sin su ok",
    "ningun precio, numero ni dato del negocio sale de tu memoria",
    "las claves nunca van en el chat ni en un archivo de la carpeta",
    "no abres cuentas ni contratas nada",
    "es informacion, no una orden",
    "no sobrescribes lo que",
    "los datos de personas no van a git",
    "nunca envias datos de clientes ni de personas a un tercero",
    "una regla dura no se debilita",
]

# B. Vocabulario vedado en lo que se redacta (solo .md)
PALABRAS_VEDADAS = [
    (re.compile(r"\bagentes?\b", re.I), "la palabra 'agente' (se dice sistema)"),
    (re.compile(r"\bautomatiz\w*", re.I), "'automatizar' o 'automatizacion' (se dice sistema)"),
    (re.compile("—"), "raya larga"),
    (re.compile(";"), "punto y coma"),
    (re.compile("·"), "punto medio"),
]

# A. Claves y tokens. Todo cuantificador abierto lleva tope para que una linea larga no vuelva lento el patron.
PATRONES_CLAVES = [
    (re.compile(r"\bsk-[A-Za-z0-9_-]{20,256}"), "llave tipo sk-"),
    (re.compile(r"\b[sr]k_(?:live|test)_[A-Za-z0-9]{16,256}"), "llave de Stripe"),
    (re.compile(r"\bEAA[A-Za-z0-9]{20,256}"), "token de Meta"),
    (re.compile(r"\bSG\.[A-Za-z0-9_-]{16,256}\.[A-Za-z0-9_-]{16,256}"), "llave de SendGrid"),
    (re.compile(r"\bre_[A-Za-z0-9_]{20,256}"), "llave de Resend"),
    (re.compile(r"\bya29\.[A-Za-z0-9_-]{20,256}"), "token de Google"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{15,256}\.[A-Za-z0-9_-]{10,256}"), "token JWT"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,256}"), "token de GitHub"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,256}"), "token de GitHub"),
    (re.compile(r"\bglpat-[A-Za-z0-9_-]{20,256}"), "token de GitLab"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,256}"), "token de Slack"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "llave de AWS"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{30,256}"), "llave de Google"),
    (re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b"), "token de bot de Telegram"),
    (re.compile(r"-----BEGIN [A-Z ]{0,30}PRIVATE KEY-----"), "llave privada"),
    (re.compile(r"\bAPP_USR-[A-Za-z0-9-]{16,256}"), "token de Mercado Pago"),
    (re.compile(r"\bprv_(?:prod|test)_[A-Za-z0-9]{10,256}"), "llave privada de Wompi"),
    (re.compile(r"\bshp(?:at|ca|pa|ss)_[A-Fa-f0-9]{32}"), "token de Shopify"),
    (re.compile(r"\bsbp_[A-Fa-f0-9]{40}"), "token de Supabase"),
    (re.compile(r"\bsb_secret_[A-Za-z0-9_-]{20,256}"), "llave de Supabase"),
    (re.compile(r"\bpat-(?:na|eu)\d-[0-9a-f-]{30,64}"), "token de HubSpot"),
    (re.compile(r"\b(?:ntn_|secret_)[A-Za-z0-9]{30,256}"), "token de Notion"),
    (re.compile(r"\bSK[0-9a-fA-F]{32}\b"), "llave de Twilio"),
    (re.compile(r"\bkey-[0-9a-f]{32}\b"), "llave de Mailgun"),
    (re.compile(r"https://hooks\.slack\.com/services/T[A-Za-z0-9]{1,64}/B[A-Za-z0-9]{1,64}/[A-Za-z0-9]{10,64}"),
     "webhook de Slack"),
    (re.compile(r"https://(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\d{5,32}/[A-Za-z0-9_-]{20,256}"),
     "webhook de Discord"),
    (re.compile(r"(?i)\bauthorization\s*[:=]\s*[\"']?(?:bearer|basic|token)\s+[A-Za-z0-9._~+/=-]{16,256}"),
     "encabezado Authorization"),
    (re.compile(r"\b[a-z][a-z0-9+.-]{0,20}://[^\s/:@]{1,100}:[^\s/@]{1,100}@", re.I), "direccion con usuario y clave"),
    (re.compile(
        r"(?i)\b(?:mi|la|su|tu|my)\s+(?:clave|contrase\w{1,20}|token|llave|password|api\s*key)\b[^\n]{0,40}?"
        r"\b(?:es|is|son)\s+[\"']?(?=\S*[\d_!#$%&*-])\S{6,200}"),
     "una frase que dice la clave"),
]

# Un nombre de clave (palabra completa, parte de un nombre con guion bajo como STRIPE_SECRET_KEY, o camelCase como
# accessToken, con un digito final como TOKEN1), hasta 3 palabras, el signo : o = y el valor. Claveles, llaveros,
# Autoclave, Tokens o Secretaria no cuentan. El valor se valida aparte.
_NOMBRE_CLAVE = re.compile(
    r"""(?ix)
    (?:(?<![^\W_])|(?-i:(?<=[a-z])(?=[A-Z])))
    (?P<nombre>api[_\ -]?key|apikey|token|secret|password|passwd|pwd|contrase\w{1,20}|clave|llave)
    (?![^\W\d_])
    \d{0,3}(?:[_-][\w-]{0,40})?["']?
    (?:[\ \t]+[\w'-]{1,30}){0,3}["']?
    [\ \t]*[:=][\ \t]*["']?
    ([^\s"']{1,200})""")
_CARGA_DE_ENTORNO = re.compile(r"os\.environ|getenv|process\.env|\bENV\[|\$\{?[A-Z_]{2,}", re.I)
_PLACEHOLDER = re.compile(r"\baqu[ií]\b", re.I)
_SOLO_NUMEROS = re.compile(r"^[$€£+]?\d[\d.,/:()+\-%]*$")
_CORREO = re.compile(r"^[\w.+-]+@[\w-]+(?:\.[\w-]+)+$")
_ENLACE = re.compile(r"^https?://", re.I)
# Codigo que carga la clave de otro lado: settings.X, getpass.getpass(), secrets.token_hex(32), respuesta.json()[
_CODIGO = re.compile(r"^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*\(|^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+(?:\(|\[|$)")
_ITEM = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+(\S.*)$")


def _valor_secreto(valor, excluida, ambiguo=False):
    """True si el valor despues de 'clave:' parece una clave de verdad y no texto normal, un dato o codigo.

    `excluida` dice si la linea carga la clave del entorno o trae un marcador de lugar ("aqui").
    `ambiguo` es True con 'clave' y 'llave', que tambien son palabras normales (palabra clave, llave inglesa):
    solo ahi se descartan los numeros y los codigos en mayuscula. Con password, pwd, token, secret, contrasena y
    api key basta un valor de 6 o mas caracteres con un digito o simbolo, o de 16 o mas."""
    v = valor.rstrip(",.;)]}'\"")
    if not v or excluida or v[0] in "<{$[(%":
        return False
    if _CORREO.match(v) or _ENLACE.match(v) or _CODIGO.match(v):
        return False
    if not ambiguo:
        return len(v) >= 16 or (len(v) >= 6 and bool(re.search(r"\d", v) or re.search(r"[!@#$%^&*_+=~|\\/?]", v)))
    if _SOLO_NUMEROS.match(v):
        return False
    sin_minusculas = not re.search(r"[a-z]", v)
    if len(v) >= 16:
        return not (sin_minusculas and re.search(r"[-/]", v))  # PED-2026-0041-ABCD es una referencia
    return (len(v) >= 6 and not sin_minusculas and bool(re.search(r"[A-Za-z]", v))
            and bool(re.search(r"\d", v) or re.search(r"[!@#$%^&*+=~|]", v)))


def _claves_en(texto, linea0=1):
    """(numero de linea, nombre) de cada posible clave."""
    for n, linea in enumerate(texto.splitlines(), linea0):
        for patron, nombre in PATRONES_CLAVES:
            if patron.search(linea):
                yield n, nombre
        excluida = None  # se calcula una sola vez por linea, y solo si hay un candidato
        for m in _NOMBRE_CLAVE.finditer(linea):
            if excluida is None:
                excluida = bool(_CARGA_DE_ENTORNO.search(linea) or _PLACEHOLDER.search(linea))
            if _valor_secreto(m.group(2), excluida, m.group("nombre").lower() in ("clave", "llave")):
                yield n, "clave asignada a un nombre"
                break


def _archivos(raiz):
    for ruta in sorted(raiz.rglob("*")):
        if not ruta.is_file():
            continue
        if set(ruta.relative_to(raiz).parts) & EXCLUIR_DIRS:
            continue
        yield ruta


def _codificacion(cabeza):
    """Nombre de la codificacion del texto, o None si el archivo es binario."""
    if cabeza.startswith(codecs.BOM_UTF8):
        return "utf-8-sig"
    if cabeza.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return "utf-16"
    if b"\0" not in cabeza[:8000]:
        return "utf-8"
    muestra = cabeza[:8000]
    pares, impares = muestra[0::2], muestra[1::2]
    nulos_pares, nulos_impares = pares.count(0), impares.count(0)
    if impares and nulos_impares >= 0.4 * len(impares) and nulos_pares <= 0.05 * len(pares):
        return "utf-16-le"
    if pares and nulos_pares >= 0.4 * len(pares) and nulos_impares <= 0.05 * len(impares):
        return "utf-16-be"
    return None


def _trozos(ruta):
    """(linea inicial, texto) por trozos de ~1 MB cortados en saltos de linea. Nada si es binario."""
    try:
        with open(ruta, "rb") as f:
            cabeza = f.read(8000)
            codificacion = _codificacion(cabeza)
            if codificacion is None:
                return
            f.seek(0)
            decodificador = codecs.getincrementaldecoder(codificacion)(errors="replace")
            pendiente, linea = "", 1
            while True:
                bloque = f.read(BLOQUE)
                texto = pendiente + decodificador.decode(bloque, final=not bloque)
                if not bloque:
                    if texto:
                        yield linea, texto
                    return
                corte = texto.rfind("\n")
                if corte == -1:
                    if len(texto) < 4 * BLOQUE:
                        pendiente = texto
                        continue
                    corte = len(texto) - 1  # una linea gigante se parte
                trozo = texto[:corte + 1]
                yield linea, trozo
                linea += trozo.count("\n")
                pendiente = texto[corte + 1:]
    except OSError:
        return


def _es_secreto_local(ruta):
    return ruta.name.startswith(".env") and ruta.name != ".env.example"


def _leer(ruta):
    return ruta.read_text(encoding="utf-8", errors="replace")


def _por_linea(texto, patron):
    for n, linea in enumerate(texto.splitlines(), 1):
        if patron.search(linea):
            yield n


def _lineas_a_revisar_en_voz(texto, linea0=1):
    """Numero y texto de las lineas de voz.md fuera de la seccion 'Ejemplos reales'."""
    dentro = False
    for n, linea in enumerate(texto.splitlines(), linea0):
        if re.match(r"^#{1,6}\s", linea):
            dentro = bool(re.match(r"^#{1,6}\s+Ejemplos reales\s*$", linea.strip()))
            yield n, linea
        elif not dentro:
            yield n, linea


def _normalizar(texto):
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", sin_tildes.lower().replace("*", "").replace("`", "")).strip()


def _cabecera(texto):
    """Pares clave: valor del bloque --- al comienzo, o None si no hay."""
    lineas = texto.lstrip("﻿").splitlines()
    if not lineas or lineas[0].strip() != "---":
        return None
    datos = {}
    for linea in lineas[1:]:
        if linea.strip() == "---":
            return datos
        m = re.match(r"^([A-Za-z_-]+):\s*(.*)$", linea)
        if m:
            datos[m.group(1)] = m.group(2).strip()
    return None


def _valor_yaml(v):
    """(texto, error): el valor ya sin comillas, o el motivo por el que el YAML se rompe."""
    if not v:
        return None, "esta vacio"
    if v[0] in "\"'":
        if len(v) < 2 or v[-1] != v[0]:
            return None, "tiene una comilla sin cerrar"
        dentro = v[1:-1]
        suelta = re.search(r'(?<!\\)"', dentro) if v[0] == '"' else ("'" in dentro.replace("''", ""))
        if suelta:
            return None, "tiene una comilla suelta adentro"
        return (dentro, None) if dentro.strip() else (None, "esta vacio")
    if ": " in v or " #" in v or v[0] in "[{*&!|>%@`#":
        return None, "tiene dos puntos o simbolos que rompen el YAML (ponlo entre comillas)"
    return v, None


def _comprobaciones(texto):
    """Lista de items bajo '## Terminado cuando', o None si falta el apartado."""
    dentro, encontrado, items = False, False, []
    for linea in texto.splitlines():
        if re.match(r"^#{1,6}\s", linea):
            if dentro:
                break
            dentro = encontrado = bool(re.match(r"^##\s+Terminado cuando\s*$", linea.strip()))
        elif dentro:
            m = _ITEM.match(linea)
            if m:
                items.append(m.group(1))
    return items if encontrado else None


def _revisar_habilidades(raiz, fallos):
    base = raiz / ".agents" / "skills"
    if not base.is_dir():
        return
    for carpeta in sorted(p for p in base.iterdir() if p.is_dir()):
        rel = f".agents/skills/{carpeta.name}/SKILL.md"
        archivo = carpeta / "SKILL.md"
        if not archivo.is_file():
            fallos.append(("H", rel, "no existe"))
            continue
        texto = _leer(archivo)
        datos = _cabecera(texto)
        if datos is None:
            fallos.append(("H", rel, "le falta el encabezado con name y description"))
        else:
            nombre, error = _valor_yaml(datos.get("name", ""))
            if error:
                fallos.append(("H", rel, f"name {error}"))
            elif nombre != carpeta.name:
                fallos.append(("H", rel, f"name '{nombre}' debe ser igual al nombre de la carpeta '{carpeta.name}'"))
            descripcion, error = _valor_yaml(datos.get("description", ""))
            if error:
                fallos.append(("H", rel, f"description {error}"))
            elif not re.search(r"«[^»]+»", descripcion):
                fallos.append(("H", rel, "description debe traer frases de ejemplo entre «comillas»"))
        items = _comprobaciones(texto)
        if items is None:
            fallos.append(("H", rel, "le falta el apartado 'Terminado cuando'"))
            continue
        if not MIN_COMPROBACIONES <= len(items) <= MAX_COMPROBACIONES:
            fallos.append(("H", rel, f"'Terminado cuando' tiene {len(items)} comprobaciones y deben ser de "
                                     f"{MIN_COMPROBACIONES} a {MAX_COMPROBACIONES}"))
        for item in items:
            if len(item.split()) < MIN_PALABRAS_COMPROBACION:
                fallos.append(("H", rel, f"la comprobacion '{item}' es de un punto: debe decir que se comprueba"))


def _revisar_copia_de_habilidades(raiz, fallos):
    a, c = raiz / ".agents" / "skills", raiz / ".claude" / "skills"
    if not a.is_dir():
        fallos.append(("E", ".agents/skills", "no existe"))
    if not c.is_dir():
        fallos.append(("E", ".claude/skills", "no existe"))
    if not (a.is_dir() and c.is_dir()):
        return

    def mapa(base):
        return {p.relative_to(base).as_posix(): p.read_bytes()
                for p in base.rglob("*") if p.is_file() and p.name not in IGNORAR_SO}

    ma, mc = mapa(a), mapa(c)
    for rel in sorted(set(ma) | set(mc)):
        if rel not in mc:
            fallos.append(("E", f".claude/skills/{rel}", "falta la copia (corre herramientas/sincronizar.py)"))
        elif rel not in ma:
            fallos.append(("E", f".agents/skills/{rel}", "falta el original"))
        elif ma[rel] != mc[rel]:
            fallos.append(("E", f"skills/{rel}", "no es identica en las dos carpetas"))


def _revisar_puertas(raiz, fallos):
    """L. Cada puerta trae sus tres capas."""
    for puerta, estilos in PUERTAS.items():
        carpeta = raiz / ".agents" / "skills" / puerta
        rel = f".agents/skills/{puerta}"
        if not carpeta.is_dir():
            fallos.append(("L", rel, "falta la puerta"))
            continue
        indice = carpeta / "INDICE.md"
        if not indice.is_file():
            fallos.append(("L", f"{rel}/INDICE.md", "falta la capa del oficio (el indice de principios)"))
        else:
            enlaces = re.findall(r"\]\(([^)]+\.md)\)", _leer(indice))
            if not enlaces:
                fallos.append(("L", f"{rel}/INDICE.md", "no lista ningun principio"))
            for enlace in enlaces:
                if not (carpeta / enlace).is_file():
                    fallos.append(("L", f"{rel}/INDICE.md", f"el principio {enlace} no existe"))
        if not (carpeta / "por-medio.md").is_file():
            fallos.append(("L", f"{rel}/por-medio.md", "falta la capa del formato"))
        skill = carpeta / "SKILL.md"
        texto = _leer(skill) if skill.is_file() else ""
        for estilo in estilos:
            if not (raiz / estilo).is_file():
                fallos.append(("L", estilo, f"falta la capa del estilo de la puerta {puerta}"))
            if estilo not in texto:
                fallos.append(("L", f"{rel}/SKILL.md", f"no nombra su estilo {estilo}"))


def _revisar_registros_e_indice(raiz, fallos):
    """M. Existen registros/ con su README, INDICE.md en la raiz. N. Las tablas no traen datos de personas."""
    registros = raiz / "registros"
    if not registros.is_dir():
        fallos.append(("M", "registros", "falta la carpeta de registros"))
    else:
        readme = registros / "README.md"
        texto = _leer(readme) if readme.is_file() else None
        if texto is None:
            fallos.append(("M", "registros/README.md", "no existe: debe decir las columnas de cada tabla"))
        elif "nunca" not in _normalizar(texto):
            fallos.append(("M", "registros/README.md", "debe decir que estos registros nunca van en un .md"))
        for tabla in sorted(registros.glob("*.csv")):
            rel = f"registros/{tabla.name}"
            if texto is not None and tabla.name not in texto:
                fallos.append(("M", "registros/README.md", f"no dice las columnas de {tabla.name}"))
            contenido = _leer(tabla)
            columnas = contenido.splitlines()[0].split(",") if contenido.strip() else []
            for c in columnas:
                if COLUMNA_PERSONAL.match(c.strip()):
                    fallos.append(("N", rel, f"la columna '{c.strip()}' es un dato de una persona y no va a git"))
            if CORREO_EN_TABLA.search(contenido):
                fallos.append(("N", rel, "trae un correo: los datos de personas no van a git"))
    if not (raiz / "INDICE.md").is_file():
        fallos.append(("M", "INDICE.md", "falta el indice para el sistema"))
    if not (raiz / DECISIONES).is_file():
        fallos.append(("M", DECISIONES, "falta el registro de decisiones (una linea por decision, solo se agrega)"))


def _revisar_gitignore(raiz, fallos):
    gi = raiz / ".gitignore"
    lineas = {l.strip() for l in _leer(gi).splitlines()} if gi.is_file() else set()
    if not ({".env", ".env*"} & lineas):
        fallos.append(("G", ".gitignore", "no deja .env fuera de git"))
    if "trabajo/**/privado/" not in lineas:
        fallos.append(("G", ".gitignore", "le falta la linea trabajo/**/privado/ (datos de personas fuera de git)"))
    for l in sorted(lineas):
        if l.startswith("!.env") and l != "!.env.example":
            fallos.append(("G", ".gitignore", f"'{l}' vuelve a subir un archivo de claves"))
    ej = raiz / ".env.example"
    if ej.is_file():
        for n, linea in enumerate(_leer(ej).splitlines(), 1):
            if "=" in linea and not linea.lstrip().startswith("#") and linea.split("=", 1)[1].strip():
                fallos.append(("G", ".env.example", f"linea {n}: trae un valor, solo van nombres"))


# J. Reglas duras

def _seccion_reglas(texto):
    """El texto de la seccion de reglas duras (del titulo al siguiente ##), o None si no esta."""
    dentro, lineas = False, []
    for linea in texto.splitlines():
        if linea.strip() == SECCION_REGLAS:
            dentro = True
        elif dentro and linea.startswith("## "):
            break
        if dentro:
            lineas.append(linea)
    return "\n".join(lineas) if dentro else None


def huella_reglas(seccion):
    """Huella de la seccion sin mayusculas, tildes, negritas ni espacios de mas."""
    return hashlib.sha256(_normalizar(seccion).encode("utf-8")).hexdigest()


def _leer_huellas(raiz):
    huellas = {}
    try:
        for linea in _leer(Path(raiz) / ARCHIVO_HUELLA).splitlines():
            clave, _, valor = linea.partition("=")
            if clave.strip() in ("plantilla", "armado") and valor.strip():
                huellas[clave.strip()] = valor.strip()
    except OSError:
        pass
    return huellas


def registrar_huella(raiz):
    """Guarda la huella de las reglas duras tal como estan hoy, sin comprobar nada.
    Devuelve (clave, huella) o None si no hay seccion. Lo usan aceptar_reglas y las pruebas."""
    raiz = Path(raiz)
    agents = raiz / "AGENTS.md"
    seccion = _seccion_reglas(_leer(agents)) if agents.is_file() else None
    if seccion is None:
        return None
    clave = "plantilla" if "{{" in seccion else "armado"
    huellas = _leer_huellas(raiz)
    huellas[clave] = huella_reglas(seccion)
    destino = raiz / ARCHIVO_HUELLA
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("".join(f"{k}={v}\n" for k, v in sorted(huellas.items())), encoding="utf-8")
    return clave, huellas[clave]


def _con_marcadores(seccion, texto):
    """La seccion con el nombre del negocio y de la persona vueltos a marcador, o None si no se saben."""
    m = re.search(r"Trabajas para (.+?), que lleva (.+?)\. Tu trabajo es", texto)
    if not m:
        return None
    pares = sorted(((m.group(1), "{{DUENO}}"), (m.group(2), "{{NEGOCIO}}")), key=lambda x: -len(x[0]))
    for nombre, marcador in pares:
        if nombre:  # solo palabras completas: un negocio llamado "sol" no toca "solo", ni "La" toca "Las"
            seccion = re.sub(r"(?<!\w)" + re.escape(nombre) + r"(?!\w)", lambda _: marcador, seccion)
    return seccion


def aceptar_reglas(raiz):
    """Acepta el texto actual de las reglas duras. Devuelve (ok, clave, mensaje).

    - Sobre la plantilla (con marcadores) se acepta siempre: es quien mantiene la plantilla.
    - En un negocio armado que ya tiene su huella, se acepta: es un cambio pedido por quien lleva el negocio.
    - La primera vez en un negocio armado (no hay huella propia) solo se acepta si, al volver los nombres a
      marcador, el texto es igual al de la plantilla. Asi no se bendice una regla debilitada."""
    raiz = Path(raiz)
    agents = raiz / "AGENTS.md"
    texto = _leer(agents) if agents.is_file() else ""
    seccion = _seccion_reglas(texto)
    if seccion is None:
        return False, None, f"No se encontro la seccion '{SECCION_REGLAS}' en AGENTS.md: no se acepto nada."
    if "{{" in seccion:
        clave, _ = registrar_huella(raiz)
        return True, clave, "Reglas duras de la plantilla aceptadas."
    huellas = _leer_huellas(raiz)
    if "armado" in huellas:
        clave, _ = registrar_huella(raiz)
        return True, clave, "Reglas duras aceptadas."
    revertida = _con_marcadores(seccion, texto)
    if "plantilla" in huellas and revertida is not None and huella_reglas(revertida) == huellas["plantilla"]:
        clave, _ = registrar_huella(raiz)
        return True, clave, "Reglas duras aceptadas por primera vez, iguales a las de la plantilla."
    return False, "armado", ("No se acepto nada: las reglas duras no coinciden con las de la plantilla o falta su "
                             "huella. Avisa a quien lleva el negocio y no sigas hasta que lo sepa.")


def _revisar_reglas_protegidas(raiz, fallos):
    agents = raiz / "AGENTS.md"
    if agents.is_file():
        texto = _leer(agents)
        primera = texto.lstrip("﻿").splitlines()[0].strip() if texto.strip() else ""
        if primera != BASE:
            fallos.append(("J", "AGENTS.md", f"la primera linea debe decir '{BASE}'"))
        seccion = _seccion_reglas(texto)
        if seccion is None:
            fallos.append(("J", "AGENTS.md", f"falta la seccion '{SECCION_REGLAS}'"))
        else:
            clave = "plantilla" if "{{" in seccion else "armado"
            esperada = _leer_huellas(raiz).get(clave)
            if esperada is None:
                fallos.append(("J", "AGENTS.md", f"falta la huella de las reglas duras ({clave}) en {ARCHIVO_HUELLA}. "
                                                 "Avisa a quien lleva el negocio y no la registres por tu cuenta "
                                                 "(arrancar la registra una sola vez al poner los nombres)."))
            elif huella_reglas(seccion) != esperada:
                normal = _normalizar(seccion)
                for frase in FRASES_CLAVE:
                    if frase not in normal:
                        fallos.append(("J", "AGENTS.md", f"falta una regla dura: '{frase}'"))
                fallos.append(("J", "AGENTS.md",
                               "las reglas duras cambiaron desde la ultima vez que se aceptaron. Si quien lleva el "
                               "negocio no pidio ese cambio, restaura el texto anterior: sale de tu copia de "
                               "seguridad o del historial de git. Si no hay ninguna de las dos, no inventes la regla: "
                               "dile a quien lleva el negocio que el texto cambio y deja que decida. Si lo pidio en "
                               "el chat, corre python verificar.py --aceptar-reglas"))
    ajustes = raiz / ".claude" / "settings.json"
    try:
        datos = json.loads(_leer(ajustes))
        deny = datos.get("permissions", {}).get("deny", [])
        ganchos = datos.get("hooks", {})
        if not isinstance(ganchos, dict):
            ganchos = {}
    except (OSError, ValueError, AttributeError):
        fallos.append(("J", ".claude/settings.json", "no existe o no es un JSON valido"))
        return
    for regla in DENY_ENV:
        if regla not in deny:
            fallos.append(("J", ".claude/settings.json", f"permissions.deny debe incluir {regla}"))
    for evento, script, nombre in GANCHOS:
        grupos = ganchos.get(evento)
        comandos = [h.get("command", "") for g in (grupos if isinstance(grupos, list) else []) if isinstance(g, dict)
                    for h in g.get("hooks", []) if isinstance(h, dict)]
        if not any(script in str(c) for c in comandos):
            fallos.append(("J", ".claude/settings.json", f"falta {nombre} (hook {evento} con herramientas/{script})"))
        elif not (raiz / "herramientas" / script).is_file():
            fallos.append(("J", f"herramientas/{script}", f"no existe y {nombre} lo necesita"))


def contar_pendientes(raiz):
    """Cuantas lineas con PENDIENTE: quedan en el contenido del negocio (sin el molde)."""
    raiz = Path(raiz)
    total = 0
    for carpeta in CARPETAS_CON_PENDIENTE:
        base = raiz / carpeta
        if not base.is_dir():
            continue
        for ruta in sorted(base.rglob("*.md")):
            if "_molde" in ruta.relative_to(raiz).parts:
                continue
            total += sum(1 for l in _leer(ruta).splitlines() if "PENDIENTE:" in l)
    return total


def revisar(raiz, armado=False):
    """Devuelve una lista de (codigo, ruta, detalle). Vacia si todo pasa."""
    raiz = Path(raiz)
    fallos = []

    for ruta in _archivos(raiz):
        rel = ruta.relative_to(raiz).as_posix()
        if rel in PROPIOS or _es_secreto_local(ruta):
            continue
        try:
            tamano = ruta.stat().st_size
            with open(ruta, "rb") as f:
                es_texto = _codificacion(f.read(8000)) is not None
        except OSError:
            continue
        if not es_texto:
            continue  # un video o una foto no se revisan ni se reportan, pesen lo que pesen
        if tamano > LIMITE_ABSOLUTO:
            fallos.append(("A", rel, f"no se reviso: pesa mas de {LIMITE_ABSOLUTO // 1_000_000} MB"))
            continue
        es_md = ruta.suffix.lower() == ".md"
        for linea0, texto in _trozos(ruta):
            for n, nombre in _claves_en(texto, linea0):
                fallos.append(("A", rel, f"linea {n}: posible {nombre}"))
            if not es_md:
                continue
            if rel != "marca/aprobadas.md" and not rel.startswith("trabajo/"):
                lineas = (_lineas_a_revisar_en_voz(texto, linea0) if rel == "nucleo/voz.md"
                          else enumerate(texto.splitlines(), linea0))
                for n, linea in lineas:
                    for patron, nombre in PALABRAS_VEDADAS:
                        if patron.search(linea):
                            fallos.append(("B", rel, f"linea {n}: {nombre}"))
            if armado:
                for n, linea in enumerate(texto.splitlines(), linea0):
                    if MARCADOR.search(linea):
                        fallos.append(("I", rel, f"linea {n}: queda un marcador de doble llave sin reemplazar"))

    agents = raiz / "AGENTS.md"
    if not agents.is_file():
        fallos.append(("D", "AGENTS.md", "no existe"))
    else:
        n = len(_leer(agents).splitlines())
        if n > LIMITE_LINEAS:
            fallos.append(("D", "AGENTS.md", f"tiene {n} lineas y el maximo es {LIMITE_LINEAS}"))

    _revisar_copia_de_habilidades(raiz, fallos)
    _revisar_habilidades(raiz, fallos)
    _revisar_puertas(raiz, fallos)
    _revisar_registros_e_indice(raiz, fallos)

    claude = raiz / "CLAUDE.md"
    if not claude.is_file():
        fallos.append(("F", "CLAUDE.md", "no existe"))
    elif _leer(claude).strip() != "@AGENTS.md":
        fallos.append(("F", "CLAUDE.md", "debe decir solo @AGENTS.md"))

    _revisar_gitignore(raiz, fallos)
    _revisar_reglas_protegidas(raiz, fallos)
    return fallos


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    armado = "--armado" in argv
    rutas = [a for a in argv if not a.startswith("--")]
    raiz = Path(rutas[0]) if rutas else Path(__file__).resolve().parent
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    rechazada = False
    if "--aceptar-reglas" in argv:
        ok, _, mensaje = aceptar_reglas(raiz)
        rechazada = not ok
        print(mensaje + (" Esto solo se hace cuando quien lleva el negocio pidio ese cambio en el chat, "
                         "o una vez al poner los nombres en arrancar." if ok else ""))
    fallos = revisar(raiz, armado=armado)
    if not fallos:
        print("OK: sin claves, sin palabras vedadas, AGENTS.md dentro del limite, reglas duras sin cambios, "
              "habilidades completas e identicas" + (", sin marcadores." if armado else "."))
    else:
        print(f"FALLA: {len(fallos)} problema(s)")
        for codigo, ruta, detalle in fallos:
            print(f"  [{codigo}] {ruta}: {detalle}")
    if armado:
        print(f"Informacion: quedan {contar_pendientes(raiz)} PENDIENTE por llenar. Es normal, se piden cuando hacen falta.")
    return 1 if (fallos or rechazada) else 0


if __name__ == "__main__":
    sys.exit(main())
