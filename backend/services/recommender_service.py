"""
Motor de recomendaciones de peliculas basado en el estado emocional del usuario y su historial de visualizacion.
Combina calidad global (suavizado bayesiano), similitud de generos y preferencias personales.
Adapta la estrategia segun el estado emocional usando el patron Strategy.
"""

import csv
import random
from abc import ABC, abstractmethod
from collections import Counter

from config import GLOBAL_PRIOR_COUNT, LIKE_THRESHOLD, POSITIVE_EMOTIONS, ROOT_DIR
from models import ContextoEmocional, PerfilUsuario
from repositories.history_repository import obtener_historial_usuario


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
# Helpers de perfil y scoring
# ---------------------------------------------------------------------------

def _obtener_generos_pelicula(row: dict) -> set[str]:
    return {g.strip() for g in row.get("genres", "").split("|") if g.strip()}


def _construir_perfil_usuario(
    movies_df: list[dict],
    history_rows: list[dict],
) -> PerfilUsuario:
    peliculas_vistas = {
        str(row.get("movie_id", "")).strip()
        for row in history_rows
        if row.get("movie_id")
    }

    if not peliculas_vistas:
        return PerfilUsuario(
            peliculas_vistas=set(),
            probabilidades_generos={},
            contador_generos_gustados=Counter(),
            medias_rating_por_genero={},
            zona_confort=set(),
            ranking_generos={},
            tiene_historial=False,
        )

    peliculas_gustadas = {
        str(row.get("movie_id", "")).strip()
        for row in history_rows
        if row.get("movie_id") and row.get("user_rating") is not None
        and float(row.get("user_rating") or 0) >= LIKE_THRESHOLD
    }

    history_rating_by_movie: dict[str, float] = {}
    for row in history_rows:
        movie_id = str(row.get("movie_id", "")).strip()
        if not movie_id or row.get("user_rating") is None:
            continue
        try:
            history_rating_by_movie[movie_id] = float(row.get("user_rating") or 0)
        except (TypeError, ValueError):
            continue

    contador_generos_vistos: Counter = Counter()
    contador_generos_gustados: Counter = Counter()
    sumas_ratings: dict[str, float] = {}
    conteo_ratings: dict[str, int] = {}

    for movie in movies_df:
        movie_id = str(movie.get("movieId", "")).strip()
        if movie_id not in peliculas_vistas:
            continue
        genres = _obtener_generos_pelicula(movie)
        contador_generos_vistos.update(genres)
        if movie_id in peliculas_gustadas:
            contador_generos_gustados.update(genres)
        if movie_id in history_rating_by_movie:
            rating = history_rating_by_movie[movie_id]
            for g in genres:
                sumas_ratings[g] = sumas_ratings.get(g, 0.0) + rating
                conteo_ratings[g] = conteo_ratings.get(g, 0) + 1

    medias_rating_por_genero = {
        g: sumas_ratings[g] / conteo_ratings[g]
        for g in sumas_ratings
        if conteo_ratings.get(g, 0) > 0
    }

    total_vistos = sum(contador_generos_vistos.values()) or 1
    probabilidades_generos = {
        g: contador_generos_vistos[g] / total_vistos
        for g in contador_generos_vistos
    }

    gen_orden = sorted(probabilidades_generos.items(), key=lambda x: x[1], reverse=True)
    ranking_generos = {g: i for i, (g, _) in enumerate(gen_orden)}

    acumulado = 0.0
    zona_confort: set[str] = set()
    for g, p in gen_orden:
        zona_confort.add(g)
        acumulado += p
        if acumulado >= 0.4:
            break

    return PerfilUsuario(
        peliculas_vistas=peliculas_vistas,
        probabilidades_generos=probabilidades_generos,
        contador_generos_gustados=contador_generos_gustados,
        medias_rating_por_genero=medias_rating_por_genero,
        zona_confort=zona_confort,
        ranking_generos=ranking_generos,
        tiene_historial=True,
    )


