from dao.usuario_dao import UsuarioDao
from dao.pelicula_dao import PeliculaDAO
from dao.emocion_dao import EmocionDAO
from dao.ciclo_dao import CicloDAO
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
        self.ciclo = CicloDAO()
        self.historial = HistorialDAO()
        self._initialized = True

    @staticmethod
    def obtener_instancia():
        """Obtiene la instancia única de la fachada."""
        return FachadaDAO()
