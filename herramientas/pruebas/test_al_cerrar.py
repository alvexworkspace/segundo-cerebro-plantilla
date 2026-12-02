"""Pruebas del hook que pide registrar lo concluido al cerrar una sesion larga."""
import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "herramientas"))

import al_cerrar  # noqa: E402


@pytest.fixture(autouse=True)
def entorno(tmp_path, monkeypatch):
    monkeypatch.setattr(al_cerrar, "carpeta_de_marcas", lambda: str(tmp_path / "marcas"))
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)


def transcript(tmp_path, rutas, nombre="sesion.jsonl"):
    lineas = []
    for r in rutas:
        lineas.append(json.dumps({"message": {"content": [
            {"type": "tool_use", "name": "Write", "input": {"file_path": r, "content": "x"}}]}}))
    lineas.append(json.dumps({"message": {"content": [{"type": "text", "text": "hola"}]}}))
    p = tmp_path / nombre
    p.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return str(p)


def entrada(tmp_path, rutas, **extra):
    return {"transcript_path": transcript(tmp_path, rutas), "cwd": str(tmp_path), **extra}


TRES = ["trabajo/a.md", "trabajo/b.md", "trabajo/c.md"]


def test_sesion_corta_no_pide(tmp_path):
    assert al_cerrar.pedir_registro(entrada(tmp_path, TRES[:2])) is None


def test_sesion_larga_pide_con_los_destinos(tmp_path):
    texto = al_cerrar.pedir_registro(entrada(tmp_path, TRES))
    assert texto
    for destino in ("nucleo/", "memoria/", "marca/aprobadas.md", "habilidad"):
        assert destino in texto


def test_el_texto_no_pide_decir_que_no_hubo_nada(tmp_path):
    assert "sin nada que registrar" not in al_cerrar.pedir_registro(entrada(tmp_path, TRES)).lower()


def test_el_texto_no_choca_con_la_regla_de_aprobadas(tmp_path):
    texto = al_cerrar.pedir_registro(entrada(tmp_path, TRES))
    assert "reemplaza en vez de agregar" in texto and "solo se agregan" in texto


def test_pide_solo_una_vez(tmp_path):
    e = entrada(tmp_path, TRES)
    assert al_cerrar.pedir_registro(e)
    assert al_cerrar.pedir_registro(e) is None


def test_vuelve_a_pedir_tras_n_archivos_mas(tmp_path):
    n = al_cerrar.AVISO_NUEVO_TRAS
    assert al_cerrar.pedir_registro(entrada(tmp_path, TRES))
    mas = TRES + [f"trabajo/x{i}.md" for i in range(n - 1)]
    assert al_cerrar.pedir_registro(entrada(tmp_path, mas)) is None
    mas = TRES + [f"trabajo/x{i}.md" for i in range(n)]
    assert al_cerrar.pedir_registro(entrada(tmp_path, mas))
    assert al_cerrar.pedir_registro(entrada(tmp_path, mas)) is None


@pytest.mark.parametrize("destino", [
    "nucleo/oferta-y-precios.md", "memoria/persona.md", "marca/aprobadas.md", "marca/guia.md",
    ".agents/skills/ventas/SKILL.md", "biblioteca/lo-que-funciona.md",
    "equipos/ventas/roles/cotizador.md", "equipos/marketing/contexto.md",
])
def test_si_ya_registro_algo_no_pide(tmp_path, destino):
    assert al_cerrar.pedir_registro(entrada(tmp_path, TRES + [destino])) is None


def test_destino_con_ruta_absoluta_dentro_del_proyecto(tmp_path):
    assert al_cerrar.pedir_registro(entrada(tmp_path, TRES + [str(tmp_path / "nucleo" / "tu.md")])) is None


def test_una_carpeta_del_proyecto_que_se_llama_nucleo_no_confunde(tmp_path):
    raiz = tmp_path / "nucleo" / "mi-proyecto"
    raiz.mkdir(parents=True)
    e = {"transcript_path": transcript(tmp_path, TRES), "cwd": str(raiz)}
    assert al_cerrar.pedir_registro(e)


