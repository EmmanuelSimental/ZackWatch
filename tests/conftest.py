"""Pone la raíz del repo en el path para importar server.py y watch.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
