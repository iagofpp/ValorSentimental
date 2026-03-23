import csv
import random
from collections import Counter

from config import GLOBAL_PRIOR_COUNT, LIKE_THRESHOLD, POSITIVE_EMOTIONS, ROOT_DIR
from repositories.history_repository import get_user_history_rows


def _cargar_estadisticas_ratings() -> tuple[dict[str, tuple[float, int]], float]:
    # Carga ratings.csv para calcular media y conteo por pelicula,
    # mas la media global del dataset.
    ratings_path = ROOT_DIR / "data" / "ml-latest" / "ratings.csv"
    if not ratings_path.exists():
        return {}, 0.0

    # Diccionario temporal para acumular sumas y conteos de ratings.
    movie_sum_count: dict[str, list[float | int]] = {}
    total_sum = 0.0
    total_count = 0

    with open(ratings_path, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            # Se obtiene movieId y rating por fila; si no son validos se omiten.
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

    stats: dict[str, tuple[float, int]] = {}
    for movie_id, (sum_rating, count_rating) in movie_sum_count.items():
        mean = (sum_rating / count_rating) if count_rating else 0.0
        stats[movie_id] = (mean, int(count_rating))

    global_mean = (total_sum / total_count) if total_count else 0.0
    return stats, global_mean


def cargar_dataset_movies() -> tuple[list[dict], float]:
    # Enriquecemos movies.csv con rating_count y rating_mean de ratings.csv.
    rating_stats, global_mean = _cargar_estadisticas_ratings()
    candidates = [ROOT_DIR / "data" / "ml-latest" / "movies.csv"]

    for path in candidates:
        if path.exists():
            with open(path, "r", encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))

            for row in rows:
                movie_id = str(row.get("movieId", "")).strip()
                mean, count = rating_stats.get(movie_id, (0.0, 0))
                row["rating_count"] = int(count)
                row["rating_mean"] = float(mean)

            return rows, global_mean

    return [], global_mean


def _obtener_generos_pelicula(row: dict) -> set[str]:
    # Se separan generos por "|" y se limpian espacios.
    return {g.strip() for g in row.get("genres", "").split("|") if g.strip()}


def _construir_perfil_usuario(
    movies_df: list[dict],
    history_rows: list[dict],
) -> tuple[set[str], Counter, Counter, dict[str, float]]:
    # Perfil del usuario: peliculas vistas, generos vistos/gustados y media por genero.
    peliculas_vistas = {str(row.get("movie_id", "")).strip() for row in history_rows if row.get("movie_id")}
    contador_generos_vistos: Counter = Counter()
    peliculas_gustadas = {
        str(row.get("movie_id", "")).strip()
        for row in history_rows
        if row.get("movie_id") and (row.get("user_rating") is not None) and float(row.get("user_rating") or 0) >= LIKE_THRESHOLD
    }
    contador_generos_gustados: Counter = Counter()
    sumas_ratings_generos: dict[str, float] = {}
    conteo_puntuaciones_por_genero: dict[str, int] = {}

    # Si no hay historial, se devuelve perfil vacio.
    if not peliculas_vistas:
        return peliculas_vistas, contador_generos_vistos, contador_generos_gustados, {}

    history_rating_by_movie: dict[str, float] = {}
    for row in history_rows:
        movie_id = str(row.get("movie_id", "")).strip()
        if not movie_id:
            continue
        if row.get("user_rating") is None:
            continue
        try:
            history_rating_by_movie[movie_id] = float(row.get("user_rating") or 0)
        except (TypeError, ValueError):
            continue

    for movie in movies_df:
        movie_id = str(movie.get("movieId", "")).strip()
        if movie_id in peliculas_vistas:
            genres = _obtener_generos_pelicula(movie)
            contador_generos_vistos.update(genres)
            if movie_id in peliculas_gustadas:
                contador_generos_gustados.update(genres)

            if movie_id in history_rating_by_movie:
                rating = history_rating_by_movie[movie_id]
                for genre in genres:
                    sumas_ratings_generos[genre] = sumas_ratings_generos.get(genre, 0.0) + rating
                    conteo_puntuaciones_por_genero[genre] = conteo_puntuaciones_por_genero.get(genre, 0) + 1

    genre_rating_means = {
        genre: (sumas_ratings_generos[genre] / conteo_puntuaciones_por_genero[genre])
        for genre in sumas_ratings_generos
        if conteo_puntuaciones_por_genero.get(genre, 0) > 0
    }

    return peliculas_vistas, contador_generos_vistos, contador_generos_gustados, genre_rating_means


