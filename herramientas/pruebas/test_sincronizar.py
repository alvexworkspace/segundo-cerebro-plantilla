"""Pruebas de sincronizar: .claude/skills queda igual a .agents/skills sin perder nada."""
import os
import shutil
import stat
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "herramientas"))

import sincronizar  # noqa: E402


def crear(raiz, ruta, texto, mtime=None):
    p = raiz / ruta
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(texto.encode("utf-8"))  # sin traducir saltos de linea
    if mtime is not None:
        os.utime(p, (mtime, mtime))
    return p


def leer(raiz, ruta):
    return (raiz / ruta).read_text(encoding="utf-8")


def sincronizado(tmp_path, texto="uno"):
    crear(tmp_path, ".agents/skills/dia/SKILL.md", texto)
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert ok, mensaje


def test_copia_las_habilidades(tmp_path):
    crear(tmp_path, ".agents/skills/dia/SKILL.md", "uno")
    crear(tmp_path, ".agents/skills/ui/referencia/a.md", "dos")
    ok, _ = sincronizar.sincronizar(tmp_path)
    assert ok
    assert leer(tmp_path, ".claude/skills/dia/SKILL.md") == "uno"
    assert leer(tmp_path, ".claude/skills/ui/referencia/a.md") == "dos"


def test_actualiza_lo_que_cambio_en_el_original(tmp_path):
    sincronizado(tmp_path, "viejo")
    crear(tmp_path, ".agents/skills/dia/SKILL.md", "nuevo")
    ok, _ = sincronizar.sincronizar(tmp_path)
    assert ok
    assert leer(tmp_path, ".claude/skills/dia/SKILL.md") == "nuevo"


def test_una_correccion_hecha_en_la_copia_no_se_pierde_aunque_toquen_el_original(tmp_path):
    sincronizado(tmp_path, "original")
    crear(tmp_path, ".claude/skills/dia/SKILL.md", "corregida en la copia", mtime=1_000_000)
    crear(tmp_path, ".agents/skills/dia/SKILL.md", "original cambiado despues", mtime=9_000_000)
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert not ok and "dia/SKILL.md" in mensaje.replace("\\", "/")
    assert leer(tmp_path, ".claude/skills/dia/SKILL.md") == "corregida en la copia"


def test_una_correccion_en_la_copia_no_se_pierde_con_fechas_iguales(tmp_path):
    sincronizado(tmp_path, "original")
    crear(tmp_path, ".claude/skills/dia/SKILL.md", "corregida", mtime=5_000_000)
    crear(tmp_path, ".agents/skills/dia/SKILL.md", "otro cambio", mtime=5_000_000)
    ok, _ = sincronizar.sincronizar(tmp_path)
    assert not ok
    assert leer(tmp_path, ".claude/skills/dia/SKILL.md") == "corregida"


def test_copia_editada_con_el_original_igual_tambien_avisa(tmp_path):
    sincronizado(tmp_path, "original")
    crear(tmp_path, ".claude/skills/dia/SKILL.md", "corregida")
    ok, _ = sincronizar.sincronizar(tmp_path)
    assert not ok
    assert leer(tmp_path, ".claude/skills/dia/SKILL.md") == "corregida"


def test_sin_registro_de_la_ultima_copia_una_diferencia_aborta(tmp_path):
    crear(tmp_path, ".agents/skills/dia/SKILL.md", "uno", mtime=2_000_000)
    crear(tmp_path, ".claude/skills/dia/SKILL.md", "viejo", mtime=1_000_000)
    ok, _ = sincronizar.sincronizar(tmp_path)
    assert not ok
    assert leer(tmp_path, ".claude/skills/dia/SKILL.md") == "viejo"


def test_sin_registro_pero_copia_identica_sigue_bien(tmp_path):
    crear(tmp_path, ".agents/skills/dia/SKILL.md", "igual")
    crear(tmp_path, ".claude/skills/dia/SKILL.md", "igual")
    ok, _ = sincronizar.sincronizar(tmp_path)
    assert ok


def test_un_original_borrado_obliga_a_borrar_la_copia_a_mano(tmp_path):
    sincronizado(tmp_path)
    shutil.rmtree(tmp_path / ".agents/skills/dia")
    crear(tmp_path, ".agents/skills/otra/SKILL.md", "dos")
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert not ok and "dia" in mensaje
    assert (tmp_path / ".claude/skills/dia/SKILL.md").exists()


def test_aborta_sin_borrar_si_la_copia_tiene_algo_que_no_esta_en_el_origen(tmp_path):
    crear(tmp_path, ".agents/skills/dia/SKILL.md", "uno")
    crear(tmp_path, ".claude/skills/vieja/SKILL.md", "x")
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert not ok and "vieja" in mensaje
    assert leer(tmp_path, ".claude/skills/vieja/SKILL.md") == "x"
    assert not (tmp_path / ".claude/skills/dia").exists()


