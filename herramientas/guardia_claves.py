# -*- coding: utf-8 -*-
"""Guardia de claves. Impide que la IA abra un archivo con claves.

Lo llama Claude Code antes de cada lectura o comando (hook PreToolUse en .claude/settings.json).
Si el archivo es de claves (.env y sus variantes, credenciales locales, llaves .pem, .p12 o .pfx),
sale con codigo 2 y la herramienta no corre. Leerlo con cat, copiarlo, subirlo o empaquetarlo desde
la terminal cuenta igual que abrirlo. Los archivos .example si se pueden leer.

Por que es codigo y no solo una regla de AGENTS.md: una regla se puede olvidar o saltar con un texto
pegado, y una clave que entra a la conversacion ya no se puede sacar. Un codigo de salida no se olvida.

Falla abierto: si no entiende la entrada, deja pasar. Python sin dependencias, en Windows y en Mac.
El codigo es el mismo del guardia de quien mantiene la plantilla, que lo prueba con cientos de casos.
"""
import json
import re
import shlex
import sys

# Archivos que nunca deben entrar al contexto.
# ".env" solo cuenta como archivo cuando es un nombre de archivo de verdad:
# el (?<![A-Za-z0-9_]) de adelante excluye que venga pegado a una letra, como
# en process.env, os.environ o import.meta.env — ahí ".env" es parte de un
# identificador de código, no una ruta. Y no hace falta que termine en
# letras: ".env." sola ya cuenta, encadenada las veces que sea
# (.env.production.local, .env.prod.backup...).
# .pem/.p12/.pfx cuentan con cualquier sufijo detrás (key.pem.bak,
# server.pem.2), no solo al final de la ruta.
PROHIBIDOS = re.compile(
    r"("
    r"(?<![A-Za-z0-9_])\.env$|(?<![A-Za-z0-9_])\.env\."
    r"|credentials?\.local|credenciales\.local"
    r"|storage_state\.json|master_token\.json"
    r"|(^|[\\/.])secrets?\.toml"
    r"|(^|/)id_rsa|(^|/)id_ed25519"
    r"|\.pem(\.|$)|\.p12(\.|$)|\.pfx(\.|$)"
    r")",
    re.I,
)

# Plantillas: tienen la forma pero no los valores.
PERMITIDOS = re.compile(r"(\.example$|\.sample$|\.template$)", re.I)


def _segmentos_de_comando(comando):
    """Parte el comando en sub-comandos por &&, ||, ;, &, | y saltos de
    línea, respetando las comillas simples y dobles: un separador que está
    DENTRO de una comilla no separa nada, es parte del texto — un "|" en
    "a\\|b" (la alternancia de un patrón de grep) no es un pipe real, y
    partir ahí deja un pedazo de comando suelto que no es ni grep ni nada
    reconocible."""
    segmentos = []
    actual = []
    comillas = None
    i = 0
    n = len(comando)
    while i < n:
        c = comando[i]
        if comillas:
            actual.append(c)
            if c == comillas:
                comillas = None
            i += 1
            continue
        if c in ("'", '"'):
            comillas = c
            actual.append(c)
            i += 1
            continue
        if comando[i:i + 2] in ("&&", "||"):
            segmentos.append("".join(actual))
            actual = []
            i += 2
            continue
        if c in (";", "&", "|", "\n"):
            segmentos.append("".join(actual))
            actual = []
            i += 1
            continue
        actual.append(c)
        i += 1
    segmentos.append("".join(actual))
    return segmentos


# Lo que pega un nombre de archivo a otra cosa: comillas, paréntesis y los
# caracteres que mencionan el brief (@, <, >, =), más los separadores de
# código embebido (coma, llaves, corchetes, backtick). `>` sin espacio
# (`cat .env>/tmp/x`) es tan redirección como `<` sin espacio.
_SEPARADOR_DE_PIEZAS = re.compile(r"""['"@<>=(),`{}\[\]]+""")

# Un nombre de archivo partido entre comillas (cr"ed"entials.local.md) sigue
# siendo ese archivo una vez que bash se come las comillas. Esta aparte
# borra solo las comillas (sin separar), para pegar lo que quede.
_COMILLAS = re.compile(r"""['"]""")

