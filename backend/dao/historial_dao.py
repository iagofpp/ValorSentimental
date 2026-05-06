from db import obtener_conexion_bd
from models import PeliculaVista, Emocion

class HistorialDAO:
    def __init__(self):
        self.obtener_conexion = obtener_conexion_bd()

    def añadir_pelicula(self, user_id: str, titulo: str, emocion: str, rating: float, texto: str, tiempo: str):
        con = self.obtener_conexion()
        con.execute(
            "INSERT INTO historial_peliculas () "
        )
        con.comit()
        
    def obtener_por_usuario(self, user_id: str):
        con = self.obtener_conexion()
        peliculas = con.execute(
            "SELECT from historial_peliculas WHERE user_id = ?",
            (user_id),
        ).fetchall()

        return [
            PeliculaVista(
                id =  peli["id"], user_id = ["user_id"], movie_id = peli["movie_id"], titulo = peli["title"], emocion = peli["emotion"], valoracion = peli["user_rating"], texto = peli["session_text"], tiempo = peli["viewed_at"],
            ) for peli in peliculas
        ]
