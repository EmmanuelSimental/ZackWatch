#!/usr/bin/env bash
# Levanta el visor ZackWatch y abre el navegador en http://localhost:$PORT
# Funciona en macOS y Linux. Argumentos extra (p. ej. --user otro) se pasan a server.py.
cd "$(dirname "$0")" || exit 1

PORT="${ZACKWATCH_PORT:-8787}"
URL="http://localhost:$PORT"
LOG="${TMPDIR:-/tmp}/zackwatch.log"

if [ -x .venv/bin/python ]; then
  PY=.venv/bin/python
else
  echo "No encuentro .venv. Créalo con:"
  echo "  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
  exit 1
fi

if curl -s -o /dev/null --max-time 1 "$URL/api/state"; then
  echo "ZackWatch ya está corriendo."
else
  echo "Levantando ZackWatch…"
  ZACKWATCH_PORT="$PORT" nohup "$PY" server.py "$@" >> "$LOG" 2>&1 &
  for _ in $(seq 1 20); do
    curl -s -o /dev/null --max-time 1 "$URL/api/state" && break
    sleep 0.5
  done
fi

if command -v open >/dev/null 2>&1; then
  open "$URL"
elif command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$URL" >/dev/null 2>&1
fi
echo "Visor abierto → $URL (log: $LOG)"