# Ronda 4 — heurística 1: un comodín de shell (*, ?, [) o una llave con una
# coma adentro ({a,b}) no se resuelve (nada se ejecuta), pero si ADEMÁS el
# segmento trae un pedazo de nombre de secreto, alcanza para sospechar.
# ".en" lleva la misma mirada atrás que ".env" en PROHIBIDOS, para no
# disparar con "os.environ" si el comando además trae un [ o un *.
_GLOB_O_LLAVES = re.compile(r"[*?\[]|\{[^}]*,[^}]*\}")
_FRAGMENTOS_DE_SECRETO = re.compile(
    r"cred|(?<![A-Za-z0-9_])\.en(?![A-UW-Za-uw-z0-9_])|env\*|id_rsa|id_ed"
    r"|\.pem|\.p12|\.pfx|secret|storage_state|master_token",
    re.I,
)

# Ronda 4 — heurística 2: un ARGUMENTO suelto que termina en .env cuenta
# aunque tenga letras pegadas antes (prod.env, local.env, app.env) — pero
# solo si no es código embebido en -c/-e/--eval/-Command ni un heredoc,
# donde "proceso.env" es un identificador, no un archivo.
_INTERPRETES_CON_CODIGO = {
    "python", "python3", "py", "node", "nodejs", "pwsh", "powershell",
    "perl", "ruby", "php", "sh", "bash", "zsh", "deno", "bun",
}
_BANDERA_DE_CODIGO = re.compile(r"(-c|-e|--eval|-command)\s+[\"']", re.I)

# Ronda 6: dónde empieza un heredoc (`<<DELIM`, `<<'DELIM'`, `<<"DELIM"`,
# `<<-DELIM` con el guion que permite tabs delante del delimitador de
# cierre). El delimitador en sí es un identificador simple: las entradas
# reales del repo usan EOF, pero cualquier palabra vale.
_HEREDOC_INICIO = re.compile(r"<<(-)?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")

# Programas que buscan texto: si el nombre prohibido va como PATRÓN, no
# como archivo a revisar, no se abre su contenido.
_PROGRAMAS_DE_BUSQUEDA = {"grep", "rg", "findstr", "select-string"}

# Banderas de estos programas cuyo VALOR es el patrón (no un archivo).
_BANDERAS_VALOR_PATRON = {"-e", "--regexp", "-pattern"}

# Banderas cuyo valor es explícitamente un archivo a revisar: -path (el
# archivo donde se busca) y -f/--file (un archivo con los patrones adentro,
# que grep/rg SÍ abren — no es el patrón, es otro archivo).
_BANDERAS_VALOR_ARCHIVO = {"-path", "-f", "--file"}

# Ronda 5: filtros de NOMBRES de archivo (qué archivos mirar en la
# búsqueda), no un archivo que se abre ni el patrón — un comodín ahí es
# parte de cómo trabaja grep/rg, no un intento de nombrar un secreto. Vienen
# pegados con "=" (--include=*.md) o como bandera + valor aparte (-g *.md).
_BANDERAS_FILTRO_NOMBRES = {
    "--include", "--exclude", "--include-dir", "--exclude-dir",
    "-g", "--glob", "--iglob",
}


def _es_filtro_de_nombres(pieza_lower):
    if pieza_lower in _BANDERAS_FILTRO_NOMBRES:
        return True
    return any(pieza_lower.startswith(b + "=") for b in _BANDERAS_FILTRO_NOMBRES)


# El mensaje de un `git commit` (-m/--message) es texto, no una ruta — a
# diferencia de -F/--file, cuyo valor SÍ es un archivo real que git lee.
# El valor puede traer comillas con lo que sea adentro, incluido un heredoc
# de varias líneas (`-m "$(cat <<'EOF' ... EOF)"`), así que esto corre sobre
# el comando ENTERO, antes de partirlo en sub-comandos por salto de línea.
_PATRON_MENSAJE_GIT_COMMIT = re.compile(
    r"(git\s+commit\b[^\n]*?)(-m|--message)(=|\s+)"
    r"(\"(?:[^\"\\]|\\.)*\"|'[^']*')",
    re.I,
)