def _puntuacion_calidad_global(row: dict, media_global_ratings: float) -> float:
    cantidad = float(row.get("rating_count", 0) or 0)
    media = float(row.get("rating_mean", 0) or 0)
    if cantidad <= 0:
        suavizado = media_global_ratings
    else:
        suavizado = ((cantidad * media) + (GLOBAL_PRIOR_COUNT * media_global_ratings)) / (cantidad + GLOBAL_PRIOR_COUNT)
    return max(0.0, min(1.0, suavizado / 5.0))


def _grado_confort_vector(peli: dict, zona_confort: set[str]) -> float:
    generos = list(_obtener_generos_pelicula(peli))
    if not generos or not zona_confort:
        return 0.0
    return sum(1 for g in generos if g in zona_confort) / len(generos)


def _calcular_pertenencia_zona_confort(peli: dict, zona_confort_ponderada: dict[str, float]) -> float:
    generos = _obtener_generos_pelicula(peli)
    if not generos or not zona_confort_ponderada:
        return 0.0
    pesos = [zona_confort_ponderada.get(g, 0.0) for g in generos]
    return sum(pesos) / len(pesos)


def _percentil_desde_cero(arousal_actual: float, historico_arousal: list[float]) -> float:
    valores = [float(v) for v in historico_arousal if v is not None]
    valores.append(0.0)
    valores.sort()

    if arousal_actual >= valores[-1]:
        return 1.0
    if arousal_actual <= 0:
        return 0.0

    menores = sum(1 for v in valores if v < arousal_actual)
    return round(menores / len(valores), 4)


def _normalizar_valencia_actual(valencia_actual: str | float | None, emotion_es: str) -> str:
    if isinstance(valencia_actual, (int, float)):
        if float(valencia_actual) > 0.5:
            return "positivo"
        if float(valencia_actual) < 0.5:
            return "negativo"
        return "neutro"

    val = str(valencia_actual or "").strip().lower()
    if val in {"positivo", "negativo", "neutro"}:
        return val

    emo = str(emotion_es or "").strip().lower()
    if emo == "neutral":
        return "neutro"
    if emo in POSITIVE_EMOTIONS:
        return "positivo"
    return "negativo"


def _valencia_a_factor(valencia_normalizada: str | float | None) -> float:
    if isinstance(valencia_normalizada, (int, float)):
        return max(0.0, min(1.0, float(valencia_normalizada)))
    if valencia_normalizada == "positivo":
        return 1.0
    if valencia_normalizada == "negativo":
        return 0.0
    return 0.5


def _recomendar_calidad_aleatoria(candidatas: list[dict], media_global: float, limit: int) -> list[dict]:
    ranked = sorted(candidatas, key=lambda r: _puntuacion_calidad_global(r, media_global), reverse=True)
    pool = ranked[:max(limit * 4, limit)]
    if len(pool) <= limit:
        random.shuffle(pool)
        return pool
    return random.sample(pool, k=limit)


def _sample_from_ranked(ranked: list[dict], limit: int) -> list[dict]:
    """Sample randomly from the top pool to avoid always returning identical results."""
    pool_size = max(limit * 5, 30)
    pool = ranked[:pool_size]
    if len(pool) <= limit:
        random.shuffle(pool)
        return pool
    return random.sample(pool, k=limit)


# ---------------------------------------------------------------------------
# Strategy pattern
# ---------------------------------------------------------------------------

class EstrategiaRecomendacion(ABC):
    @abstractmethod
    def recomendar(
        self,
        peliculas_candidatas: list[dict],
        perfil: PerfilUsuario,
        media_global_ratings: float,
        limit: int,
        contexto: ContextoEmocional,
        debug_context: dict | None,
    ) -> list[dict]: ...


class EstrategiaV1(EstrategiaRecomendacion):
    """Clasificador binario: emocion positiva → fuera de zona de confort, negativa → dentro."""

    def recomendar(self, peliculas_candidatas, perfil, media_global_ratings, limit, contexto, debug_context):
        is_positive = contexto.emocion_es in POSITIVE_EMOTIONS

        if is_positive:
            outside = [r for r in peliculas_candidatas if not (_obtener_generos_pelicula(r) & perfil.zona_confort)]
            base = outside if outside else peliculas_candidatas
        else:
            inside = [r for r in peliculas_candidatas if _obtener_generos_pelicula(r) & perfil.zona_confort]
            base = inside if inside else peliculas_candidatas

        ranked = sorted(base, key=lambda r: _puntuacion_calidad_global(r, media_global_ratings), reverse=True)
        return _sample_from_ranked(ranked, limit)