def test_aborta_si_el_origen_no_tiene_ninguna_habilidad(tmp_path):
    (tmp_path / ".agents/skills").mkdir(parents=True)
    crear(tmp_path, ".claude/skills/dia/SKILL.md", "uno")
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert not ok and "SKILL.md" in mensaje
    assert leer(tmp_path, ".claude/skills/dia/SKILL.md") == "uno"


def test_sin_original_no_borra_la_copia(tmp_path):
    crear(tmp_path, ".claude/skills/dia/SKILL.md", "uno")
    assert sincronizar.main([str(tmp_path)]) == 1
    assert (tmp_path / ".claude/skills/dia/SKILL.md").exists()


def test_no_toca_el_original(tmp_path):
    sincronizado(tmp_path)
    assert leer(tmp_path, ".agents/skills/dia/SKILL.md") == "uno"


def test_error_de_permisos_deja_todo_como_estaba(tmp_path, monkeypatch):
    sincronizado(tmp_path, "viejo")
    crear(tmp_path, ".agents/skills/dia/SKILL.md", "nuevo")

    def falla(*args, **kwargs):
        raise PermissionError("sin permiso")

    monkeypatch.setattr(sincronizar.shutil, "copytree", falla)
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert not ok and "permiso" in mensaje.lower() and "como estaba" in mensaje
    assert leer(tmp_path, ".claude/skills/dia/SKILL.md") == "viejo"


def parchar_replace(monkeypatch, fallan):
    real = os.replace
    contador = {"n": 0}

    def replace(origen, destino):
        contador["n"] += 1
        if contador["n"] in fallan:
            raise PermissionError("bloqueado")
        return real(origen, destino)

    monkeypatch.setattr(sincronizar.os, "replace", replace)


def test_error_al_cambiar_restaura_la_copia(tmp_path, monkeypatch):
    sincronizado(tmp_path, "viejo")
    crear(tmp_path, ".agents/skills/dia/SKILL.md", "nuevo")
    parchar_replace(monkeypatch, {2})
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert not ok and "como estaba" in mensaje
    assert leer(tmp_path, ".claude/skills/dia/SKILL.md") == "viejo"


def test_si_tampoco_puede_restaurar_no_dice_que_quedo_como_estaba(tmp_path, monkeypatch):
    sincronizado(tmp_path, "viejo")
    crear(tmp_path, ".agents/skills/dia/SKILL.md", "nuevo")
    parchar_replace(monkeypatch, {2, 3})
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert not ok
    assert "como estaba" not in mensaje
    assert "vuelve a correr" in mensaje.lower()


def test_no_deja_carpetas_temporales(tmp_path):
    sincronizado(tmp_path)
    assert sorted(p.name for p in (tmp_path / ".claude").iterdir()) == [".skills-huella.json", "skills"]


def test_archivos_de_solo_lectura_no_dejan_restos(tmp_path):
    p = crear(tmp_path, ".agents/skills/dia/SKILL.md", "uno")
    os.chmod(p, stat.S_IREAD)
    try:
        ok, _ = sincronizar.sincronizar(tmp_path)
        assert ok
        crear(tmp_path, ".agents/skills/otra/SKILL.md", "dos")
        os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
        ok, _ = sincronizar.sincronizar(tmp_path)
        assert ok
    finally:
        for q in tmp_path.rglob("*"):
            if q.is_file():
                os.chmod(q, stat.S_IWRITE | stat.S_IREAD)
    assert sorted(p.name for p in (tmp_path / ".claude").iterdir()) == [".skills-huella.json", "skills"]


def test_archivos_del_sistema_no_frenan_ni_se_copian(tmp_path):
    crear(tmp_path, ".agents/skills/dia/SKILL.md", "uno")
    crear(tmp_path, ".agents/skills/.DS_Store", "basura")
    crear(tmp_path, ".claude/skills/dia/SKILL.md", "uno")
    crear(tmp_path, ".claude/skills/dia/.DS_Store", "basura de la copia")
    crear(tmp_path, ".claude/skills/Thumbs.db", "basura")
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert ok, mensaje
    assert not (tmp_path / ".claude/skills/.DS_Store").exists()


def test_main_ok(tmp_path):
    crear(tmp_path, ".agents/skills/dia/SKILL.md", "uno")
    assert sincronizar.main([str(tmp_path)]) == 0


# CRLF (git con autocrlf) y copia sin huella