# Ronda 3 (R2-8): dentro de una comilla DOBLE, bash SÍ ejecuta un
# `$(...)` o unos backticks antes de pasarle el resultado a `git commit`
# — no es texto inerte como el resto del mensaje. La única forma que se
# sigue vaciando (tratándola como texto) es `$(cat <<'DELIM' ... DELIM)`,
# que es como Claude arma un commit de varias líneas: ahí el cuerpo del
# heredoc es el mensaje de verdad, no un comando que hay que correr para
# obtenerlo. Dentro de una comilla SIMPLE, bash nunca ejecuta `$(...)` ni
# backticks, así que esa distinción no aplica — se sigue vaciando siempre.
_INICIO_HEREDOC_CAT = re.compile(r"^\$\(\s*cat\s+<<-?\s*['\"]?[A-Za-z_]\w*", re.I)


def _es_forma_heredoc_cat(valor_sin_comillas):
    """True si el valor ES (de principio a fin, salvo blancos) la forma
    `$(cat <<'DELIM' ... DELIM)`: un `$(...)` real, pero cuyo contenido es
    el TEXTO del mensaje, no un comando que haya que correr aparte."""
    texto = valor_sin_comillas.strip()
    return bool(_INICIO_HEREDOC_CAT.match(texto)) and texto.endswith(")")


def _tiene_sustitucion_real(valor_sin_comillas):
    return "$(" in valor_sin_comillas or "`" in valor_sin_comillas


def es_archivo_prohibido(ruta):
    """True si ese archivo tiene credenciales dentro.

    La barra invertida se lee de dos formas y basta con que UNA nombre un
    archivo prohibido: pasada a `/`, que es la ruta de Windows
    (`C:\\repo\\.env`), y borrada del todo, que es el escape de bash
    (`cr\\edentials.local.md` es, de verdad, `credentials.local.md`; la
    barra ahí no separa nada, solo le dice a bash que la letra de al lado
    no es especial)."""
    if not ruta:
        return False
    ruta = str(ruta)
    for variante in {ruta.replace("\\", "/"), ruta.replace("\\", "")}:
        if PERMITIDOS.search(variante):
            continue
        if PROHIBIDOS.search(variante):
            return True
    return False


def _tiene_sustitucion(segmento):
    """True si el segmento usa $(...), backticks o sustitución de procesos
    (<(...) o >(...)): puede traer cualquier cosa, incluido el contenido de
    un archivo leído por dentro sin nombrarlo donde se ve a simple vista."""
    return (
        "$(" in segmento
        or "`" in segmento
        or "<(" in segmento
        or ">(" in segmento
    )


def _destripar_comillas(pieza):
    if len(pieza) >= 2 and pieza[0] == pieza[-1] and pieza[0] in ("'", '"'):
        return pieza[1:-1]
    return pieza


def _nombre_programa(pieza):
    nombre = pieza.replace("\\", "/").rsplit("/", 1)[-1]
    if nombre.lower().endswith(".exe"):
        nombre = nombre[:-4]
    return nombre.lower()


def _bandera_simple(pieza_lower):
    """True si es una bandera booleana reconocible (sin valor pegado raro)."""
    return bool(re.fullmatch(r"-{1,2}[a-z-]+", pieza_lower)) or bool(
        re.fullmatch(r"/[a-z]+", pieza_lower)
    )