def test_archivos_fuera_del_proyecto_no_cuentan(tmp_path):
    fuera = [str(tmp_path.parent / f"fuera{i}.md") for i in range(5)]
    assert al_cerrar.pedir_registro(entrada(tmp_path, fuera)) is None


def test_usa_claude_project_dir_si_existe(tmp_path, monkeypatch):
    proyecto = tmp_path / "p"
    proyecto.mkdir()
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proyecto))
    e = {"transcript_path": transcript(tmp_path, [str(proyecto / f"trabajo/{i}.md") for i in range(3)]),
         "cwd": str(proyecto / "trabajo")}
    assert al_cerrar.pedir_registro(e)


def test_si_no_puede_escribir_la_marca_no_pide(tmp_path, monkeypatch):
    bloqueo = tmp_path / "es-un-archivo"
    bloqueo.write_text("x", encoding="utf-8")
    monkeypatch.setattr(al_cerrar, "carpeta_de_marcas", lambda: str(bloqueo / "dentro"))
    assert al_cerrar.pedir_registro(entrada(tmp_path, TRES)) is None


def test_main_bloquea_una_vez_con_2(tmp_path, capsys):
    e = entrada(tmp_path, TRES)
    assert al_cerrar.main(json.dumps(e)) == 2
    assert capsys.readouterr().err.strip()
    assert al_cerrar.main(json.dumps(e)) == 0


def test_stop_hook_active_nunca_bloquea(tmp_path):
    assert al_cerrar.main(json.dumps(entrada(tmp_path, TRES, stop_hook_active=True))) == 0


@pytest.mark.parametrize("basura", ["", "no es json", "[]", "null", '{"transcript_path": 5}',
                                    '{"transcript_path": "/no/existe.jsonl"}'])
def test_falla_abierto(basura):
    assert al_cerrar.main(basura) == 0


def test_lineas_rotas_en_el_transcript_no_rompen(tmp_path):
    e = entrada(tmp_path, TRES)
    with open(e["transcript_path"], "a", encoding="utf-8") as f:
        f.write("{roto\n")
    assert al_cerrar.pedir_registro(e)


# v4: antes de cerrar, lista lo que la sesion escribio y no esta en GitHub

import os  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

con_git = pytest.mark.skipif(shutil.which("git") is None, reason="no hay git en este computador")
QUIEN = {"GIT_AUTHOR_NAME": "Prueba", "GIT_AUTHOR_EMAIL": "prueba@ejemplo.test",
         "GIT_COMMITTER_NAME": "Prueba", "GIT_COMMITTER_EMAIL": "prueba@ejemplo.test"}


def git(carpeta, *args):
    r = subprocess.run(["git", "-C", str(carpeta), *args], capture_output=True, text=True, env={**os.environ, **QUIEN})
    assert r.returncode == 0, r.stderr
    return r.stdout


def repo(tmp_path):
    """Un cerebro con git: un archivo ya guardado y privado/ ignorado."""
    raiz = tmp_path / "cerebro"
    (raiz / "nucleo").mkdir(parents=True)
    (raiz / "nucleo" / "tu.md").write_text("uno\n", encoding="utf-8")
    (raiz / ".gitignore").write_text("trabajo/**/privado/\n", encoding="utf-8")
    git(raiz, "init", "-q", "-b", "main")
    git(raiz, "add", "nucleo/tu.md", ".gitignore")
    git(raiz, "commit", "-q", "-m", "inicio")
    return raiz


def entrada_en(raiz, tmp_path, rutas, **extra):
    return {"transcript_path": transcript(tmp_path, [str(raiz / r) for r in rutas]), "cwd": str(raiz), **extra}


def escribir(raiz, rel, texto="nuevo\n"):
    (raiz / rel).parent.mkdir(parents=True, exist_ok=True)
    (raiz / rel).write_text(texto, encoding="utf-8")


def test_sin_repositorio_no_pide_guardar(tmp_path):
    escribir(tmp_path, "nucleo/tu.md")
    assert al_cerrar.sin_guardar(entrada(tmp_path, ["nucleo/tu.md"])) is None


