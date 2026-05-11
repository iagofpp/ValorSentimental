"""
Motor de recomendaciones de peliculas basado en el estado emocional del usuario y su historial de visualizacion.
Combina calidad global (suavizado bayesiano), similitud de generos y preferencias personales.
Adapta la estrategia segun el estado emocional usando el patron Strategy con EstrategiaFactory.
"""

import csv

from config import ROOT_DIR
from dao.historial_dao import HistorialDAO
from modelos import ContextoEmocional
from services.estrategias_recomendacion import EstrategiaFactory
from services.calculos import construir_perfil_usuario, recomendar_calidad_aleatoria

_historial_dao = HistorialDAO()


def obtener_historial_usuario(user_id: str, limit: int = 200) -> list[dict]:
    entradas = _historial_dao.obtener_por_usuario(user_id, limit=limit)
    return [{"movie_id": h.pelicula_id, "user_rating": h.valoracion} for h in entradas]


# ---------------------------------------------------------------------------
# Carga de datos
# ---------------------------------------------------------------------------

def _cargar_estadisticas_ratings() -> tuple[dict[str, tuple[float, int]], float]:
    ratings_path = ROOT_DIR / "data" / "ml-latest" / "ratings.csv"
    if not ratings_path.exists():
        return {}, 0.0

    movie_sum_count: dict[str, list[float | int]] = {}
    total_sum = 0.0
    total_count = 0

    with open(ratings_path, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            movie_id = str(row.get("movieId", "")).strip()
            if not movie_id:
                continue
            try:
                rating = float(row.get("rating", 0) or 0)
            except (TypeError, ValueError):
                continue
            if movie_id not in movie_sum_count:
                movie_sum_count[movie_id] = [0.0, 0]
            movie_sum_count[movie_id][0] += rating
            movie_sum_count[movie_id][1] += 1
            total_sum += rating
            total_count += 1

    stats: dict[str, tuple[float, int]] = {
        mid: (s / c, int(c))
        for mid, (s, c) in movie_sum_count.items()
        if c
    }
    global_mean = (total_sum / total_count) if total_count else 0.0
    return stats, global_mean


def _cargar_links() -> dict[str, str]:
    """Returns {movieId: imdbId} from links.csv (tries full dataset first, then small)."""
    candidates = [
        ROOT_DIR / "data" / "ml-latest" / "links.csv",
        ROOT_DIR / "notebooks" / "data" / "raw" / "ml-latest-small" / "links.csv",
    ]
    for path in candidates:
        if path.exists():
            with open(path, "r", encoding="utf-8", newline="") as f:
                return {
                    str(row.get("movieId", "")).strip(): str(row.get("imdbId", "")).strip()
                    for row in csv.DictReader(f)
                    if str(row.get("imdbId", "")).strip()
                }
    return {}


def cargar_dataset_movies() -> tuple[list[dict], float]:
    rating_stats, global_mean = _cargar_estadisticas_ratings()
    links = _cargar_links()
    path = ROOT_DIR / "data" / "ml-latest" / "movies.csv"

    if path.exists():
        with open(path, "r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))

        for row in rows:
            movie_id = str(row.get("movieId", "")).strip()
            mean, count = rating_stats.get(movie_id, (0.0, 0))
            row["rating_count"] = int(count)
            row["rating_mean"] = float(mean)
            row["imdb_id"] = links.get(movie_id, "")

        return rows, global_mean

    fallback_path = ROOT_DIR / "data" / "procesado" / "peliculas_100_emociones.csv"
    if fallback_path.exists():
        with open(fallback_path, "r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        for row in rows:
            movie_id = str(row.get("movieId", "")).strip()
            row["imdb_id"] = links.get(movie_id, "")
        total_w = sum(float(r.get("rating_mean", 0) or 0) * int(r.get("rating_count", 0) or 0) for r in rows)
        total_n = sum(int(r.get("rating_count", 0) or 0) for r in rows)
        fallback_mean = (total_w / total_n) if total_n else 3.5
        return rows, fallback_mean

    return [], global_mean


# ---------------------------------------------------------------------------
# Punto de entrada principal
# ---------------------------------------------------------------------------

def recomendar_peliculas(
    contexto: ContextoEmocional,
    user_id: str,
    limit: int,
    movies_df: list[dict],
    media_global_ratings: float,
    estrategia_recomendacion: str,
    debug_context: dict | None = None,
) -> list[dict]:
    if not movies_df:
        return []

    history_rows = obtener_historial_usuario(user_id) if user_id else []
    perfil = construir_perfil_usuario(movies_df, history_rows)

    peliculas_no_vistas = [r for r in movies_df if str(r.get("movieId", "")).strip() not in perfil.peliculas_vistas]
    peliculas_candidatas = peliculas_no_vistas if peliculas_no_vistas else movies_df

    if not peliculas_candidatas:
        return []

    if not perfil.tiene_historial:
        return recomendar_calidad_aleatoria(peliculas_candidatas, media_global_ratings, limit)

    try:
        estrategia = EstrategiaFactory.crear(estrategia_recomendacion)
    except ValueError:
        return recomendar_calidad_aleatoria(peliculas_candidatas, media_global_ratings, limit)

    return estrategia.recomendar(peliculas_candidatas, perfil, media_global_ratings, limit, contexto, debug_context)
