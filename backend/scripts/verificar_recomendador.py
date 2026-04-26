#!/usr/bin/env python3
"""Comprueba de forma automatica que el recomendador se comporta correctamente."""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import sys

CURRENT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = CURRENT_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from config import HISTORY_DB_PATH
from db import iniciar_historial_usuario
from models import ContextoEmocional
from services.recommender_service import cargar_dataset_movies, recomendar_peliculas


TEST_USER = "__test_algo__"
EMPTY_USER = "__test_algo_sin_historial__"


def _genres_of(row: dict) -> set[str]:
    genres = str(row.get("genres", "")).split("|")
    return {g.strip() for g in genres if g.strip() and g.strip() != "(no genres listed)"}


def _limpiar_usuario(conn: sqlite3.Connection, user_id: str) -> None:
    conn.execute("DELETE FROM historial_peliculas WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM eventos_emociones WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM ciclos_recomendaciones WHERE user_id = ?", (user_id,))


def _insertar_historial_sintetico(conn: sqlite3.Connection, movies: list[dict], g1: str, g2: str) -> set[str]:
    favoritas = []
    for row in movies:
        row_genres = _genres_of(row)
        if g1 in row_genres or g2 in row_genres:
            favoritas.append(row)
        if len(favoritas) >= 10:
            break

    if len(favoritas) < 6:
        raise RuntimeError("No hay suficientes peliculas para crear historial sintetico")

    now = datetime.now(timezone.utc)
    watched_ids: set[str] = set()
    for idx, row in enumerate(favoritas):
        movie_id = str(row.get("movieId", "")).strip()
        if not movie_id:
            continue
        watched_ids.add(movie_id)
        viewed_at = (now - timedelta(days=idx + 1)).isoformat()
        conn.execute(
            """
            INSERT INTO historial_peliculas (user_id, movie_id, title, emotion, user_rating, session_text, viewed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                TEST_USER,
                movie_id,
                str(row.get("title", "")),
                "tristeza",
                4.5,
                "historial sintetico",
                viewed_at,
            ),
        )

    return watched_ids


def _seleccionar_generos(movies: list[dict], min_pool: int = 30) -> tuple[str, str]:
    counts: dict[str, int] = {}
    for row in movies:
        for g in _genres_of(row):
            counts[g] = counts.get(g, 0) + 1

    ranked = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    filtered = [g for g, n in ranked if n >= min_pool]
    if len(filtered) < 2:
        raise RuntimeError("No hay suficientes generos con masa critica en el dataset")
    return filtered[0], filtered[1]


def _ratio_inside(recs: list[dict], zona_confort: set[str]) -> float:
    if not recs:
        return 0.0
    inside = 0
    for row in recs:
        if _genres_of(row) & zona_confort:
            inside += 1
    return inside / len(recs)


def main() -> int:
    parser = argparse.ArgumentParser(description="Valida el algoritmo de recomendacion con datos de prueba.")
    parser.add_argument("--limit", type=int, default=5, help="Numero de recomendaciones por escenario")
    parser.add_argument(
        "--db-path",
        type=Path,
        default=HISTORY_DB_PATH,
        help=f"Ruta de base de datos (por defecto: {HISTORY_DB_PATH})",
    )
    args = parser.parse_args()

    iniciar_historial_usuario()
    movies_df, media_global = cargar_dataset_movies()
    if not movies_df:
        print("ERROR: no se pudo cargar movies.csv para validar el recomendador")
        return 1

    db_path = args.db_path.resolve()
    with sqlite3.connect(db_path) as conn:
        _limpiar_usuario(conn, TEST_USER)
        _limpiar_usuario(conn, EMPTY_USER)

        g1, g2 = _seleccionar_generos(movies_df)
        zona_confort = {g1, g2}
        watched_ids = _insertar_historial_sintetico(conn, movies_df, g1, g2)
        conn.commit()

    ctx_pos = ContextoEmocional(emocion_es="alegria", arousal_actual=0.5, valencia_actual=None)
    ctx_neg = ContextoEmocional(emocion_es="tristeza", arousal_actual=0.5, valencia_actual=None)

    recs_empty = recomendar_peliculas(
        contexto=ctx_pos,
        user_id=EMPTY_USER,
        limit=args.limit,
        movies_df=movies_df,
        media_global_ratings=media_global,
        estrategia_recomendacion="v1",
    )
    recs_pos = recomendar_peliculas(
        contexto=ctx_pos,
        user_id=TEST_USER,
        limit=args.limit,
        movies_df=movies_df,
        media_global_ratings=media_global,
        estrategia_recomendacion="v1",
    )
    recs_neg = recomendar_peliculas(
        contexto=ctx_neg,
        user_id=TEST_USER,
        limit=args.limit,
        movies_df=movies_df,
        media_global_ratings=media_global,
        estrategia_recomendacion="v1",
    )

    empty_ok = len(recs_empty) == args.limit
    pos_ok_len = len(recs_pos) == args.limit
    neg_ok_len = len(recs_neg) == args.limit

    pos_inside_ratio = _ratio_inside(recs_pos, zona_confort)
    neg_inside_ratio = _ratio_inside(recs_neg, zona_confort)

    recs_pos_ids = {str(r.get("movieId", "")).strip() for r in recs_pos}
    seen_leak = bool(recs_pos_ids & watched_ids)

    print("=== Verificacion recomendador ===")
    print(f"Dataset cargado: {len(movies_df)} peliculas")
    print(f"Zona de confort sintetica: {sorted(zona_confort)}")
    print(f"Escenario sin historial: {len(recs_empty)} recomendaciones")
    print(f"Escenario positivo (alegria): {len(recs_pos)} recomendaciones")
    print(f"Escenario negativo (tristeza): {len(recs_neg)} recomendaciones")
    print(f"Ratio recomendaciones dentro de zona (positivo): {pos_inside_ratio:.2f}")
    print(f"Ratio recomendaciones dentro de zona (negativo): {neg_inside_ratio:.2f}")
    print(f"Fuga de peliculas ya vistas (positivo): {seen_leak}")

    checks = {
        "sin_historial_limite": empty_ok,
        "positivo_limite": pos_ok_len,
        "negativo_limite": neg_ok_len,
        "positivo_fuera_zona_predomina": pos_inside_ratio <= 0.50,
        "negativo_dentro_zona_predomina": neg_inside_ratio >= 0.50,
        "sin_fuga_vistas_en_positivo": not seen_leak,
    }

    failed = [name for name, ok in checks.items() if not ok]
    exit_code = 0
    if failed:
        print("RESULTADO: FAIL")
        print("Checks fallidos:")
        for name in failed:
            print(f"- {name}")
        exit_code = 1
    else:
        print("RESULTADO: OK")

    # Evita dejar datos sintéticos de test en la base de datos real.
    with sqlite3.connect(db_path) as conn:
        _limpiar_usuario(conn, TEST_USER)
        _limpiar_usuario(conn, EMPTY_USER)
        conn.commit()

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
