"""Pruebas del servidor local: partida procesada, modo en vivo y fair play."""
import time

import chess
import pytest

import server
from watch import TCN


def tcn_moves(ucis):
    return "".join(TCN[chess.parse_square(u[:2])] + TCN[chess.parse_square(u[2:4])] for u in ucis)


@pytest.fixture(autouse=True)
def estado_limpio():
    with server.lock:
        server.state.update({"live": None, "latest": None, "status": "ok"})
    yield


@pytest.fixture
def client():
    server.app.config["TESTING"] = True
    return server.app.test_client()


def callback(white_bottom=True):
    me = {"username": "TheZackES", "rating": 1400, "color": "white" if white_bottom else "black"}
    rival = {"username": "Rival", "rating": 1500, "color": "black" if white_bottom else "white"}
    return {
        "game": {
            "moveList": tcn_moves(["e2e4", "e7e5", "g1f3", "b8c6"]),
            "moveTimestamps": "1800,1800,1790,1780",
            "resultMessage": "TheZackES ganó",
            "isFinished": True,
            "timeControl": "180",
            "endTime": 1765000000,
        },
        "players": {"bottom": me, "top": rival},
    }


def test_process_game_saca_fens_y_jugadas():
    g = server.process_game("123456789", callback())
    assert g["sans"] == ["e4", "e5", "Nf3", "Nc6"]
    assert len(g["fens"]) == 5
    assert g["fens"][0] == chess.STARTING_FEN
    assert g["white"]["name"] == "TheZackES"
    assert g["black"]["name"] == "Rival"
    assert g["clocks"] == [1800, 1800, 1790, 1780]
    assert g["userIsBlack"] is False


def test_process_game_detecta_que_juegas_con_negras():
    g = server.process_game("123456789", callback(white_bottom=False))
    assert g["white"]["name"] == "Rival"
    assert g["userIsBlack"] is True


def test_sin_partida_en_vivo_se_permite_el_motor(client):
    st = client.get("/api/state").get_json()
    assert st["isLive"] is False
    assert st["canUseStockfish"] is True


def test_push_en_vivo_apaga_las_ayudas(client):
    fen = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"
    r = client.post("/api/push", data='{"fen": "%s", "clocks": ["2:59", "3:00"], "playingAs": 1}' % fen,
                    content_type="text/plain")
    assert r.status_code == 200
    assert r.headers["Access-Control-Allow-Origin"] == "*"
    st = client.get("/api/state").get_json()
    assert st["isLive"] is True
    assert st["canUseStockfish"] is False
    assert st["live"]["fen"] == fen
    assert st["live"]["playingAs"] == 1


def test_push_con_fen_invalido_responde_400(client):
    r = client.post("/api/push", data='{"fen": "esto no es un fen"}', content_type="text/plain")
    assert r.status_code == 400
    assert client.get("/api/state").get_json()["isLive"] is False


def test_push_sanea_relojes_y_color(client):
    payload = '{"fen": "%s", "clocks": ["1", "2", "3"], "playingAs": 7}' % chess.STARTING_FEN
    client.post("/api/push", data=payload, content_type="text/plain")
    live = client.get("/api/state").get_json()["live"]
    assert live["clocks"] == ["1", "2"]
    assert live["playingAs"] is None


def test_el_vivo_caduca_a_los_10_segundos(client, monkeypatch):
    client.post("/api/push", data='{"fen": "%s"}' % chess.STARTING_FEN, content_type="text/plain")
    ahora = time.time()
    monkeypatch.setattr(server.time, "time", lambda: ahora + 11)
    st = client.get("/api/state").get_json()
    assert st["isLive"] is False
    assert st["canUseStockfish"] is True


def test_preflight_cors(client):
    r = client.open("/api/push", method="OPTIONS")
    assert r.status_code == 200
    assert r.headers["Access-Control-Allow-Origin"] == "*"
