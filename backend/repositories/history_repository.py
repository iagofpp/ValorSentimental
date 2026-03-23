from db import get_db_connection


def delete_user_history(user_id: str) -> int:
    with get_db_connection() as conn:
        # Se ejecuta DELETE para borrar historial de visionado del usuario.
        cur = conn.execute(
            """
            DELETE FROM view_history
            WHERE user_id = ?
            """,
            (user_id,),
        )
        conn.commit()
        return int(cur.rowcount or 0)


def get_user_history_rows(user_id: str, limit: int = 200) -> list[dict]:
    with get_db_connection() as conn:
        # Consulta base para perfilar recomendaciones con movie_id y user_rating.
        rows = conn.execute(
            """
            SELECT movie_id, user_rating
            FROM view_history
            WHERE user_id = ?
            ORDER BY viewed_at DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def save_emotion_event(user_id: str, text: str, emotion: str, analyzed_at: str) -> int | None:
    if not user_id:
        return None

    with get_db_connection() as conn:
        # Registro temporal de cada analisis emocional del usuario.
        cur = conn.execute(
            """
            INSERT INTO emotion_events (user_id, text, emotion, analyzed_at)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, text, emotion, analyzed_at),
        )
        conn.commit()
        return cur.lastrowid


def create_recommendation_cycle(
    user_id: str,
    pre_text: str,
    pre_emotion: str,
    pre_valence: str,
    recommendation_mode: str,
    created_at: str,
) -> int | None:
    if not user_id:
        return None

    with get_db_connection() as conn:
        # Se guarda el estado previo a la recomendacion para seguimiento posterior.
        cur = conn.execute(
            """
            INSERT INTO recommendation_cycles (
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


def get_recommendation_cycle(cycle_id: int, user_id: str) -> dict | None:
    with get_db_connection() as conn:
        row = conn.execute(
            """
            SELECT id, user_id, pre_text, pre_emotion, pre_valence, recommendation_mode,
                   created_at, selected_movie_id, selected_movie_title,
                   post_text, post_emotion, post_valence, post_analyzed_at
            FROM recommendation_cycles
            WHERE id = ? AND user_id = ?
            LIMIT 1
            """,
            (cycle_id, user_id),
        ).fetchone()
    return dict(row) if row else None


def save_post_recommendation_state(
    cycle_id: int,
    user_id: str,
    post_text: str,
    post_emotion: str,
    post_valence: str,
    post_analyzed_at: str,
    movie_id: str,
    movie_title: str,
) -> None:
    with get_db_connection() as conn:
        # Actualiza el ciclo con pelicula elegida y estado emocional posterior.
        conn.execute(
            """
            UPDATE recommendation_cycles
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


def get_last_emotion_event(user_id: str) -> dict | None:
    if not user_id:
        return None

    with get_db_connection() as conn:
        row = conn.execute(
            """
            SELECT id, user_id, text, emotion, analyzed_at
            FROM emotion_events
            WHERE user_id = ?
            ORDER BY analyzed_at DESC
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()

    return dict(row) if row else None


def get_last_viewed_between(user_id: str, start_iso: str, end_iso: str) -> dict | None:
    with get_db_connection() as conn:
        row = conn.execute(
            """
            SELECT movie_id, title, viewed_at
            FROM view_history
            WHERE user_id = ?
              AND viewed_at > ?
              AND viewed_at <= ?
            ORDER BY viewed_at DESC
            LIMIT 1
            """,
            (user_id, start_iso, end_iso),
        ).fetchone()

    return dict(row) if row else None


def insert_view_history(
    user_id: str,
    movie_id: str,
    title: str,
    emotion: str,
    user_rating: float | None,
    session_text: str,
    viewed_at: str,
) -> int:
    with get_db_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO view_history (user_id, movie_id, title, emotion, user_rating, session_text, viewed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, movie_id, title, emotion, user_rating, session_text, viewed_at),
        )
        conn.commit()
        return int(cur.lastrowid)


def get_history_items(user_id: str, limit: int) -> list[dict]:
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, user_id, movie_id, title, emotion, user_rating, session_text, viewed_at
            FROM view_history
            WHERE user_id = ?
            ORDER BY viewed_at DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def get_transition_items(user_id: str, limit: int) -> list[dict]:
    with get_db_connection() as conn:
        # Se toman eventos y vistas en orden cronologico para detectar transiciones.
        event_rows = conn.execute(
            """
            SELECT id, user_id, text, emotion, analyzed_at
            FROM emotion_events
            WHERE user_id = ?
            ORDER BY analyzed_at ASC
            LIMIT 500
            """,
            (user_id,),
        ).fetchall()

        view_rows = conn.execute(
            """
            SELECT movie_id, title, viewed_at
            FROM view_history
            WHERE user_id = ?
            ORDER BY viewed_at ASC
            LIMIT 1000
            """,
            (user_id,),
        ).fetchall()

    events = [dict(row) for row in event_rows]
    views = [dict(row) for row in view_rows]

    # (movie_id, title, emocion_origen, emocion_destino) -> conteo.
    transition_counter: dict[tuple[str, str, str, str], int] = {}

    for idx in range(1, len(events)):
        prev_event = events[idx - 1]
        curr_event = events[idx]
        if prev_event.get("emotion") == curr_event.get("emotion"):
            continue

        start = prev_event.get("analyzed_at", "")
        end = curr_event.get("analyzed_at", "")

        matched_movie = None
        for view in reversed(views):
            viewed_at = view.get("viewed_at", "")
            if start < viewed_at <= end:
                matched_movie = view
                break

        if not matched_movie:
            continue

        key = (
            str(matched_movie.get("movie_id", "")),
            matched_movie.get("title") or "",
            prev_event.get("emotion", ""),
            curr_event.get("emotion", ""),
        )
        transition_counter[key] = transition_counter.get(key, 0) + 1

    items = []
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
