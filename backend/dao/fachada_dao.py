from conexion_bd import ConexionBD
from dao.usuario_dao import UsuarioDao
from dao.pelicula_dao import PeliculaDAO
from dao.emocion_dao import EmocionDAO
from dao.historial_dao import HistorialDAO


class FachadaDAO:
    """Fachada centralizada para acceso a todos los DAO."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.usuario = UsuarioDao()
        self.pelicula = PeliculaDAO()
        self.emocion = EmocionDAO()
        self.historial = HistorialDAO()
        self._initialized = True

    @staticmethod
    def obtener_instancia():
        """Obtiene la instancia única de la fachada."""
        return FachadaDAO()

    def eliminar_cuenta_completa(self, user_id: str) -> bool:
        """Borra en una única transacción el historial, las emociones y la
        cuenta del usuario. Si cualquier paso falla, la transacción se revierte
        por completo (rollback) y la cuenta queda en su estado anterior.

        Devuelve True solo si la transacción se confirmó correctamente.
        """
        con = ConexionBD.instancia().obtener_conexion()
        try:
            # El bloque `with` sobre la conexión hace commit al salir sin error
            # y rollback automático si se lanza una excepción.
            with con:
                con.execute("DELETE FROM Historial_Peliculas WHERE user_id = ?", (user_id,))
                con.execute("DELETE FROM Emociones WHERE user_id = ?", (user_id,))
                con.execute("DELETE FROM Usuarios WHERE id = ?", (user_id,))
            return True
        except Exception:
            return False
        finally:
            con.close()