class EstrategiaV2(EstrategiaRecomendacion):
    """Intensidad adaptativa: grado de confort continuo ponderado por calidad."""

    def recomendar(self, peliculas_candidatas, perfil, media_global_ratings, limit, contexto, debug_context):
        is_positive = contexto.emocion_es in POSITIVE_EMOTIONS

        if is_positive:
            outside = [r for r in peliculas_candidatas if not (_obtener_generos_pelicula(r) & perfil.zona_confort)]
            base = outside if outside else peliculas_candidatas
            ranked = sorted(
                base,
                key=lambda r: (1.0 - _grado_confort_vector(r, perfil.zona_confort))
                              * _puntuacion_calidad_global(r, media_global_ratings),
                reverse=True,
            )
        else:
            inside = [r for r in peliculas_candidatas if _obtener_generos_pelicula(r) & perfil.zona_confort]
            base = inside if inside else peliculas_candidatas
            ranked = sorted(
                base,
                key=lambda r: _grado_confort_vector(r, perfil.zona_confort)
                              * _puntuacion_calidad_global(r, media_global_ratings),
                reverse=True,
            )

        return _sample_from_ranked(ranked, limit)


class EstrategiaV3(EstrategiaRecomendacion):
    """Target de confort continuo: Cd = 0.5 + A * (0.5 - V), donde A es arousal percentilado."""

    def recomendar(self, peliculas_candidatas, perfil, media_global_ratings, limit, contexto, debug_context):
        a = _percentil_desde_cero(contexto.arousal_actual, contexto.historico_arousal)

        if isinstance(contexto.valencia_actual, (int, float)):
            v = _valencia_a_factor(contexto.valencia_actual)
        else:
            v = _valencia_a_factor(_normalizar_valencia_actual(contexto.valencia_actual, contexto.emocion_es))

        if 0.45 <= v <= 0.55:
            target_confort = 0.5
        else:
            target_confort = max(0.0, min(1.0, 0.5 + a * (0.5 - v)))

        if debug_context is not None:
            valencia_label = (
                _normalizar_valencia_actual(contexto.valencia_actual, contexto.emocion_es)
                if not isinstance(contexto.valencia_actual, (int, float))
                else ("positivo" if v > 0.5 else "negativo" if v < 0.5 else "neutro")
            )
            debug_context["arousal_percentil"] = round(a, 4)
            debug_context["valencia_factor"] = round(v, 4)
            debug_context["target_confort"] = round(target_confort, 4)
            debug_context["valencia_normalizada"] = valencia_label

        ranked = sorted(
            peliculas_candidatas,
            key=lambda peli: (
                1 - abs(_calcular_pertenencia_zona_confort(peli, perfil.probabilidades_generos) - target_confort)
            ) * _puntuacion_calidad_global(peli, media_global_ratings),
            reverse=True,
        )
        return _sample_from_ranked(ranked, limit)


_ESTRATEGIAS: dict[str, EstrategiaRecomendacion] = {
    "v1": EstrategiaV1(),
    "v2": EstrategiaV2(),
    "v3": EstrategiaV3(),
}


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
    perfil = _construir_perfil_usuario(movies_df, history_rows)

    peliculas_no_vistas = [r for r in movies_df if str(r.get("movieId", "")).strip() not in perfil.peliculas_vistas]
    peliculas_candidatas = peliculas_no_vistas if peliculas_no_vistas else movies_df

    if not peliculas_candidatas:
        return []

    if not perfil.tiene_historial:
        return _recomendar_calidad_aleatoria(peliculas_candidatas, media_global_ratings, limit)

    estrategia = _ESTRATEGIAS.get(estrategia_recomendacion)
    if estrategia is None:
        return _recomendar_calidad_aleatoria(peliculas_candidatas, media_global_ratings, limit)

    return estrategia.recomendar(peliculas_candidatas, perfil, media_global_ratings, limit, contexto, debug_context)
