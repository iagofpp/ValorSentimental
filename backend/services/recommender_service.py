"""
Este archivo contiene la logica del motor de recomendaciones de peliculas basado en el estado emocional del usuario y su historial de visualizacion.
El motor utiliza un enfoque heuristico que combina:
    - Calidad global de la pelicula (media de ratings con suavizado bayesiano).
    - Similitud de generos con el historial del usuario.
    - Preferencias personales inferidas de las medias de genero del usuario.
El motor adapta su estrategia segun el estado emocional:
    - Emocion positiva: se prioriza la exploracion de peliculas nuevas y diversas.
    - Emocion negativa: se prioriza la zona conocida y las preferencias personales.
"""

import csv
import random
from collections import Counter, defaultdict

from config import GLOBAL_PRIOR_COUNT, LIKE_THRESHOLD, POSITIVE_EMOTIONS, ROOT_DIR
from repositories.history_repository import (
    obtener_historial_usuario,
    obtener_ciclos_usuario,
    obtener_rating_pelicula_recomendada,
)

def _cargar_estadisticas_ratings() -> tuple[dict[str, tuple[float, int]], float]:
    """
    Funcion que procesa ratings.csv para calcular la media y el numero de veces que se ha valorado una pelicula
    Con esto se enriquece el dataset de peliculas para poder hacer recomendaciones mas informadas, teniendo en cuenta la calidad global de cada pelicula.
    Ademas se calcula la media global de ratings del dataset, que se utiliza como valor de referencia para el suavizado bayesiano y para recomendar peliculas a usuarios sin historial.

    Returns:
        - Un diccionario donde la clave es el movieId y el valor es una tupla (media_rating, count_rating).
        - La media global de ratings del dataset.
    """
    # Carga ratings.csv para calcular media y conteo por pelicula,
    # mas la media global del dataset.
    ratings_path = ROOT_DIR / "data" / "ml-latest" / "ratings.csv"
    if not ratings_path.exists():
        return {}, 0.0 # En caso de que la ruta no exista devuelve un vacio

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

            # Si es la primera vez que aparece la pelicula se pone a cero su suma y conteo.
            if movie_id not in movie_sum_count:
                movie_sum_count[movie_id] = [0.0, 0]

            movie_sum_count[movie_id][0] += rating # Suma de ratings para esta pelicula
            movie_sum_count[movie_id][1] += 1 # Conteo de ratings para esta pelicula
            total_sum += rating # Suma total de ratings para calcular media global
            total_count += 1 # Conteo total de ratings para calcular media global

    # Se define un diccionario final con media y conteo por pelicula
    stats: dict[str, tuple[float, int]] = {}
    for movie_id, (sum_rating, count_rating) in movie_sum_count.items():
        mean = (sum_rating / count_rating) if count_rating else 0.0
        stats[movie_id] = (mean, int(count_rating))

    global_mean = (total_sum / total_count) if total_count else 0.0
    return stats, global_mean


def cargar_dataset_movies() -> tuple[list[dict], float]:
    """
    Funcion que carga el dataset de peliculas (movies.csv) y añade la media y el numero de valoraciones de cada pelicula.

    Returns:
        - Una lista de diccionarios, donde cada diccionario representa una pelicula con sus atributos y las nuevas claves "rating_mean" y "rating_count".
        - La media global de ratings del dataset, que se utiliza para recomendar peliculas a usuarios sin historial y para el suavizado bayesiano.
    """
    # Enriquecemos movies.csv con rating_count y rating_mean de ratings.csv.
    rating_stats, global_mean = _cargar_estadisticas_ratings()
    # Se indica la ruta al csv con las peliculas
    candidates = [ROOT_DIR / "data" / "ml-latest" / "movies.csv"]

    for path in candidates:
        if path.exists():
            with open(path, "r", encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))

            for row in rows:
                # Para cada pelicula se añaden "rating_count" y "rating_mean" segun ratings.csv; si no hay datos se ponen a cero.
                movie_id = str(row.get("movieId", "")).strip()
                mean, count = rating_stats.get(movie_id, (0.0, 0))
                row["rating_count"] = int(count)
                row["rating_mean"] = float(mean)

            return rows, global_mean
        
    # Si no se encuentra el dataset se devuelven datos vacios
    return [], global_mean