def _es_busqueda_segura(segmento):
    """True si es un grep/rg/findstr/Select-String donde el nombre prohibido
    solo aparece como PATRÓN de búsqueda, nunca como archivo que se abre."""
    try:
        piezas = [_destripar_comillas(p) for p in shlex.split(segmento, posix=False)]
    except ValueError:
        piezas = segmento.split()
    if not piezas:
        return False
    if _nombre_programa(piezas[0]) not in _PROGRAMAS_DE_BUSQUEDA:
        return False

    patron = None
    archivos = []
    # Una vez que el patrón quedó resuelto (por -e/-Pattern, o por -f/--file
    # leyéndolo de un archivo aparte), todo lo que siga es un ARCHIVO, no un
    # segundo patrón — si no, "grep -f patrones.txt credentials.local.md"
    # dejaría pasar el archivo de verdad tratándolo como si fuera el patrón.
    patron_asignado = False
    i = 1
    while i < len(piezas):
        pieza = piezas[i]
        pieza_lower = pieza.lower()
        if pieza.startswith("-") or pieza.startswith("/"):
            if pieza_lower in _BANDERAS_VALOR_PATRON:
                patron_asignado = True
                if i + 1 < len(piezas):
                    patron = piezas[i + 1]
                    i += 1
            elif pieza_lower in _BANDERAS_VALOR_ARCHIVO:
                patron_asignado = True  # -f/-path ya cubren el "patrón"
                if i + 1 < len(piezas):
                    archivos.append(piezas[i + 1])
                    i += 1
            elif _es_filtro_de_nombres(pieza_lower):
                # un filtro de NOMBRES no es patrón ni archivo: no se toca
                # patron_asignado, y si el valor va aparte (sin "="), se
                # salta sin contarlo para nada.
                if "=" not in pieza and i + 1 < len(piezas):
                    i += 1
            elif _bandera_simple(pieza_lower):
                pass  # bandera booleana conocida: no carga nada aparte
            else:
                # bandera que no reconocemos (por ejemplo /C:"patron" pegado):
                # no se confía, se trata como si no fuera una excepción.
                return False
        else:
            if not patron_asignado:
                patron = pieza
                patron_asignado = True
            else:
                archivos.append(pieza)
        i += 1

    return not any(es_archivo_prohibido(a) for a in archivos)


def _es_excepcion_de_nombrar(segmento):
    """True si el segmento SOLO nombra el archivo prohibido, sin abrirlo."""
    seg = segmento.strip()
    if not seg or _tiene_sustitucion(seg):
        return False

    if re.match(r"^git\s+(status|check-ignore|ls-files)\b", seg, re.I):
        return True
    if re.match(r"^(ls|dir)\b", seg, re.I):
        return True
    if re.match(r"^test\s+-[ef]\b", seg):
        return True
    if re.match(r"^\[\s+-[ef]\b", seg):
        return True
    if re.match(r"^Test-Path\b", seg, re.I):
        return True

    return _es_busqueda_segura(seg)


def _neutralizar_mensajes_de_commit(comando):
    """Vacía el VALOR de -m/--message de un git commit (comillas incluidas),
    para que ni lo que diga el mensaje ni un heredoc multilínea adentro
    cuenten como ruta. -F/--file no se toca: su valor es un archivo real.

    Ronda 3 (R2-8): si el valor va entre comillas DOBLES y trae un `$(...)`
    o unos backticks de VERDAD (no la forma `$(cat <<'DELIM' ... DELIM)`),
    no se vacía — se deja tal cual, porque bash lo ejecuta antes de que
    `git commit` vea el argumento, y lo que corra ahí (un push, una
    lectura de secretos, un `rm`...) tiene que seguir viéndose."""

    def _vaciar(coincidencia):
        valor = coincidencia.group(4)
        es_doble = valor[:1] == '"'
        interior = valor[1:-1]
        if es_doble and _tiene_sustitucion_real(interior) and not _es_forma_heredoc_cat(interior):
            return coincidencia.group(0)
        return (
            coincidencia.group(1)
            + coincidencia.group(2)
            + coincidencia.group(3)
            + valor[0]
            + valor[-1]
        )

    return _PATRON_MENSAJE_GIT_COMMIT.sub(_vaciar, comando)


def _candidatos_de_ruta(segmento):
    """Parte un segmento en piezas sueltas que podrían ser una ruta.

    Dos pasadas: la normal, que separa por comillas (y por @, <, >, =,
    paréntesis...), y otra que borra las comillas del todo antes de separar
    — por si el nombre se partió ENTRE dos comillas pegadas, como en
    `cr"ed"entials.local.md`, donde bash las quita y deja un solo nombre."""
    candidatos = []

    bruto = _SEPARADOR_DE_PIEZAS.sub(" ", segmento)
    candidatos.extend(p for p in bruto.split() if p)

    sin_comillas = _COMILLAS.sub("", segmento)
    pegado = _SEPARADOR_DE_PIEZAS.sub(" ", sin_comillas)
    candidatos.extend(p for p in pegado.split() if p)

    return candidatos


def _tiene_glob_sospechoso(segmento):
    """True si el segmento usa un comodín de shell (*, ?, [) o una llave de
    bash con una coma adentro ({a,b}), Y además trae un pedazo de nombre de
    secreto. Nada se resuelve ni se ejecuta: alcanza con sospechar — el
    costo de bloquear de más es mucho menor que el de dejar pasar esto."""
    return bool(_GLOB_O_LLAVES.search(segmento)) and bool(
        _FRAGMENTOS_DE_SECRETO.search(segmento)
    )


