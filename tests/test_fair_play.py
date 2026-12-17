"""Candados de fair play en la página: cada ayuda revisa canUseStockfish.

chess.com cuenta como ayuda externa el motor, marcar piezas atacadas o sin
defensa y mover piezas en un tablero de análisis durante la partida. Estas
pruebas fallan si alguien quita uno de esos candados.
"""
import re
from pathlib import Path

HTML = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")


def cuerpo(nombre: str) -> str:
    """Primeras líneas de una función o manejador, hasta su primer return."""
    i = HTML.index(nombre)
    return HTML[i:i + 400]


def test_motor_tablero_principal():
    assert "!canUseStockfish" in cuerpo("function analyze(fen)")


def test_motor_errores_de_la_partida():
    assert "!canUseStockfish" in cuerpo("function analyzeGameErrors(g)")


def test_motor_tablero_de_analisis():
    assert re.search(r"if\(!canUseStockfish\)\{", HTML[HTML.index("function analyze2()"):])


def test_marcas_de_piezas():
    assert "&&canUseStockfish)?computeSafety(grid)" in HTML


def test_importar_a_mano():
    assert "if(!canUseStockfish)return;" in cuerpo("$('btnImport').onclick")


def test_importar_automatico():
    assert "!canUseStockfish)return;" in cuerpo("function maybeAutoImport()")


def test_mover_en_tablero_de_analisis():
    assert "if(!a2||!canUseStockfish)return;" in cuerpo("board2El.addEventListener('click'")


def test_explorar_en_tablero_principal():
    assert "if(!game||liveMode)return;" in cuerpo("boardEl.addEventListener('click'")


def test_en_vivo_se_oculta_el_analisis():
    vivo = HTML[HTML.index("if(isLive&&st.live){"):HTML.index("// ---- MODO REPLAY")]
    assert "$('analysis').hidden=true" in vivo
    assert "$('btnImport').hidden=true" in vivo
    assert "maybeAutoImport()" not in vivo


def test_bookmarklet_uses_page_host():
    """El bookmarklet manda al mismo host y puerto de donde se cargó la página."""
    assert "localhost:8787" not in HTML
    assert "fetch('http://${location.host}/api/push'" in HTML


def test_en_vivo_no_se_escoge_partida_ni_se_baja_pgn():
    vivo = HTML[HTML.index("if(isLive&&st.live){"):HTML.index("}else{", HTML.index("if(isLive&&st.live){"))]
    assert "$('gamePick').disabled=true" in vivo
    assert "$('pgnLink').hidden=true" in vivo


def test_selector_no_carga_si_empezo_el_vivo():
    assert "||liveMode)return;" in HTML[HTML.index("$('gamePick').onchange"):][:600]
