"""Pruebas del servidor local: partida procesada, modo en vivo y fair play."""
import time

import chess
import chess.pgn
import io
import pytest

import server
from watch import TCN


def tcn_moves(ucis):
    return "".join(TCN[chess.parse_square(u[:2])] + TCN[chess.parse_square(u[2:4])] for u in ucis)


@pytest.fixture(autouse=True)
def estado_limpio():
    with server.lock:
        server.state.update({"live": None, "latest": None, "recent": [], "status": "ok"})
        server.games_cache.clear()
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


def archivo(result_blancas, result_negras, yo_con_negras=False, gid="987654321"):
    yo = {"username": "TheZackES", "rating": 1400}
    rival = {"username": "Rival", "rating": 1500}
    blancas, negras = (rival, yo) if yo_con_negras else (yo, rival)
    return {
        "url": f"https://www.chess.com/game/live/{gid}",
        "white": {**blancas, "result": result_blancas},
        "black": {**negras, "result": result_negras},
        "time_class": "blitz",
        "end_time": 1765000000,
    }


@pytest.mark.parametrize("blancas, negras, con_negras, outcome, pgn", [
    ("win", "checkmated", False, "ganaste", "1-0"),
    ("win", "resigned", True, "perdiste", "1-0"),
    ("timeout", "win", True, "ganaste", "0-1"),
    ("agreed", "agreed", False, "tablas", "1/2-1/2"),
    ("timevsinsufficient", "timevsinsufficient", True, "tablas", "1/2-1/2"),
])
def test_resumen_del_archivo(blancas, negras, con_negras, outcome, pgn):
    x = server.summarize_archive_game(archivo(blancas, negras, con_negras), "thezackes")
    assert x["id"] == "987654321"
    assert x["rival"] == "Rival" and x["rivalRating"] == 1500
    assert x["color"] == ("negras" if con_negras else "blancas")
    assert x["outcome"] == outcome
    assert x["pgnResult"] == pgn


def test_resumen_sin_id_se_descarta():
    g = archivo("win", "resigned")
    g["url"] = "https://www.chess.com/game/live/abc"
    assert server.summarize_archive_game(g, "thezackes") is None


def test_lista_de_partidas(client):
    resumen = server.summarize_archive_game(archivo("win", "resigned"), "thezackes")
    with server.lock:
        server.state["recent"] = [resumen]
    assert client.get("/api/games").get_json() == {"games": [resumen]}


def test_partida_por_id_se_descarga_una_vez(client, monkeypatch):
    llamadas = []
    monkeypatch.setattr(server, "fetch_callback", lambda gid: llamadas.append(gid) or callback())
    for _ in range(2):
        r = client.get("/api/game/123456789")
        assert r.status_code == 200
        assert r.get_json()["sans"] == ["e4", "e5", "Nf3", "Nc6"]
    assert llamadas == ["123456789"]


def test_partida_que_no_existe_da_404(client, monkeypatch):
    monkeypatch.setattr(server, "fetch_callback", lambda gid: None)
    assert client.get("/api/game/123456789").status_code == 404
    assert client.get("/api/game/123456789/pgn").status_code == 404


def test_id_raro_da_400_sin_ir_a_chess_com(client, monkeypatch):
    monkeypatch.setattr(server, "fetch_callback", lambda gid: pytest.fail("no debió consultar"))
    for malo in ["abc", "12", "123456789012345678", "1234567..%2F"]:
        assert client.get(f"/api/game/{malo}").status_code in (400, 404)
    assert client.get("/api/game/abc/pgn").status_code == 400


def test_chess_com_caido_da_502(client, monkeypatch):
    def falla(gid):
        raise server.requests.ConnectionError("sin red")
    monkeypatch.setattr(server, "fetch_callback", falla)
    assert client.get("/api/game/123456789").status_code == 502


def test_pgn_descargable_y_valido(client, monkeypatch):
    monkeypatch.setattr(server, "fetch_callback", lambda gid: callback())
    with server.lock:
        server.state["recent"] = [{**server.summarize_archive_game(
            archivo("win", "resigned", gid="123456789"), "thezackes")}]
    r = client.get("/api/game/123456789/pgn")
    assert r.status_code == 200
    assert "zackwatch-123456789.pgn" in r.headers["Content-Disposition"]
    juego = chess.pgn.read_game(io.StringIO(r.get_data(as_text=True)))
    assert juego.headers["White"] == "TheZackES"
    assert juego.headers["Black"] == "Rival"
    assert juego.headers["Result"] == "1-0"
    assert juego.headers["WhiteElo"] == "1400"
    assert juego.headers["Link"].endswith("/123456789")
    assert [m.uci() for m in juego.mainline_moves()] == ["e2e4", "e7e5", "g1f3", "b8c6"]


def test_pgn_sin_resumen_usa_resultado_del_tablero():
    g = server.process_game("123456789", callback())
    texto = server.build_pgn(g)
    assert '[Result "*"]' in texto
    mate = {**g, "sans": ["f3", "e5", "g4", "Qh4#"]}
    assert '[Result "0-1"]' in server.build_pgn(mate)