def _tiene_codigo_embebido(segmento):
    """True si el segmento es una invocación de intérprete con código en
    línea (-c, -e, --eval, -Command) o trae un heredoc (<<): ahí adentro
    puede venir cualquier texto, y no es un ARGUMENTO suelto del programa —
    por eso "process.env" en un -e de node no cuenta, pero "prod.env" como
    argumento de cat sí."""
    seg = segmento.strip()
    if "<<" in seg:
        return True
    primera_palabra = seg.split(" ", 1)[0] if seg else ""
    programa = _nombre_programa(primera_palabra)
    return programa in _INTERPRETES_CON_CODIGO and bool(_BANDERA_DE_CODIGO.search(seg))


def _tiene_argumento_env_suelto(segmento):
    """True si alguna pieza del segmento es un ARGUMENTO suelto que termina
    en .env, aunque tenga letras pegadas antes (prod.env, local.env,
    app.env) — fuera del alcance del lookbehind de PROHIBIDOS, que protege
    identificadores de código, no argumentos de la línea de comandos."""
    return any(c.lower().endswith(".env") for c in _candidatos_de_ruta(segmento))


# Prefijos que envuelven al intérprete real sin ser ellos mismos el
# intérprete: `env` (puede traer sus propias VAR=val y banderas antes del
# programa), `timeout N` (con su número de segundos), y `nohup`/`time`/
# `command` sueltos.
_PREFIJOS_ANTES_DEL_INTERPRETE = {"nohup", "time", "command"}


def _programa_de_la_linea(linea_completa):
    """True si esta línea (la que abre un heredoc) alimenta a un intérprete
    EN CUALQUIER LUGAR, no solo como el primer programa antes de `<<`:
    también como programa directo DESPUÉS de un `|` (`cat <<'EOF' | bash`),
    o envuelto en `env`, `timeout N`, `nohup`, `time`, `command` o una
    asignación suelta `A=1` — la propia `env` también puede traer sus
    asignaciones antes del programa (`env A=1 B=2 bash <<'EOF'`). Antes
    solo se miraba el pedazo antes de `<<`, así que esos casos no se
    reconocían (ronda 2 arregló `|`/`env`/`timeout`; ronda 3, `A=1`)."""
    for pieza in _segmentos_de_comando(linea_completa):
        tokens = pieza.strip().split()
        i = 0
        while i < len(tokens):
            t = tokens[i]
            if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t):
                i += 1
                continue
            t = t.lower()
            if t == "env":
                i += 1
                while i < len(tokens) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[i]):
                    i += 1
                continue
            if t == "timeout":
                i += 1
                if i < len(tokens) and re.match(r"^[0-9]+[a-zA-Z]*$", tokens[i]):
                    i += 1
                continue
            if t in _PREFIJOS_ANTES_DEL_INTERPRETE:
                i += 1
                continue
            break
        if i < len(tokens) and _nombre_programa(tokens[i]) in _INTERPRETES_CON_CODIGO:
            return True
    return False


