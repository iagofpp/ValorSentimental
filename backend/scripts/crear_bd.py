#!/usr/bin/env python3
"""Crea la base de datos SQLite con todas las tablas e índices del esquema BCNF."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from base_datos import iniciar_historial_usuario
from config import HISTORY_DB_PATH


def main() -> int:
    parser = argparse.ArgumentParser(description="Crea la BD SQLite con el esquema completo.")
    parser.add_argument(
        "--db-path",
        type=Path,
        default=HISTORY_DB_PATH,
        help=f"Ruta de la base de datos (por defecto: {HISTORY_DB_PATH})",
    )
    args = parser.parse_args()

    db_path: Path = args.db_path.resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    iniciar_historial_usuario()

    print(f"BD creada/verificada: {db_path}")
    print("Tablas: Usuarios, Peliculas, Emociones, Historial_Peliculas, Ciclo_Recomendacion")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