def a_crlf(raiz):
    """Simula lo que hace git con autocrlf: todo archivo de texto de las habilidades pasa a CRLF."""
    for q in list((raiz / ".agents").rglob("*")) + list((raiz / ".claude").rglob("*")):
        if q.is_file():
            q.write_bytes(q.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))


MARC = "Hola {{DUENO}}, bienvenido a {{NEGOCIO}}.\nSigue {{DUENO}} en {{NEGOCIO}}.\n"
ARMADO = MARC.replace("{{DUENO}}", "Marta Rojas").replace("{{NEGOCIO}}", "Taller Moto Norte")


def test_crlf_no_rompe_la_huella(tmp_path):
    sincronizado(tmp_path, MARC)
    a_crlf(tmp_path)
    crear(tmp_path, ".agents/skills/dia/SKILL.md", ARMADO.replace("\n", "\r\n"))
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert ok, mensaje
    assert "Marta Rojas" in leer(tmp_path, ".claude/skills/dia/SKILL.md")


def test_crlf_en_la_copia_igual_al_original_no_cuenta_como_edicion(tmp_path):
    sincronizado(tmp_path, "uno\ndos\n")
    a_crlf(tmp_path)
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert ok, mensaje


def test_una_edicion_real_con_crlf_sigue_abortando(tmp_path):
    sincronizado(tmp_path, "uno\ndos\n")
    a_crlf(tmp_path)
    (tmp_path / ".claude/skills/dia/SKILL.md").write_bytes(b"uno\r\ncorregido\r\n")
    ok, _ = sincronizar.sincronizar(tmp_path)
    assert not ok


def test_armar_solo_agents_sin_huella_no_pide_borrar_nada(tmp_path):
    crear(tmp_path, ".agents/skills/dia/SKILL.md", MARC)
    crear(tmp_path, ".claude/skills/dia/SKILL.md", MARC)
    crear(tmp_path, ".agents/skills/dia/SKILL.md", ARMADO)
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert ok, mensaje
    assert leer(tmp_path, ".claude/skills/dia/SKILL.md") == ARMADO


def test_armar_solo_agents_con_huella_corrupta(tmp_path):
    sincronizado(tmp_path, MARC)
    (tmp_path / ".claude" / ".skills-huella.json").write_text("{no es json", encoding="utf-8")
    crear(tmp_path, ".agents/skills/dia/SKILL.md", ARMADO)
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert ok, mensaje


def test_armar_solo_agents_con_huella_de_otro_tipo(tmp_path):
    sincronizado(tmp_path, MARC)
    (tmp_path / ".claude" / ".skills-huella.json").write_text("[1, 2]", encoding="utf-8")
    crear(tmp_path, ".agents/skills/dia/SKILL.md", ARMADO)
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert ok, mensaje


def test_armar_solo_agents_con_crlf_y_sin_huella(tmp_path):
    crear(tmp_path, ".agents/skills/dia/SKILL.md", MARC.replace("\n", "\r\n"))
    crear(tmp_path, ".claude/skills/dia/SKILL.md", MARC.replace("\n", "\r\n"))
    crear(tmp_path, ".agents/skills/dia/SKILL.md", ARMADO)
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert ok, mensaje


def test_marcadores_inconsistentes_no_cuentan_como_armado(tmp_path):
    crear(tmp_path, ".claude/skills/dia/SKILL.md", MARC)
    crear(tmp_path, ".agents/skills/dia/SKILL.md", ARMADO.replace("Sigue Marta Rojas", "Sigue Otra Persona"))
    ok, _ = sincronizar.sincronizar(tmp_path)
    assert not ok
    assert leer(tmp_path, ".claude/skills/dia/SKILL.md") == MARC


def test_armado_mas_otra_edicion_en_la_copia_aborta(tmp_path):
    crear(tmp_path, ".claude/skills/dia/SKILL.md", MARC + "linea que alguien agrego en la copia\n")
    crear(tmp_path, ".agents/skills/dia/SKILL.md", ARMADO)
    ok, _ = sincronizar.sincronizar(tmp_path)
    assert not ok


def test_una_copia_armada_y_un_original_con_marcadores_si_aborta(tmp_path):
    crear(tmp_path, ".claude/skills/dia/SKILL.md", ARMADO)
    crear(tmp_path, ".agents/skills/dia/SKILL.md", MARC)
    ok, _ = sincronizar.sincronizar(tmp_path)
    assert not ok


def test_armar_no_pide_borrar_a_mano(tmp_path):
    crear(tmp_path, ".claude/skills/dia/SKILL.md", MARC)
    crear(tmp_path, ".agents/skills/dia/SKILL.md", ARMADO)
    ok, mensaje = sincronizar.sincronizar(tmp_path)
    assert ok and "borra" not in mensaje.lower()
