import math
import random
from collections import Counter

from config import GLOBAL_PRIOR_COUNT, LIKE_THRESHOLD, POSITIVE_EMOTIONS
from modelos_servicios import PerfilUsuario


def obtener_generos_pelicula(row: dict) -> set[str]:
    return {g.strip() for g in row.get("genres", "").split("|") if g.strip()}


def calcular_idf_generos(movies_df: list[dict]) -> dict[str, float]:
    """
    Calcula o peso IDF (Frecuencia Inversa do Documento) de cada xenero no dataset
    (formula 3.4):  idf(g) = log( N_total / |{p : g in G_p}| )

    onde N_total e o numero total de peliculas e |{p : g in G_p}| e o numero de
    peliculas que conteñen o xenero g. Asi, xeneros omnipresentes como Drama ou
    Comedia reciben un peso baixo, mentres que xeneros pouco frecuentes como
    Film-Noir ou Western reciben un peso alto, maximizando a especificidade da
    zona de confort.
    """
    n_total = len(movies_df)
    if n_total == 0:
        return {}

    frecuencia_documental: Counter = Counter()
    for movie in movies_df:
        frecuencia_documental.update(obtener_generos_pelicula(movie))

    return {
        g: math.log(n_total / df)
        for g, df in frecuencia_documental.items()
        if df > 0
    }


def construir_perfil_usuario(movies_df: list[dict], history_rows: list[dict]) -> PerfilUsuario:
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

    idf_generos = calcular_idf_generos(movies_df)

    contador_generos_vistos: Counter = Counter()
    contador_generos_gustados: Counter = Counter()
    sumas_ratings: dict[str, float] = {}
    conteo_ratings: dict[str, int] = {}

    for movie in movies_df:
        movie_id = str(movie.get("movieId", "")).strip()
        if movie_id not in peliculas_vistas:
            continue
        genres = obtener_generos_pelicula(movie)
        # En lugar de incrementar cada xenero nunha unidade, increméntase polo
        # seu peso IDF (formula 3.5):  contador[g] += idf(g)
        for g in genres:
            contador_generos_vistos[g] += idf_generos.get(g, 0.0)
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


def puntuacion_calidad_global(row: dict, media_global_ratings: float) -> float:
    cantidad = float(row.get("rating_count", 0) or 0)
    media = float(row.get("rating_mean", 0) or 0)
    if cantidad <= 0:
        suavizado = media_global_ratings
    else:
        suavizado = ((cantidad * media) + (GLOBAL_PRIOR_COUNT * media_global_ratings)) / (cantidad + GLOBAL_PRIOR_COUNT)
    return max(0.0, min(1.0, suavizado / 5.0))


def grado_confort_vector(peli: dict, zona_confort: set[str]) -> float:
    generos = list(obtener_generos_pelicula(peli))
    if not generos or not zona_confort:
        return 0.0
    return sum(1 for g in generos if g in zona_confort) / len(generos)


def calcular_pertenencia_zona_confort(peli: dict, zona_confort_ponderada: dict[str, float]) -> float:
    generos = obtener_generos_pelicula(peli)
    if not generos or not zona_confort_ponderada:
        return 0.0
    pesos = [zona_confort_ponderada.get(g, 0.0) for g in generos]
    return sum(pesos) / len(pesos)


def percentil_desde_cero(arousal_actual: float, historico_arousal: list[float]) -> float:
    valores = [float(v) for v in historico_arousal if v is not None]
    valores.append(0.0)
    valores.sort()

    if arousal_actual >= valores[-1]:
        return 1.0
    if arousal_actual <= 0:
        return 0.0

    menores = sum(1 for v in valores if v < arousal_actual)
    return round(menores / len(valores), 4)


def normalizar_valencia_actual(valencia_actual: str | float | None, emotion_es: str) -> str:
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


def valencia_a_factor(valencia_normalizada: str | float | None) -> float:
    if isinstance(valencia_normalizada, (int, float)):
        return max(0.0, min(1.0, float(valencia_normalizada)))
    if valencia_normalizada == "positivo":
        return 1.0
    if valencia_normalizada == "negativo":
        return 0.0
    return 0.5


def recomendar_calidad_aleatoria(candidatas: list[dict], media_global: float, limit: int) -> list[dict]:
    ranked = sorted(candidatas, key=lambda r: puntuacion_calidad_global(r, media_global), reverse=True)
    pool = ranked[:max(limit * 4, limit)]
    if len(pool) <= limit:
        random.shuffle(pool)
        return pool
    return random.sample(pool, k=limit)


def sample_from_ranked(ranked: list[dict], limit: int) -> list[dict]:
    pool_size = max(limit * 5, 30)
    pool = ranked[:pool_size]
    if len(pool) <= limit:
        random.shuffle(pool)
        return pool
    return random.sample(pool, k=limit)