@con_git
def test_pide_guardar_lo_que_la_sesion_escribio_y_lo_nombra(tmp_path):
    raiz = repo(tmp_path)
    escribir(raiz, "nucleo/tu.md", "dos\n")
    escribir(raiz, "registros/cobros.csv")
    texto = al_cerrar.sin_guardar(entrada_en(raiz, tmp_path, ["nucleo/tu.md", "registros/cobros.csv"]))
    assert "nucleo/tu.md" in texto and "registros/cobros.csv" in texto
    assert "git add -A" in texto and "nunca" in texto


@con_git
def test_no_nombra_lo_que_la_sesion_no_escribio(tmp_path):
    raiz = repo(tmp_path)
    escribir(raiz, "nucleo/tu.md", "dos\n")
    escribir(raiz, "nucleo/voz.md")  # lo dejo otra sesion
    texto = al_cerrar.sin_guardar(entrada_en(raiz, tmp_path, ["nucleo/tu.md"]))
    assert "nucleo/tu.md" in texto and "voz.md" not in texto


@con_git
def test_lo_ya_guardado_y_lo_privado_no_piden_nada(tmp_path):
    raiz = repo(tmp_path)
    escribir(raiz, "nucleo/voz.md")
    git(raiz, "add", "nucleo/voz.md")
    git(raiz, "commit", "-q", "-m", "voz")
    escribir(raiz, "trabajo/ventas/privado/contactos.md")
    e = entrada_en(raiz, tmp_path, ["nucleo/voz.md", "trabajo/ventas/privado/contactos.md"])
    assert al_cerrar.sin_guardar(e) is None


@con_git
def test_lo_escrito_fuera_de_la_carpeta_no_cuenta(tmp_path):
    raiz = repo(tmp_path)
    escribir(tmp_path, "afuera/nota.md")
    assert al_cerrar.sin_guardar(entrada_en(raiz, tmp_path, ["../afuera/nota.md"])) is None


@con_git
def test_avisa_de_lo_guardado_sin_subir(tmp_path):
    raiz = repo(tmp_path)
    remoto = tmp_path / "remoto.git"
    git(tmp_path, "init", "-q", "--bare", str(remoto))
    git(raiz, "remote", "add", "origin", str(remoto))
    git(raiz, "push", "-q", "-u", "origin", "main")
    e = entrada_en(raiz, tmp_path, ["nucleo/tu.md"])
    assert al_cerrar.sin_guardar(e) is None
    escribir(raiz, "nucleo/tu.md", "tres\n")
    git(raiz, "add", "nucleo/tu.md")
    git(raiz, "commit", "-q", "-m", "tres")
    assert "sin subir a GitHub: 1" in al_cerrar.sin_guardar(e)


@con_git
def test_main_frena_una_vez_y_despues_deja_cerrar(tmp_path, capsys):
    raiz = repo(tmp_path)
    escribir(raiz, "nucleo/tu.md", "dos\n")
    e = entrada_en(raiz, tmp_path, ["nucleo/tu.md"])
    assert al_cerrar.main(json.dumps(e)) == 2
    assert "nucleo/tu.md" in capsys.readouterr().err
    assert al_cerrar.main(json.dumps({**e, "stop_hook_active": True})) == 0


@con_git
def test_guardar_va_antes_que_registrar(tmp_path, capsys):
    raiz = repo(tmp_path)
    for rel in TRES:
        escribir(raiz, rel)
    assert al_cerrar.main(json.dumps(entrada_en(raiz, tmp_path, TRES))) == 2
    error = capsys.readouterr().err
    assert "GitHub" in error and "repasa esta sesion" not in error


def test_si_git_falla_deja_cerrar(tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()
    escribir(tmp_path, "nucleo/tu.md")
    monkeypatch.setattr(al_cerrar, "_git", lambda *a: (1, ""))
    assert al_cerrar.sin_guardar(entrada(tmp_path, ["nucleo/tu.md"])) is None


def test_el_texto_de_registro_nombra_las_decisiones(tmp_path):
    assert "nucleo/decisiones.md" in al_cerrar.pedir_registro(entrada(tmp_path, TRES))