def _global_quality_score(row: dict, global_rating_mean: float) -> float:
    # Score global [0..1] con suavizado bayesiano para no sobrevalorar pocos votos.
    count = float(row.get("rating_count", 0) or 0)
    mean = float(row.get("rating_mean", 0) or 0)

    if count <= 0:
        smoothed = global_rating_mean
    else:
        smoothed = ((count * mean) + (GLOBAL_PRIOR_COUNT * global_rating_mean)) / (count + GLOBAL_PRIOR_COUNT)

    return max(0.0, min(1.0, smoothed / 5.0))


def _similarity_to_history(row: dict, history_genres: set[str]) -> float:
    if not history_genres:
        return 0.0

    genres = _obtener_generos_pelicula(row)
    if not genres:
        return 0.0

    return len(genres & history_genres) / len(genres)


def _personal_preference_score(
    row: dict,
    genre_rating_means: dict[str, float],
    reference_genres: set[str],
) -> float:
    # Prediccion personal [0..1] por medias de genero del usuario.
    # Si faltan ratings propios, cae a similitud por generos.
    genres = _obtener_generos_pelicula(row)
    if not genres:
        return 0.0

    rated_values = [genre_rating_means[g] for g in genres if g in genre_rating_means]
    if rated_values:
        return max(0.0, min(1.0, (sum(rated_values) / len(rated_values)) / 5.0))

    return _similarity_to_history(row, reference_genres)


def recommend_movies(
    emotion_es: str,
    user_id: str,
    limit: int,
    movies_df: list[dict],
    global_rating_mean: float,
) -> list[dict]:
    # Motor principal de recomendacion con dos modos:
    # - estado positivo: exploracion
    # - estado negativo: zona conocida
    if not movies_df:
        return []

    history_rows = get_user_history_rows(user_id) if user_id else []
    peliculas_vistas, contador_generos_vistos, contador_generos_gustados, genre_rating_means = _construir_perfil_usuario(
        movies_df,
        history_rows,
    )
    viewed_genres = set(contador_generos_vistos.keys())
    liked_genres = set(contador_generos_gustados.keys())
    has_history = len(peliculas_vistas) > 0

    unseen_movies = [row for row in movies_df if str(row.get("movieId", "")).strip() not in peliculas_vistas]
    candidates = unseen_movies if unseen_movies else movies_df

    if not candidates:
        return []

    # Fallback para usuarios sin historial: se prioriza calidad global.
    if not has_history:
        ranked = sorted(candidates, key=lambda r: _global_quality_score(r, global_rating_mean), reverse=True)
        pool_size = min(len(ranked), max(limit * 4, limit))
        candidate_pool = ranked[:pool_size]

        if len(candidate_pool) <= limit:
            random.shuffle(candidate_pool)
            return candidate_pool

        return random.sample(candidate_pool, k=limit)

    is_positive = emotion_es in POSITIVE_EMOTIONS
    if is_positive:
        # Emocion positiva: mayor peso a novedad sin perder calidad.
        ranked = sorted(
            candidates,
            key=lambda r: (
                0.25 * _personal_preference_score(r, genre_rating_means, viewed_genres)
                + 0.30 * _global_quality_score(r, global_rating_mean)
                + 0.45 * (1.0 - _similarity_to_history(r, viewed_genres))
            ),
            reverse=True,
        )
    else:
        # Emocion negativa: mayor peso a preferencia personal + similitud.
        reference_genres = liked_genres if liked_genres else viewed_genres
        ranked = sorted(
            candidates,
            key=lambda r: (
                0.55 * _personal_preference_score(r, genre_rating_means, reference_genres)
                + 0.30 * _global_quality_score(r, global_rating_mean)
                + 0.15 * _similarity_to_history(r, reference_genres)
            ),
            reverse=True,
        )

    return ranked[:limit]
