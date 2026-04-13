"""
Este archivo contiene funciones para realizar sobre la BD operaciones sobre el 
historial de visionado del usuario y el seguimiento del ciclo de recomendacion
siguiendo eventos emocionales del usuario antes y despues de la recomendacion.

Solo hay funciones que acceden a la informacion de las tablas de la BD
"""

# Se importan la funcion que conecta con la BD de Sqlite para ejecutar las consultas
from db import obtener_conexion_bd

def borrar_historial_usuario(user_id: str) -> int:
    """
    Borra el historial de visionado de un usuario.

    Args:
        - user_id: El ID del usuario cuyo historial se desea borrar.
    Returns:
        - El número de registros eliminados del historial.
    """
    with obtener_conexion_bd() as conn:
        # Se ejecuta DELETE para borrar historial de visionado del usuario.
        cur = conn.execute(
            """
            DELETE FROM historial_peliculas
            WHERE user_id = ?
            """,
            (user_id,),
        )
        conn.commit() # Se hace commit para confirmar cambios con insert, update o delete
        return int(cur.rowcount or 0)


def obtener_historial_usuario(user_id: str, limit: int = 200) -> list[dict]:
    """
    Obtiene las filas del historial de visionado de un usuario.

    Args:
        - user_id: El ID del usuario cuyo historial se desea obtener.
        - limit: El número máximo de registros a obtener.

    Returns:
        - Una lista de diccionarios con los registros del historial.
    """
    with obtener_conexion_bd() as conn:
        # Consulta base para perfilar recomendaciones con movie_id y user_rating.
        filas = conn.execute(
            """
            SELECT movie_id, user_rating
            FROM historial_peliculas
            WHERE user_id = ?
            ORDER BY viewed_at DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    
    # Devuelve un diccionario con (movie_id, user_rating) para cada fila del historial del usuario
    return [dict(fila) for fila in filas]


def añadir_evento_emocional(user_id: str, text: str, emotion: str, analyzed_at: str) -> int | None:
    """
    Añade cuando se le detecta una emocion al usuario

    Args:
        - user_id: El ID del usuario al que se le detecta la emocion.
        - text: El texto analizado para detectar la emocion.
        - emotion: La emocion detectada.
        - analyzed_at: La fecha y hora en formato ISO cuando se analizo el texto.
    Returns:
        - El ID del evento emocional insertado o None si no se pudo insertar.
    """

    if not user_id:
        return None

    with obtener_conexion_bd() as conn:
        # Registro temporal de cada analisis emocional del usuario.
        cur = conn.execute(
            """
            INSERT INTO eventos_emociones (user_id, text, emotion, analyzed_at)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, text, emotion, analyzed_at),
        )
        conn.commit()
        return cur.lastrowid


