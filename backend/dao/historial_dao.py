from conexion_bd import ConexionBD
from do import HistorialPelicula
from vo import PeliculaVistaVO

class HistorialDAO:
    def __init__(self):
        self._bd = ConexionBD.instancia()

    def obtener_conexion(self):
        return self._bd.obtener_conexion()

    def añadir_pelicula(self, user_id: str, pelicula_id: str, emocion_id: int | None,
                        valoracion: float | None, texto: str | None, tiempo: str) -> HistorialPelicula | None:
        try:
            with self.obtener_conexion() as con:
                cur = con.execute(
                    """INSERT INTO Historial_Peliculas
                           (user_id, pelicula_id, emocion_id, valoracion, texto_sesion, visto_en)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (user_id, pelicula_id, emocion_id, valoracion, texto, tiempo),
                )
                con.commit()
            return HistorialPelicula(
                id=cur.lastrowid, user_id=user_id, pelicula_id=pelicula_id,
                emocion_id=emocion_id, valoracion=valoracion,
                texto_sesion=texto, visto_en=tiempo,
            )
        except Exception:
            return None

    def obtener_por_usuario(self, user_id: str, limit: int = 50) -> list[HistorialPelicula]:
        with self.obtener_conexion() as con:
            rows = con.execute(
                """SELECT id, user_id, pelicula_id, emocion_id, valoracion, texto_sesion, visto_en
                   FROM Historial_Peliculas
                   WHERE user_id = ?
                   ORDER BY visto_en DESC
                   LIMIT ?""",
                (user_id, limit),
            ).fetchall()
        return [self._row_a_historial(r) for r in rows]

    def obtener_entre_fechas(self, user_id: str, inicio: str, fin: str) -> list[HistorialPelicula]:
        with self.obtener_conexion() as con:
            rows = con.execute(
                """SELECT id, user_id, pelicula_id, emocion_id, valoracion, texto_sesion, visto_en
                   FROM Historial_Peliculas
                   WHERE user_id = ? AND visto_en >= ? AND visto_en <= ?
                   ORDER BY visto_en DESC""",
                (user_id, inicio, fin),
            ).fetchall()
        return [self._row_a_historial(r) for r in rows]

    def actualizar_valoracion(self, historial_id: int, valoracion: float) -> bool:
        try:
            with self.obtener_conexion() as con:
                con.execute(
                    "UPDATE Historial_Peliculas SET valoracion = ? WHERE id = ?",
                    (valoracion, historial_id),
                )
                con.commit()
            return True
        except Exception:
            return False

    def borrar_por_usuario(self, user_id: str) -> bool:
        try:
            with self.obtener_conexion() as con:
                con.execute("DELETE FROM Historial_Peliculas WHERE user_id = ?", (user_id,))
                con.commit()
            return True
        except Exception:
            return False

    def obtener_vistas_por_usuario(self, user_id: str, limit: int = 50) -> list[PeliculaVistaVO]:
        with self.obtener_conexion() as con:
            rows = con.execute(
                """SELECT h.id, h.user_id, h.pelicula_id, h.valoracion, h.texto_sesion, h.visto_en,
                          p.titulo, e.emocion
                   FROM Historial_Peliculas h
                   LEFT JOIN Peliculas p ON p.id = h.pelicula_id
                   LEFT JOIN Emociones e ON e.id = h.emocion_id
                   WHERE h.user_id = ?
                   ORDER BY h.visto_en DESC
                   LIMIT ?""",
                (user_id, limit),
            ).fetchall()
        return [
            PeliculaVistaVO(
                id=row["id"],
                user_id=row["user_id"],
                movie_id=row["pelicula_id"],
                titulo=row["titulo"] or "",
                emocion=row["emocion"],
                valoracion=row["valoracion"],
                texto_sesion=row["texto_sesion"],
                visto_en=row["visto_en"],
            )
            for row in rows
        ]

    def _row_a_historial(self, row) -> HistorialPelicula:
        return HistorialPelicula(
            id=row["id"], user_id=row["user_id"], pelicula_id=row["pelicula_id"],
            emocion_id=row["emocion_id"], valoracion=row["valoracion"],
            texto_sesion=row["texto_sesion"], visto_en=row["visto_en"],
        )
