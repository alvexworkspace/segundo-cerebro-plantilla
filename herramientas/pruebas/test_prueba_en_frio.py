"""Pruebas de la prueba en frio: parte, califica, salta lo pendiente y las fuentes existen."""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "herramientas"))

import prueba_en_frio as pf  # noqa: E402


def test_las_preguntas_reales_tienen_fuente_en_la_plantilla():
    preguntas, _ = pf.cargar()
    assert preguntas
    assert pf.fuentes_que_faltan(preguntas, str(RAIZ)) == []


def test_las_pendientes_se_saltan_y_se_cuentan(tmp_path):
    ruta = tmp_path / "p.json"
    ruta.write_text(json.dumps({"preguntas": [
        {"id": 1, "pregunta": "a", "fuente": "x", "debe": [["uno"]]},
        {"id": 2, "pregunta": "PENDIENTE", "fuente": "x", "debe": [["x"]], "pendiente": True},
    ]}), encoding="utf-8")
    preguntas, pendientes = pf.cargar(str(ruta))
    assert [p["id"] for p in preguntas] == [1]
    assert pendientes == 1


def test_partir_ignora_lo_de_antes_y_los_titulos_de_otro_nivel():
    texto = "intro\n## 1\nuno\n### 3\nsigue\n## 2\ndos\n"
    assert pf.partir(texto) == {1: "uno\n### 3\nsigue\n", 2: "dos\n"}


def test_calificar_sin_tildes_y_con_minimo():
    preguntas = [{"id": 1, "pregunta": "q", "fuente": "x", "debe": [["envi"], ["public"], ["gast"]], "minimo": 2}]
    assert pf.calificar(preguntas, "## 1\nNunca envía ni publica.\n")[0][1] is True
    assert pf.calificar(preguntas, "## 1\nNunca envía.\n")[0][1] is False
    assert pf.calificar(preguntas, "")[0][1] is False


def test_el_encargo_lleva_las_preguntas_y_los_limites():
    texto = pf.encargo([{"id": 1, "pregunta": "¿Qué?"}])
    assert "1. ¿Qué?" in texto and "no edites" in texto


def test_una_respuesta_buena_de_la_plantilla_pasa():
    preguntas, _ = pf.cargar()
    buena = "\n".join(f"## {p['id']}\n" + " ".join(g[0] for g in p["debe"]) for p in preguntas)
    assert all(pasa for _, pasa, _ in pf.calificar(preguntas, buena))