def _obtener_generos_pelicula(row: dict) -> set[str]:
    """
    Funcion que procesa la columna "genres" de una pelicula

    Args:
        - row: un diccionario que representa una pelicula, con una clave "genres" que contiene los generos de la pelicula separados por "|".
    Returns:
        - Un conjunto de generos asociados a la pelicula, limpiando espacios y omitiendo generos vacios.
    """
    # Se separan generos por "|" y se limpian espacios.
    return {g.strip() for g in row.get("genres", "").split("|") if g.strip()}


def _construir_perfil_usuario(
    movies_df: list[dict],
    history_rows: list[dict],
) -> tuple[set[str], Counter, Counter, dict[str, float]]:
    """
    Funcion que construye el perfil de usuario en base a su historial de visualizacion y valoracion de peliculas.
    
    Args: 
        - movies_df: lista de diccionarios con las peliculas disponibles en el dataset, cada diccionario representa una pelicula con sus atributos.
        - history_rows: lista de diccionarios con el historial del usuario, cada diccionario representa una pelicula vista por el usuario con sus atributos, incluyendo "movie_id" y "user_rating".
    Returns:
        - Un conjunto de movieId de peliculas vistas por el usuario.
        - Un contador de generos vistos por el usuario, donde la clave es el genero y el valor es el numero de veces que ha visto peliculas de ese genero.
        - Un contador de generos gustados por el usuario, donde la clave es el genero y el valor es el numero de veces que ha valorado con un rating mayor o igual a LIKE_THRESHOLD peliculas de ese genero.
        - Un diccionario con la media de rating del usuario por genero, donde la clave es el genero y el valor es la media de los ratings que el usuario ha dado a peliculas de ese genero.
    """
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

    medias_rating_por_genero = {
        genre: (sumas_ratings_generos[genre] / conteo_puntuaciones_por_genero[genre])
        for genre in sumas_ratings_generos
        if conteo_puntuaciones_por_genero.get(genre, 0) > 0
    }

    probabilidades_generos_vistos = {
        gen: contador_generos_vistos[gen] / sum(contador_generos_vistos.values())
        for gen in contador_generos_vistos      
    }

    #return peliculas_vistas, contador_generos_vistos, contador_generos_gustados, medias_rating_por_genero
    return peliculas_vistas, probabilidades_generos_vistos, contador_generos_gustados, medias_rating_por_genero


def _puntuacion_calidad_global(row: dict, media_global_ratings: float) -> float:
    '''
    Funcion que calcula una puntuacion de calidad global de una pelicula
    Usa un suavizado bayesiano con la media global del dataset como referencia
    para evitar que peliculas con pocos ratings tengan nota muy alta cuando son apenas relevantes.

    Args:
        - row: un diccionario que representa una pelicula, con las claves "rating_count"
        - media_global_ratings: la media global de las puntuaciones en el dataset
    Returns:
        - Una puntuacion de calidad global normalizada entre 0 y 1
    '''
    cantidad = float(row.get("rating_count", 0) or 0) # Se obtiene la cantidad de ratings de la pelicula, si no hay datos se pone a cero.
    media = float(row.get("rating_mean", 0) or 0) # Se obtiene la media de ratings de la pelicula, si no hay datos se pone a cero.

    if cantidad <= 0:
        suavizado = media_global_ratings # Si no hay ratings se pone la media global
    else:
        # Se aplica suavizado bayesiano
        suavizado = ((cantidad * media) + (GLOBAL_PRIOR_COUNT * media_global_ratings)) / (cantidad + GLOBAL_PRIOR_COUNT)
    # Se devuelve la puntuacion normalizada entre 0 y 1, asumiendo que las ratings van de 0 a 5.
    return max(0.0, min(1.0, suavizado / 5.0))


def _similitud_con_historial(row: dict, generos_historial: set[str]) -> float:
    """
    Funcion que calcula la similitud entre los generos de una pelicula y los generos del historial del usuario.
    Args:
        - row: un diccionario que representa una pelicula, con las claves "genres"
        - generos_historial: un conjunto de generos que el usuario ha visto
    Returns:
        - Una puntuacion de similitud entre 0 y 1
    """

    if not generos_historial:
        return 0.0 # Si no hay generos vistos no hay similitud

    generos = _obtener_generos_pelicula(row)
    if not generos:
        return 0.0 # Si la pelicula no tiene generos no se puede calcular

    # Se devuelve la proporcion de generos de la pelicula que estan en el historial del usuario usando Jaccard
    return len(generos & generos_historial) / len(generos | generos_historial)


