"""Configuración de usuario y puerto (--user/--port y variables de entorno)."""
import pytest

import server


def test_defaults():
    assert server.load_config([], env={}) == ("thezackes", 8787)


def test_env_vars():
    env = {"ZACKWATCH_USER": "OtroUsuario", "ZACKWATCH_PORT": "9000"}
    assert server.load_config([], env=env) == ("otrousuario", 9000)


def test_args_win_over_env():
    env = {"ZACKWATCH_USER": "deentorno", "ZACKWATCH_PORT": "9000"}
    assert server.load_config(["--user", "Arg_User", "--port", "9100"], env=env) == ("arg_user", 9100)


@pytest.mark.parametrize("bad", ["ab", "con espacio", "../etc", "x" * 30])
def test_rejects_bad_usernames(bad):
    with pytest.raises(SystemExit):
        server.load_config(["--user", bad], env={})


def test_rejects_bad_port():
    with pytest.raises(SystemExit):
        server.load_config(["--port", "70000"], env={})
