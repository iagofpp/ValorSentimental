import sqlite3

from config import HISTORY_DB_PATH


class ConexionBD:
    """Singleton clásico que centraliza el acceso a la conexión SQLite."""

    _instancia: "ConexionBD | None" = None

    def __new__(cls) -> "ConexionBD":
        if cls._instancia is None:
            cls._instancia = super().__new__(cls)
            cls._instancia._db_path = HISTORY_DB_PATH
        return cls._instancia

    @classmethod
    def instancia(cls) -> "ConexionBD":
        return cls()

    def obtener_conexion(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