def crear_ciclo_recomendacion(
    user_id: str,
    pre_text: str,
    pre_emotion: str,
    pre_valence: str,
    recommendation_mode: str,
    created_at: str,
) -> int | None:
    """
    Crea un nuevo ciclo de recomendacion para seguimiento posterior.
    Un ciclo de recomendacion contiene el estado emocional previo a la recomendacion, el modo de recomendacion aplicado,
    y luego se actualiza con el estado posterior y pelicula elegida por el usuario.

    Args:
        - user_id: El ID del usuario para el que se crea el ciclo de recomendacion
        - pre_text: El texto analizado para detectar la emocion previa a la recomendacion
        - pre_emotion: La emocion detectada previa a la recomendacion
        - pre_valence: La valencia detectada previa a la recomendacion
        - recommendation_mode: El modo de recomendacion aplicado (exploracion o zona conocida)
        - created_at: La fecha y hora en formato ISO cuando se creo el ciclo de recomendación
    Returns:
        - El ID del ciclo de recomendacion creado o None si no se pudo crear

    """
    if not user_id:
        return None

    with obtener_conexion_bd() as conn:
        # Se guarda el estado previo a la recomendacion para seguimiento posterior.
        cur = conn.execute(
            """
            INSERT INTO ciclos_recomendaciones (
                user_id,
                pre_text,
                pre_emotion,
                pre_valence,
                recommendation_mode,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, pre_text, pre_emotion, pre_valence, recommendation_mode, created_at),
        )
        conn.commit()
        return cur.lastrowid


def obtener_ciclo_recomendacion(cycle_id: int, user_id: str) -> dict | None:
    """
    Funcion que devuelve un ciclo de recomendacion de la BD

    Args:   
        - cycle_id: El ID del ciclo de recomendacion a obtener
        - user_id: El ID del usuario al que pertenece el ciclo de recomendacion
    Returns:
        - Un diccionario con los datos del ciclo de recomendacion o None si no se encuentra
    """

    with obtener_conexion_bd() as conn:
        fila = conn.execute(
            """
            SELECT id, user_id, pre_text, pre_emotion, pre_valence, recommendation_mode,
                   created_at, selected_movie_id, selected_movie_title,
                   post_text, post_emotion, post_valence, post_analyzed_at
            FROM ciclos_recomendaciones
            WHERE id = ? AND user_id = ?
            LIMIT 1
            """,
            (cycle_id, user_id),
        ).fetchone() # Se usa fetchone porque solo hay un ciclo correspondiente
    return dict(fila) if fila else None

def obtener_ciclos_usuario(user_id: str, limit: int = 500) -> list[dict]:
    """
    Funcion encargada de extraer todos los ciclos de recomendacion para poder aprender a inferir

    Args:
        - user_id: Identificador del usuario a obtener ciclos
        - limit: num maximo de ciclos a obtener
    Returns:
        - Array con los ciclos de recomendacion del usuario
    """
    if not user_id:
        return []
    with obtener_conexion_bd() as conn:
        filas = conn.execute(
            """
            SELECT id, user_id, pre_emotion, pre_valence, recommendation_mode, created_at,
                   selected_movie_id,
                   post_emotion, post_valence, post_analyzed_at
            FROM ciclos_recomendaciones
            WHERE user_id = ?
              AND selected_movie_id IS NOT NULL
              AND post_emotion IS NOT NULL
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [dict(f) for f in filas]

def obtener_rating_pelicula_recomendada(
    user_id: str,
    movie_id: str,
    center_iso: str,
    window_minutes: int = 240,
) -> float | None:
    """
    Funcion que devuelve el rating del historial para esa película visto cerca del instante del ciclo.
    Como el rating de la pelicula recomendada no se almacena en el ciclo de recomendacion se accede al hisrtoal

    Args:
        - user_id: Identificador del usuario que ha visto la pelicula
        - movie_id: Identificador de la pelicula recomendada que ha visto
        - center_iso: 
        - window_minutes:
    Returns:
        -
    """
    if not user_id or not movie_id or not center_iso:
        return None

    with obtener_conexion_bd() as conn:
        fila = conn.execute(
            """
            SELECT user_rating, viewed_at
            FROM historial_peliculas
            WHERE user_id = ?
              AND movie_id = ?
              AND viewed_at >= datetime(?, '-' || ? || ' minutes')
              AND viewed_at <= datetime(?, '+' || ? || ' minutes')
            ORDER BY ABS(strftime('%s', viewed_at) - strftime('%s', ?)) ASC
            LIMIT 1
            """,
            (user_id, movie_id, center_iso, window_minutes, center_iso, window_minutes, center_iso),
        ).fetchone()

    if not fila:
        return None
    try:
        return float(fila["user_rating"]) if fila["user_rating"] is not None else None
    except (TypeError, ValueError, KeyError):
        return None
        
def guardar_estado_posterior(
    cycle_id: int,
    user_id: str,
    post_text: str,
    post_emotion: str,
    post_valence: str,
    post_analyzed_at: str,
    movie_id: str,
    movie_title: str,
) -> None:
    """
    Funcion que añade a un ciclo de recomendacion el estado posterior a la recomendacion
    Se le preguntara al usuario que introduzca un rating de la pelicula vista
    Asi como que exprese su emocion una vez vista la pelicula, para medir el cambio emocional y de valencia

    Args:
        - cycle_id: El ID del ciclo de recomendacion a actualizar
        - user_id: El ID del usuario al que pertenece el ciclo de recomendacion
        - post_text: El texto analizado para detectar la emocion posterior a la recomendacion
        - post_emotion: La emocion detectada posterior a la recomendacion
        - post_valence: La valencia detectada posterior a la recomendacion
        - post_analyzed_at: La fecha y hora en formato ISO cuando se analizo el texto posterior a la recomendacion
        - movie_id: El ID de la pelicula vista que se le pregunta al usuario
        - movie_title: El titulo de la pelicula vista que se le pregunta al usuario
    Returns:
        - None (es un update de una instancia ya creada en la BD)
    """
    with obtener_conexion_bd() as conn:
        # Actualiza el ciclo con pelicula elegida y estado emocional posterior.
        conn.execute(
            """
            UPDATE ciclos_recomendaciones
            SET selected_movie_id = ?,
                selected_movie_title = ?,
                post_text = ?,
                post_emotion = ?,
                post_valence = ?,
                post_analyzed_at = ?
            WHERE id = ? AND user_id = ?
            """,
            (movie_id, movie_title, post_text, post_emotion, post_valence, post_analyzed_at, cycle_id, user_id),
        )
        conn.commit()


def obtener_ultima_emocion(user_id: str) -> dict | None:
    """
    Funcion que devuelve el ultimo evento emocional registrado para un usuario
    Se utiliza para detectar la emocion previa a una recomendacion y medir transiciones emocionales

    Args: 
        - user_id: El ID del usuario del que se desea obtener el ultimo evento emocional
    Returns:
        - Un diccionario con los datos del ultimo evento emocional o None si no se encuentra. El diccionario contiene las claves: id, user_id, text, emotion, analyzed_at
    """

    if not user_id:
        return None

    with obtener_conexion_bd() as conn:
        # Se realiza la consulta, se ordena descendentemente por fecha y nos quedamos con la ultima instancia
        fila = conn.execute(
            """
            SELECT id, user_id, text, emotion, analyzed_at
            FROM eventos_emociones
            WHERE user_id = ?
            ORDER BY analyzed_at DESC
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()

    return dict(fila) if fila else None


def obtener_historial_emocional(user_id: str, limit: int = 200) -> list[dict]:
    """
    Devuelve eventos emocionales recientes de un usuario.

    Args:
        - user_id: ID de usuario.
        - limit: Numero maximo de eventos a devolver.
    Returns:
        - Lista de eventos con claves emotion y analyzed_at, ordenados por fecha descendente.
    """
    if not user_id:
        return []

    with obtener_conexion_bd() as conn:
        filas = conn.execute(
            """
            SELECT emotion, analyzed_at
            FROM eventos_emociones
            WHERE user_id = ?
            ORDER BY analyzed_at DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()

    return [dict(fila) for fila in filas]


def obtener_pelicula_vista_entre(user_id: str, start_iso: str, end_iso: str) -> dict | None:
    """
    Funcion que obtiene la pelicula vista por el usuario entre dos momentos determinados
    Se usa para detectar la pelicula vista entre dos eventos de recogida de estado emocional

    Args:
        - user_id: El ID del usuario del que se desea obtener la pelicula vista
        - start_iso: El momento inicial en formato ISO entre el que se desea obtener la pelicula vista
        - end_iso: El momento final en formato ISO entre el que se desea obtener la pelicula vista
    Returns:
        - Un diccionario con los datos de la pelicula vista entre ambos momentos o None si no se encuentra. El diccionario contiene las claves: movie_id, title, viewed_at
    """
    with obtener_conexion_bd() as conn:
        fila = conn.execute(
            """
            SELECT movie_id, title, viewed_at
            FROM historial_peliculas
            WHERE user_id = ?
              AND viewed_at > ?
              AND viewed_at <= ?
            ORDER BY viewed_at DESC
            LIMIT 1
            """,
            (user_id, start_iso, end_iso),
        ).fetchone()

    return dict(fila) if fila else None
    

def añadir_pelicula_a_historial(
    user_id: str,
    movie_id: str,
    title: str,
    emotion: str,
    user_rating: float | None,
    session_text: str,
    viewed_at: str,
) -> int:
    """
    Funcion que añade al historial de visualizaciones una nueva pelicula, junto con su valoracion y emocion

    Args:
        - user_id: El ID del usuario al que se le añade la pelicula al historial
        - movie_id: El ID de la pelicula vista
        - title: El titulo de la pelicula vista
        - emotion: La emocion asociada a la pelicula vista (puede ser la emocion detectada en el texto del usuario)
        - user_rating: La valoracion que el usuario da a la pelicula vista (puede ser None si no se proporciona)
        - session_text: El texto de la sesion que se asocia a la pelicula vista
        - viewed_at: La fecha y hora en formato ISO cuando se visualizo la pelicula
    Returns:
        - El ID del registro insertado en el historial de visualizaciones
    """
    with obtener_conexion_bd() as conn:
        cur = conn.execute(
            """
            INSERT INTO historial_peliculas (user_id, movie_id, title, emotion, user_rating, session_text, viewed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, movie_id, title, emotion, user_rating, session_text, viewed_at),
        )
        conn.commit()
        return int(cur.lastrowid)


def obtener_peliculas_del_historial(user_id: str, limit: int) -> list[dict]:
    """
    Funcion que devuelve las ultimas peliculas vistas por el usuario junto con su emocion asociada
    Se utiliza para detectar transiciones emocionales entre peliculas vistas y medir su frecuencia

    Args:
        - user_id: El ID del usuario del que se desea obtener las peliculas vistas
        - limit: El número máximo de registros a obtener

    Returns:
        - Una lista de diccionarios con los datos de las peliculas vistas por el usuario. Cada diccionario contiene las claves: movie_id, title, emotion, viewed_at; ordenado por fecha de visualizacion empezando por la mas reciente
    """
    with obtener_conexion_bd() as conn:
        filas = conn.execute(
            """
            SELECT id, user_id, movie_id, title, emotion, user_rating, session_text, viewed_at
            FROM historial_peliculas
            WHERE user_id = ?
            ORDER BY viewed_at DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [dict(fila) for fila in filas]


def obtener_relacion_pelicula_emocion(user_id: str, limit: int) -> list[dict]:
    """
    Funcion que calcula que peliculas han sido vistas por el usuario entre eventos emocionales con cambio de emocion
    De esta manera se detecta que peliculas estan asociadas a que transiciones emocionales y con que frecuencia

    Args: 
    - user_id: El ID del usuario del que se desea obtener las transiciones emocionales asociadas a peliculas vistas
    - limit: El número máximo de registros a obtener

    Returns:
        - Una lista de diccionarios con los datos de las transiciones emocionales asociadas a peliculas vistas por el usuario. Cada diccionario contiene las claves: movie_id, title, from_emotion, to_emotion, count; ordenado por frecuencia de la transicion empezando por la mas frecuente
    """

    with obtener_conexion_bd() as conn:
        # Se obtiene el historial de eventos emocionales (texto y emocion asociada)
        filas_emociones = conn.execute(
            """
            SELECT id, user_id, text, emotion, analyzed_at
            FROM eventos_emociones
            WHERE user_id = ?
            ORDER BY analyzed_at ASC
            LIMIT 500
            """,
            (user_id,),
        ).fetchall()

        # Se obtiene el historial de peliculas vistas (movie_id, title y momento del visionado)
        filas_peliculas = conn.execute(
            """
            SELECT movie_id, title, viewed_at
            FROM historial_peliculas
            WHERE user_id = ?
            ORDER BY viewed_at ASC
            LIMIT 1000
            """,
            (user_id,),
        ).fetchall()

    emociones = [dict(fila) for fila in filas_emociones]
    peliculas = [dict(fila) for fila in filas_peliculas]

    # Se recorren los eventos emocionales buscando transiciones de emocion entre eventos consecutivos
    # (movie_id, title, emocion_origen, emocion_destino) -> conteo.
    transition_counter: dict[tuple[str, str, str, str], int] = {}

    for idx in range(1, len(emociones)):
        emocion_previa = emociones[idx - 1]
        emocion_actual = emociones[idx]
        
        #Si son la misma emocion no se ha transicionado
        if emocion_previa.get("emotion") == emocion_actual.get("emotion"):
            continue
        
        #En caso de haber cambiado de estado emocional se obtiene el momento de ambos eventos para buscar la pelicula vista
        #entre ambos momentos
        momento_inicio = emocion_previa.get("analyzed_at", "")
        momento_fin = emocion_actual.get("analyzed_at", "")
        
        # Se busca la pelicula vista en ese momento en especifico
        matched_movie = None
        for pelicula in reversed(peliculas):
            viewed_at = pelicula.get("viewed_at", "")
            if momento_inicio < viewed_at <= momento_fin:
                matched_movie = pelicula
                break

        if not matched_movie:
            continue
        
        # Si se encuentra una pelicula vista entre ambos eventos emocionales
        # se cuenta la transicion emocional asociada a esa pelicula, para detectar 
        # que peliculas estan mas asociadas a que transiciones emocionales
        key = (
            str(matched_movie.get("movie_id", "")),
            matched_movie.get("title") or "",
            emocion_previa.get("emotion", ""),
            emocion_actual.get("emotion", ""),
        )
        transition_counter[key] = transition_counter.get(key, 0) + 1

    items = []
    # Se construye la lista de diccionarios con los datos de las peliculas asociadas a transiciones emocionales y su frecuencia
    for (movie_id, title, from_emotion, to_emotion), count in transition_counter.items():
        items.append(
            {
                "movie_id": movie_id,
                "title": title,
                "from_emotion": from_emotion,
                "to_emotion": to_emotion,
                "count": count,
            }
        )

    items.sort(key=lambda x: x["count"], reverse=True)
    return items[:limit]
