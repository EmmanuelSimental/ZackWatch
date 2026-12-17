"""Pruebas del decodificador TCN (el formato de jugadas de chess.com)."""
import chess

from watch import TCN, decode_tcn, game_id_from_arg


def tcn(square: str) -> str:
    """Carácter TCN de una casilla algebraica (a1 = 0 … h8 = 63)."""
    return TCN[chess.parse_square(square)]


def test_jugadas_normales():
    moves = tcn("e2") + tcn("e4") + tcn("e7") + tcn("e5") + tcn("g1") + tcn("f3")
    assert decode_tcn(moves) == ["e2e4", "e7e5", "g1f3"]


def test_cadena_vacia():
    assert decode_tcn("") == []


def test_enroque_es_rey_dos_casillas():
    assert decode_tcn(tcn("e1") + tcn("g1")) == ["e1g1"]
    assert decode_tcn(tcn("e8") + tcn("c8")) == ["e8c8"]


def test_coronacion_de_frente_y_capturando():
    # Códigos 64+: 3 por pieza (q, n, r, b…); dentro del grupo, captura izquierda / de frente / captura derecha
    assert decode_tcn(tcn("e7") + TCN[65]) == ["e7e8q"]
    assert decode_tcn(tcn("e7") + TCN[64]) == ["e7d8q"]
    assert decode_tcn(tcn("e7") + TCN[66]) == ["e7f8q"]
    assert decode_tcn(tcn("e7") + TCN[68]) == ["e7e8n"]
    assert decode_tcn(tcn("d2") + TCN[71]) == ["d2d1r"]   # negras coronan hacia la fila 1
    assert decode_tcn(tcn("d2") + TCN[75]) == ["d2e1b"]


def test_partida_completa_es_legal():
    """Una partida corta (mate del pastor) decodifica en jugadas legales."""
    ucis = ["e2e4", "e7e5", "f1c4", "b8c6", "d1h5", "g8f6", "h5f7"]
    move_list = "".join(tcn(u[:2]) + tcn(u[2:4]) for u in ucis)
    board = chess.Board()
    for u in decode_tcn(move_list):
        board.push_uci(u)
    assert board.is_checkmate()


def test_id_de_partida_desde_url_o_numero():
    assert game_id_from_arg("https://www.chess.com/game/live/186167189226") == "186167189226"
    assert game_id_from_arg("186167189226") == "186167189226"