def _puntuacion_preferencia_personal(
    row: dict,
    medias_rating_por_genero: dict[str, float],
    generos_referencia: set[str],
) -> float:
    """
    Funcion que calcula la puntuacion de preferencia personal de una pelicula.
    Args:
        - row: un diccionario que representa una pelicula, con las claves "genres"
        - medias_rating_por_genero: un diccionario con las medias de puntuaciones por genero
        - generos_referencia: un conjunto de generos que el usuario ha visto
    Returns:
        - Una puntuacion de preferencia personal entre 0 y 1 para la pelicula
    """

    generos = _obtener_generos_pelicula(row) 
    if not generos:
        return 0.0 # Si la pelicula no tiene generos no se puede calcular

    # Se calcula la media de las medias de los generos de la pelicula que estan en el historial del usuario
    # Si no hay generos valorados, se devuelve la similitud con el historial 
    valores_valorados = [medias_rating_por_genero[g] for g in generos if g in medias_rating_por_genero]
    if valores_valorados:
        return max(0.0, min(1.0, (sum(valores_valorados) / len(valores_valorados)) / 5.0))

    return _similitud_con_historial(row, generos_referencia)

def _distancia_zona_confort(
    row: dict,
    zona_confort: set[str],
    ranking_generos: dict[str, int],
) -> float:
    """
    Funcion que calcula la distancia de una pelicula a la zona de confort del usuario
    Si una pelicula contiene generos de zona comfort d = 0
    En caso contrario, se queda con el genero de menor distancia

    Args:
        - row: pelicula de referencia a estudiar
        - zona_confort: set con los dos generos mas vistos por el usuario
        - ranking_generos: diccionario con los generos ordenados de mayor a menor por num de visualizaciones
    Returns:
        - Float que indica la distancia a la zona de confort de la pelicula
    """

    generos_pelicula = _obtener_generos_pelicula(row)
    if not generos_pelicula or not ranking_generos:
        return 1.0 # Si no hay generos asociados a la pelicula o ranking se devuelve la mayor d posible

    # Si esta dentro de la zona de confort la distancia es cero
    if generos_pelicula & zona_confort: # Se obtiene la interseccion de los dos conjuntos
        return 0.0

    # Si no esta dentro de la zona de confort se debe calcular la distancia
    # Para cada genero de row se obtiene su pos en el ranking del usuario
    ranking = [ranking_generos[g] for g in generos_pelicula if g  in ranking_generos]
    if not ranking:
        return 1.0 # No hay ningun genero en comun
    min_rank = min(ranking) # Se coje el genero mas proximo a la zona de confort
    d = max(0, min_rank - 1) # Nos aseguramos de no tener distancias negativas
    # Se normaliza a un valor entre cero y uno
    max_posible = max(1, len(ranking_generos) - 1)
    return d / max_posible

def _esta_zona_confort(row: dict, zona_confort: set[str]) -> bool:
    """
    Funcion que se encarga de comprobar si una pelicula pertenece o no a la zona de confort
    Se define que esta en zona de comfort si hay ya una pelicula, se usa para el algoritmo binario

    Args:
        - row: pelicula a comprobar si esta en el conjunto
        - zona_confort: top 2 generos mas vistos del usuario
    Returns:
        - Boolean si la pelicula tiene generos dentro de la zona de confort del usuario
    """

    if not zona_confort: 
        return False
    else:
        generos = _obtener_generos_pelicula(row)
        return bool(generos & zona_confort)

def _mejora_emocional(ciclo: dict) -> bool:
    """
    Funcion que se encarga de comprobar si se ha producido una mejora emocional despues de la recomendacionç
    Se considera mejora si el estado emocional posterior es positivo

    Args: 
        - ciclo: ciclo de recomendacion del que obtener la emocion posterior a la recomendacion
    Returns:
        - Boolean si la emocion posterior es positiva (true) o negativa (false)
    """
    emocion_posterior = (ciclo.get("post_emotion") or "").strip()
    return emocion_posterior in POSITIVE_EMOTIONS