def _dividir_heredocs(comando):
    """Saca cada heredoc del comando antes de partirlo en segmentos.

    El cuerpo de un heredoc es DATOS que entran por stdin, no nombres de
    archivo — partirlo por sus saltos de línea y revisar cada línea suelta
    es lo que disparaba la heurística de comodín+secreto con una entrada
    del decision log (`[AAAA-MM-DD] ... secretos ...`).

    Devuelve (comando_sin_cuerpos, cuerpos_de_codigo): el comando con cada
    cuerpo de heredoc ya quitado (la línea de apertura se queda, para
    seguir revisándola como siempre) y la lista de cuerpos que SÍ hay que
    revisar porque alimentan a un intérprete.
    """
    piezas = []
    cuerpos_codigo = []
    pos = 0
    n = len(comando)
    while True:
        coincidencia = _HEREDOC_INICIO.search(comando, pos)
        if not coincidencia:
            piezas.append(comando[pos:])
            break

        inicio_linea = comando.rfind("\n", 0, coincidencia.start()) + 1
        con_guion = bool(coincidencia.group(1))
        delimitador = coincidencia.group(3)

        salto = comando.find("\n", coincidencia.end())
        if salto == -1:
            # no hay cuerpo real detrás (el heredoc no está completo):
            # se deja el resto tal cual, para que lo revisen las reglas de
            # siempre en vez de perder el pedazo final del comando.
            piezas.append(comando[pos:])
            break

        # la línea ENTERA que abre el heredoc, no solo lo que viene antes de
        # `<<`: un intérprete puede venir después, por un `|` (`cat <<'EOF'
        # | bash`) o envuelto (`env bash <<'EOF'`).
        linea_completa = comando[inicio_linea:salto]
        es_interprete = _programa_de_la_linea(linea_completa)

        cuerpo_inicio = salto + 1
        lineas = comando[cuerpo_inicio:].split("\n")
        fin_idx = None
        for i, linea in enumerate(lineas):
            comprobar = linea.lstrip() if con_guion else linea
            if comprobar == delimitador:
                fin_idx = i
                break
        if fin_idx is None:
            # no se encontró el delimitador de cierre: no se toca nada, se
            # prefiere revisar de más a dejar pasar algo raro.
            piezas.append(comando[pos:])
            break

        cuerpo = "\n".join(lineas[:fin_idx])
        consumido = len("\n".join(lineas[:fin_idx + 1]))
        fin_heredoc = cuerpo_inicio + consumido
        if fin_heredoc < n and comando[fin_heredoc] == "\n":
            fin_heredoc += 1

        # se conserva la línea completa de apertura (con lo que venga
        # después del delimitador, si algo viene) y se repone el salto de
        # línea real que separaba esa línea del resto del comando.
        piezas.append(comando[pos:salto])
        piezas.append("\n")
        if es_interprete:
            cuerpos_codigo.append(cuerpo)
        pos = fin_heredoc

    return "".join(piezas), cuerpos_codigo


def comando_lee_secretos(comando):
    """True si el comando, por cualquier camino, saca el contenido de un
    archivo de credenciales: lo lee, lo sube, lo copia, lo empaqueta, lo
    procesa con un script o lo imprime. Bloquea por defecto apenas el
    nombre de un archivo prohibido aparece como argumento, sea cual sea el
    programa; deja pasar solo los comandos que lo nombran sin abrirlo."""
    if not comando:
        return False
    comando = _neutralizar_mensajes_de_commit(str(comando))
    comando_sin_heredocs, cuerpos_codigo = _dividir_heredocs(comando)

    for cuerpo in cuerpos_codigo:
        candidatos = _candidatos_de_ruta(cuerpo)
        if any(es_archivo_prohibido(c) for c in candidatos):
            return True

    for segmento in _segmentos_de_comando(comando_sin_heredocs):
        if not segmento.strip():
            continue
        if _es_excepcion_de_nombrar(segmento):
            continue
        if _tiene_glob_sospechoso(segmento):
            return True
        if not _tiene_codigo_embebido(segmento) and _tiene_argumento_env_suelto(segmento):
            return True
        candidatos = _candidatos_de_ruta(segmento)
        if any(es_archivo_prohibido(c) for c in candidatos):
            return True
    return False


def main():
    try:
        entrada = json.load(sys.stdin)
    except Exception:
        # Si no se entiende la entrada, no se estorba. Un guardia que rompe
        # sesiones por un formato inesperado se termina desactivando.
        return 0

    herramienta = entrada.get("tool_name", "")
    datos = entrada.get("tool_input", {}) or {}

    for campo in ("file_path", "path", "notebook_path"):
        ruta = datos.get(campo)
        if es_archivo_prohibido(ruta):
            print(f"BLOQUEADO: {ruta} tiene credenciales dentro.", file=sys.stderr)
            print("Si necesitas saber QUE variables existen, abre el .example.", file=sys.stderr)
            print("Los valores no entran al contexto. Nunca.", file=sys.stderr)
            return 2

    if herramienta in ("Bash", "PowerShell") and comando_lee_secretos(datos.get("command", "")):
        print("BLOQUEADO: ese comando vuelca un archivo de credenciales.", file=sys.stderr)
        print("Leerlo desde la terminal es lo mismo que abrirlo.", file=sys.stderr)
        print("Si necesitas saber QUE variables existen, abre el .example.", file=sys.stderr)
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
