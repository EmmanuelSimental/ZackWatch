# Chess Project

## Visor web local (ZackWatch)

```bash
./levantar.sh                          # macOS o Linux: levanta y abre http://localhost:8787
.venv/bin/python server.py             # o a mano
.venv/bin/python server.py --user otro_usuario --port 9000
```

Por defecto vigila a `thezackes` en el puerto 8787. También puedes usar las
variables `ZACKWATCH_USER` y `ZACKWATCH_PORT`. El bookmarklet manda al mismo
puerto de donde cargaste la página.

- Detecta y carga automáticamente tu última partida de chess.com (y cada nueva
  al terminar), con replay jugada a jugada, relojes y resultado.
- **Tus partidas**: el selector de la página lista tus últimas 20 partidas
  (resultado, rival, color, ritmo y fecha). Escoge una para repasarla con el
  resumen de errores; "La más reciente" vuelve al modo automático. En vivo el
  selector se apaga.
- **Descargar PGN**: baja la partida que estás viendo (`/api/game/<id>/pgn`)
  para abrirla en el análisis de chess.com, Lichess o donde quieras.
- **Modo EN VIVO**: arrastra el botón "🔴 ZackWatch Live" de la página a tu barra
  de marcadores; durante una partida en chess.com haz clic en él y la página
  local muestra tu tablero en tiempo real (el bookmarklet lee el tablero de tu
  propia pestaña y lo envía a `localhost:8787`, porque la API de chess.com no
  publica movimientos de partidas en curso).

## Visor de terminal

Visor en tiempo real de partidas de chess.com desde la terminal, sin necesidad
de la extensión del navegador. Consulta el endpoint público
`https://www.chess.com/callback/live/game/{id}` cada pocos segundos, decodifica
la lista de movimientos (formato TCN) y dibuja el tablero.

## Uso

```bash
.venv/bin/python watch.py <url-o-id-de-partida> [--user <tu_usuario>]
```

- `--user tu_usuario` orienta el tablero desde tu lado (si juegas con negras, lo gira).
- `--interval 2` cambia la frecuencia de consulta en segundos.
- `--once` muestra el estado actual y sale (útil para partidas terminadas).

El visor se refresca solo cuando hay una jugada nueva y termina automáticamente
cuando acaba la partida, mostrando el resultado.

## ¿De dónde saco el ID de la partida?

Cuando estés jugando (o viendo una partida), la URL tiene la forma
`https://www.chess.com/game/live/186167189226` — ese número es el ID.
Puedes pegar la URL completa o solo el número.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Fair play

Mientras el bookmarklet transmite una partida en vivo, la página apaga todas las
ayudas: el motor, las flechas y la barra de evaluación, las marcas de piezas
atacadas o sin defensa, y el tablero de análisis (no se puede importar ni mover
piezas). chess.com cuenta todo eso como ayuda externa. Al terminar la partida
se vuelven a prender solas. `tests/test_fair_play.py` falla si alguien quita uno
de esos candados.

## Pruebas

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest -q
```

GitHub Actions las corre en cada push a `main`.