def _score_emocional_ciclos(
    ciclos: list[dict],
    user_id: str,
    emocion_actual: str,
) -> dict[str, float]:
    """
    """
    ciclos_ctx = [c for c in ciclos if (c.get("pre_emotion") or "").strip() == (emocion_actual or "").strip()]
    if not ciclos_ctx:
        return {}

    total_peli = defaultdict(int)
    acierto_peli = defaultdict(int)

    for c in ciclos_ctx:
        movie_id = str(c.get("selected_movie_id") or "").strip()
        # Si hay un ciclo de recomendacion sin pelicula asociada todavia se pasa
        if not movie_id: 
            continue

        rating = obtener_rating_pelicula_recomendada(user_id, movie_id, c.get("created_at") or "")
        total_peli[movie_id] += 1
        if _mejora_emocional(c):
            acierto_peli[movie_id] += 1

    # Suavizado para no inflar con pocos casos 
    alpha, beta = 1, 1
    scores = {}
    for movie_id, n in total_peli.items():
        s = acierto_peli.get(movie_id, 0)
        scores[movie_id] = (s + alpha) / (n + alpha + beta)
    return scores

def _score_emo_peli(r: dict, emotional_scores: dict[str, float]) -> float:
    mid = str(r.get("movieId", "")).strip()
    return float(emotional_scores.get(mid, 0.5))


def _percentil_arousal(arousal_actual: float, historico_arousal: list[float] | None) -> float:
    """
    Calcula el percentil del arousal actual frente al historico del usuario.
    """
    if historico_arousal is None:
        historico_arousal = []

    valores = [float(v) for v in historico_arousal if v is not None]
    if not valores:
        return 0.5

    menores_o_iguales = sum(1 for v in valores if v <= arousal_actual)
    return menores_o_iguales / len(valores)

def _percentil_desde_cero(arousal_actual: float, historico_arousal: list[float] | None) -> float:
    """
    Calcula el percentil considerando el 0.0 (calma total) como el ancla inferior.
    Mide la intensidad absoluta dentro del rango histórico del usuario.
    """
    if historico_arousal is None:
        historico_arousal = []

    # Incluimos el 0.0 explícitamente para que la escala siempre parta de la calma
    valores = [float(v) for v in historico_arousal if v is not None]
    valores.append(0.0) 
    
    # Ordenamos para entender el rango
    valores.sort()

    # Si el valor actual es mayor que el máximo histórico, es un 1.0 (máxima intensidad)
    if arousal_actual >= valores[-1]:
        return 1.0
    
    # Si es menor o igual a 0, es 0.0 (calma total)
    if arousal_actual <= 0:
        return 0.0

    # Contamos cuántos valores (incluyendo el 0) quedan por debajo
    menores = sum(1 for v in valores if v < arousal_actual)
    
    # El percentil ahora refleja la distancia desde el "suelo" (0)
    percentil = menores / len(valores)
    
    return round(percentil, 4)


def _normalizar_valencia_actual(valencia_actual: str | float | None, emotion_es: str) -> str:
    """
    Normaliza valencia a {'positivo', 'negativo', 'neutro'}.
    Si no se recibe valencia, se infiere desde la emocion actual.
    """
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
    """
    Mapea valencia a factor numerico V en [0, 1].
    negativo -> 0.0, neutro -> 0.5, positivo -> 1.0
    """
    if isinstance(valencia_normalizada, (int, float)):
        return max(0.0, min(1.0, float(valencia_normalizada)))

    if valencia_normalizada == "positivo":
        return 1.0
    if valencia_normalizada == "negativo":
        return 0.0
    return 0.5

def _calcular_pertenencia_zona_confort(peli: dict, zona_confort_ponderada: dict[str, float]) -> float:
    """
    Calcula un grado de pertenencia a la zona de confort basado en los generos de la pelicula y su peso en el perfil del usuario.
    Se devuelve un valor entre 0 y 1, donde 1 significa que la pelicula es completamente dentro de la zona de confort (tiene generos muy preferidos) y 0 significa que esta completamente fuera (no tiene generos preferidos).
    """
    generos = _obtener_generos_pelicula(peli)
    if not generos or not zona_confort_ponderada:
        return 0.0

    # Se calcula el promedio del peso de los generos de la pelicula segun el perfil del usuario
    pesos = [zona_confort_ponderada.get(g, 0.0) for g in generos]
    if not pesos:
        return 0.0

    return sum(pesos) / len(pesos)
        
