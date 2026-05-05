"""
Este archivo se encarga de gestionar la conexion con la BD
así como de crear las tablas iniciales necesarias para almacenar 
el historial de visionado
"""

import sqlite3

from config import HISTORY_DB_PATH


def obtener_conexion_bd() -> sqlite3.Connection:
    """
    Crea la conexión con la base de datos SQLite
    """
    # Cada conexion usa sqlite3.Row para acceder por nombre de columna.
    conn = sqlite3.connect(HISTORY_DB_PATH) # Se conecta a la BD en la ruta configurada
    conn.row_factory = sqlite3.Row # Permite acceder a las filas como diccionarios por nombre de columna
    return conn


def iniciar_historial_usuario() -> None:
    """
    Inicia la BD creando todas las tablas necesarias 
    """
    with obtener_conexion_bd() as conn:
        # Historial de visionado con rating opcional por usuario.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS historial_peliculas (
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
        columns = conn.execute("PRAGMA table_info(historial_peliculas)").fetchall()
        column_names = {row[1] for row in columns}
        if "user_rating" not in column_names:
            conn.execute("ALTER TABLE historial_peliculas ADD COLUMN user_rating REAL")

        # Indices para lecturas frecuentes por usuario + fecha.
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_historial_peliculas_user_viewed_at
            ON historial_peliculas (user_id, viewed_at DESC)
            """
        )
        # Crea una tabla para eventos de emocion detectada con texto analizado.
        # Tiene para los distintos usuarios un registro del texto a analizar, la emocion detectada y cuando se hizo
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS eventos_emociones (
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
            CREATE INDEX IF NOT EXISTS idx_eventos_emociones_user_analyzed_at
            ON eventos_emociones (user_id, analyzed_at DESC)
            """
        )
        # Tabla para ciclos de recomendacion con datos pre y post recomendacion.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ciclos_recomendaciones (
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
            CREATE INDEX IF NOT EXISTS idx_ciclos_recomendaciones_user_created_at
            ON ciclos_recomendaciones (user_id, created_at DESC)
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                email TEXT,
                password_hash TEXT NOT NULL,
                session_token TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
