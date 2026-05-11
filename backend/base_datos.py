"""
Gestión de creación de tablas de la BD SQLite.

Esquema normalizado en BCNF:
  Usuarios              — datos de autenticación
  Peliculas             — catálogo de películas vistas (sin duplicados por usuario)
  Emociones             — registro de eventos emocionales detectados
  Historial_Peliculas   — qué usuario vio qué película, cuándo y con qué emoción
  Ciclo_Recomendacion   — ciclo pre/post recomendación vinculado a una película
"""

from conexion_bd import ConexionBD


def iniciar_historial_usuario() -> None:
    with ConexionBD.instancia().obtener_conexion() as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        # ------------------------------------------------------------------ #
        # Usuarios                                                             #
        # PK: id (UUID)                                                        #
        # FDs: id → todos los atributos                                        #
        # ------------------------------------------------------------------ #
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS Usuarios (
                id            TEXT PRIMARY KEY,
                username      TEXT UNIQUE NOT NULL,
                email         TEXT,
                password_hash TEXT NOT NULL,
                session_token TEXT,
                created_at    TEXT NOT NULL
            )
            """
        )

        # ------------------------------------------------------------------ #
        # Peliculas                                                            #
        # PK: id (IMDb/OMDB id)                                               #
        # FDs: id → titulo, anio, genero, poster_url                          #
        # Entidad independiente — los datos de la película no dependen        #
        # del usuario ni de la sesión.                                        #
        # ------------------------------------------------------------------ #
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS Peliculas (
                id         TEXT PRIMARY KEY,
                titulo     TEXT NOT NULL,
                anio       TEXT,
                genero     TEXT,
                poster_url TEXT
            )
            """
        )

        # ------------------------------------------------------------------ #
        # Emociones                                                            #
        # PK: id (AUTOINCREMENT)                                               #
        # FDs: id → user_id, texto_analizado, emocion, valencia, analizado_en #
        # user_id es FK → Usuarios.id                                         #
        # ------------------------------------------------------------------ #
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS Emociones (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         TEXT NOT NULL,
                texto_analizado TEXT,
                emocion         TEXT NOT NULL,
                valencia        TEXT NOT NULL,
                analizado_en    TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES Usuarios(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_emociones_user_tiempo
            ON Emociones (user_id, analizado_en DESC)
            """
        )

        # ------------------------------------------------------------------ #
        # Historial_Peliculas                                                  #
        # PK: id (AUTOINCREMENT)                                               #
        # FDs: id → user_id, pelicula_id, emocion_id, valoracion,             #
        #           texto_sesion, visto_en                                     #
        # FKs: user_id → Usuarios.id                                          #
        #      pelicula_id → Peliculas.id                                      #
        #      emocion_id → Emociones.id (emoción detectada al ver la peli)   #
        # ------------------------------------------------------------------ #
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS Historial_Peliculas (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id      TEXT NOT NULL,
                pelicula_id  TEXT NOT NULL,
                emocion_id   INTEGER,
                valoracion   REAL,
                texto_sesion TEXT,
                visto_en     TEXT NOT NULL,
                FOREIGN KEY (user_id)     REFERENCES Usuarios(id)   ON DELETE CASCADE,
                FOREIGN KEY (pelicula_id) REFERENCES Peliculas(id)  ON DELETE RESTRICT,
                FOREIGN KEY (emocion_id)  REFERENCES Emociones(id)  ON DELETE SET NULL
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_historial_user_tiempo
            ON Historial_Peliculas (user_id, visto_en DESC)
            """
        )

        # ------------------------------------------------------------------ #
        # Ciclo_Recomendacion                                                  #
        # PK: id (AUTOINCREMENT)                                               #
        # FDs: id → user_id, emocion_pre_id, estrategia, creado_en,           #
        #           pelicula_id, emocion_post_id                               #
        # FKs: user_id → Usuarios.id                                          #
        #      emocion_pre_id  → Emociones.id                                  #
        #      emocion_post_id → Emociones.id                                  #
        #      pelicula_id     → Peliculas.id                                  #
        # ------------------------------------------------------------------ #
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS Ciclo_Recomendacion (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         TEXT NOT NULL,
                emocion_pre_id  INTEGER NOT NULL,
                estrategia      INTEGER NOT NULL,
                creado_en       TEXT NOT NULL,
                pelicula_id     TEXT,
                emocion_post_id INTEGER,
                FOREIGN KEY (user_id)         REFERENCES Usuarios(id)   ON DELETE CASCADE,
                FOREIGN KEY (emocion_pre_id)  REFERENCES Emociones(id)  ON DELETE RESTRICT,
                FOREIGN KEY (emocion_post_id) REFERENCES Emociones(id)  ON DELETE SET NULL,
                FOREIGN KEY (pelicula_id)     REFERENCES Peliculas(id)  ON DELETE SET NULL
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_ciclo_user_tiempo
            ON Ciclo_Recomendacion (user_id, creado_en DESC)
            """
        )

        conn.commit()
