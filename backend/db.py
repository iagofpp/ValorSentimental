import sqlite3

from config import HISTORY_DB_PATH


def get_db_connection() -> sqlite3.Connection:
    # Cada conexion usa sqlite3.Row para acceder por nombre de columna.
    conn = sqlite3.connect(HISTORY_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_history_db() -> None:
    with get_db_connection() as conn:
        # Historial de visionado con rating opcional por usuario.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS view_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                movie_id TEXT NOT NULL,
                title TEXT,
                emotion TEXT,
                user_rating REAL,
                session_text TEXT,
                viewed_at TEXT NOT NULL
            )
            """
        )
        # Compatibilidad con BDs existentes creadas sin columna de valoracion.
        columns = conn.execute("PRAGMA table_info(view_history)").fetchall()
        column_names = {row[1] for row in columns}
        if "user_rating" not in column_names:
            conn.execute("ALTER TABLE view_history ADD COLUMN user_rating REAL")

        # Indices para lecturas frecuentes por usuario + fecha.
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_view_history_user_viewed_at
            ON view_history (user_id, viewed_at DESC)
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS emotion_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                text TEXT,
                emotion TEXT NOT NULL,
                analyzed_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_emotion_events_user_analyzed_at
            ON emotion_events (user_id, analyzed_at DESC)
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS recommendation_cycles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                pre_text TEXT,
                pre_emotion TEXT NOT NULL,
                pre_valence TEXT NOT NULL,
                recommendation_mode TEXT NOT NULL,
                created_at TEXT NOT NULL,
                selected_movie_id TEXT,
                selected_movie_title TEXT,
                post_text TEXT,
                post_emotion TEXT,
                post_valence TEXT,
                post_analyzed_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_recommendation_cycles_user_created_at
            ON recommendation_cycles (user_id, created_at DESC)
            """
        )
        conn.commit()