def recomendar_peliculas(
    emotion_es: str,
    user_id: str,
    limit: int,
    movies_df: list[dict],
    media_global_ratings: float,
    estrategia_recomendacion: str,
    arousal_actual: float = 0.5,
    historico_arousal: list[float] | None = None,
    valencia_actual: str | float | None = None,
) -> list[dict]:
    """
    Funcion principal que recomienda peliculas a un usuario dado su estado emocional y su historial de visualizacion.
    
    Args:
        - emotion_es: el estado emocional del usuario 
        - user_id: el ID del usuario
        - limit: el número máximo de películas a recomendar
        - movies_df: una lista de diccionarios que representan las películas
        - media_global_ratings: la puntuación global promedio de las películas
    Returns:
        - Una lista de diccionarios que representan las películas recomendadas, ordenadas por relevancia según el estado emocional y el historial del usuario.
    """
    if not movies_df:
        return []

    # Si no hay user_id se asume que no hay historial y se recomienda en base a la calidad global y la diversidad
    history_rows = obtener_historial_usuario(user_id) if user_id else []

    peliculas_vistas, probabilidades_generos, contador_generos_gustados, medias_rating_por_genero = _construir_perfil_usuario(
        movies_df,
        history_rows,
    )
   
    tiene_historial = len(peliculas_vistas) > 0 # Indicador de si el usuario tiene historial de visualizacion

    gen_orden = sorted(probabilidades_generos.items(), key=lambda x: x[1], reverse=True)
    ranking_generos = {g:i for i, (g,_) in enumerate(gen_orden)}

    acumulado = 0
    zona_confort = set()
    for g, p in gen_orden:
        zona_confort.add(g)
        acumulado += p
        if acumulado >= 0.4:
            break

    peliculas_no_vistas = [row for row in movies_df if str(row.get("movieId", "")).strip() not in peliculas_vistas]
    # Si el usuario tiene historial, se recomienda entre las peliculas no vistas; si no tiene historial, se recomienda entre todas las peliculas.
    peliculas_candidatas = peliculas_no_vistas if peliculas_no_vistas else movies_df

    ciclos = obtener_ciclos_usuario(user_id, limit=500)
    emotional_scores = _score_emocional_ciclos(ciclos, user_id, emotion_es)

    if not peliculas_candidatas:
        return []
    
    #  Se prioriza calidad global.
    if not tiene_historial:
        # Se ordenan por calidad global
        ranked = sorted(peliculas_candidatas, key=lambda r: _puntuacion_calidad_global(r, media_global_ratings), reverse=True)
        # Se toma un pool
        pool_size = min(len(ranked), max(limit * 4, limit))
        candidate_pool = ranked[:pool_size] # El pool se limita a las mejores peliculas segun calidad global

        if len(candidate_pool) <= limit:
            # Se mezcla el pool para no recomendar siempre las mismas a usuarios sin historial
            random.shuffle(candidate_pool)
            return candidate_pool
        
        # Se seleccionan aleatoriamente del pool para fomentar diversidad entre usuarios sin historial, evitando recomendar siempre las mismas peliculas.
        return random.sample(candidate_pool, k=limit)
    
    match(estrategia_recomendacion):
        case "v1": 
            """
            Clasificador binario (dentro/fuera zona de confort)
            """
            is_positive = emotion_es in POSITIVE_EMOTIONS

            if is_positive:
                outside = [r for r in peliculas_candidatas if not (_obtener_generos_pelicula(r) & zona_confort)]
                base = outside if outside else peliculas_candidatas
            
                ranked = sorted(
                    base,
                    key=lambda r: (
                        _score_emo_peli(r, emotional_scores),
                        _puntuacion_calidad_global(r, media_global_ratings),
                    ),
                    reverse=True,
                )
            else:
                inside = [r for r in peliculas_candidatas if _obtener_generos_pelicula(r) & zona_confort]
                base = inside if inside else peliculas_candidatas
            
                ranked = sorted(
                    base,
                    key=lambda r: (_score_emo_peli(r, emotional_scores), _puntuacion_calidad_global(r, media_global_ratings)),
                    reverse=True,
                )

            return ranked[:limit]
        

        case "v2":
            """
            Estrategia de Intensidad Adaptativa:
            - Positiva: A mayor arousal, más riesgo (fuera de zona de confort).
            - Negativa: A mayor arousal, más refugio (dentro de zona de confort).
            """
            is_positive = emotion_es in POSITIVE_EMOTIONS

            p_arousal = _percentil_arousal(arousal_actual, historico_arousal)

            if is_positive:
                # Intentamos buscar fuera de la zona de confort
                outside = [r for r in peliculas_candidatas if not (_obtener_generos_pelicula(r) & zona_confort)]
                base = outside if outside else peliculas_candidatas
            
                def score_positivo(r):
                    distancia = _distancia_zona_confort(r, zona_confort, ranking_generos)
                    emo_score = _score_emo_peli(r, emotional_scores)
                    calidad = _puntuacion_calidad_global(r, media_global_ratings)

                    return distancia + p_arousal + emo_score + calidad

                ranked = sorted(base, key=score_positivo, reverse=True)

            else:
                # Intentamos buscar dentro de la zona de confort (refugio)
                inside = [r for r in peliculas_candidatas if _obtener_generos_pelicula(r) & zona_confort]
                base = inside if inside else peliculas_candidatas
            
                def score_negativo(r):
                    # Invertimos la distancia para que "cercanía" sea un valor alto
                    cercania = 1 - _distancia_zona_confort(r, zona_confort, ranking_generos)
                    emo_score = _score_emo_peli(r, emotional_scores)
                    calidad = _puntuacion_calidad_global(r, media_global_ratings)

                    return cercania + (1 - p_arousal) + emo_score + calidad

                ranked = sorted(base, key=score_negativo, reverse=True)

            return ranked[:limit]


        case "v3":
            # A = percentil de arousal anclado a calma 0.
            a = _percentil_desde_cero(arousal_actual, historico_arousal)
            # V = valencia numerica: negativo=0, neutro=0.5, positivo=1.
            # Si llega continua, se usa directamente; si llega categorica, se normaliza.
            if isinstance(valencia_actual, (int, float)):
                v = _valencia_a_factor(valencia_actual)
            else:
                valencia_normalizada = _normalizar_valencia_actual(valencia_actual, emotion_es)
                v = _valencia_a_factor(valencia_normalizada)

            # Formula propuesta: Cd = 0.5 + A * (0.5 - V)
            target_confort = 0.5 + a * (0.5 - v)
            target_confort = max(0.0, min(1.0, target_confort))

            zona_confort_ponderada: dict[str, float] = probabilidades_generos

            def ranking_v3(peli):
                # A. Grado de confort real de la película (0.0 a 1.0)
                # Basado en la probabilidad de los géneros en el historial
                confort_real = _calcular_pertenencia_zona_confort(peli, zona_confort_ponderada)
                
                # B. Distancia al Target (Diferencia absoluta)
                # Queremos que esta distancia sea mínima
                distancia_al_target = abs(confort_real - target_confort)
                
                # C. Factores secundarios
                emo_score = _score_emo_peli(peli, emotional_scores)
                calidad = _puntuacion_calidad_global(peli, media_global_ratings)

                # Score Final: Penalizamos la distancia al target y sumamos calidad/emoción
                # Usamos 1 - distancia para que "menor distancia" sume más
                return (1 - distancia_al_target) * 0.5 + (emo_score * 0.3) + (calidad * 0.2)

            ranked = sorted(peliculas_candidatas, key=ranking_v3, reverse=True)
            return ranked[:limit]

        case _:
            # Se ordenan por calidad global
            ranked = sorted(peliculas_candidatas, key=lambda r: _puntuacion_calidad_global(r, media_global_ratings), reverse=True)
            # Se toma un pool
            pool_size = min(len(ranked), max(limit * 4, limit))
            candidate_pool = ranked[:pool_size] # El pool se limita a las mejores peliculas segun calidad global

            if len(candidate_pool) <= limit:
                # Se mezcla el pool para no recomendar siempre las mismas a usuarios sin historial
                random.shuffle(candidate_pool)
                return candidate_pool
            
            # Se seleccionan aleatoriamente del pool para fomentar diversidad entre usuarios sin historial, evitando recomendar siempre las mismas peliculas.
            return random.sample(candidate_pool, k=limit)