from conexion_bd import ConexionBD
from modelos import CicloRecomendacion


class CicloDAO:
    def __init__(self):
        self._bd = ConexionBD.instancia()

    def obtener_conexion(self):
        return self._bd.obtener_conexion()

    def crear(self, user_id: str, emocion_pre_id: int, estrategia: int, tiempo_pre: str) -> CicloRecomendacion | None:
        try:
            with self.obtener_conexion() as con:
                cur = con.execute(
                    """INSERT INTO Ciclo_Recomendacion
                           (user_id, emocion_pre_id, estrategia, creado_en)
                       VALUES (?, ?, ?, ?)""",
                    (user_id, emocion_pre_id, estrategia, tiempo_pre),
                )
                con.commit()
            return CicloRecomendacion(
                id=cur.lastrowid, user_id=user_id,
                emocion_pre_id=emocion_pre_id, estrategia=estrategia,
                creado_en=tiempo_pre, pelicula_id=None, emocion_post_id=None,
            )
        except Exception:
            return None

    def obtener_por_id(self, ciclo_id: int, user_id: str) -> CicloRecomendacion | None:
        with self.obtener_conexion() as con:
            row = con.execute(
                """SELECT id, user_id, emocion_pre_id, estrategia, creado_en,
                          pelicula_id, emocion_post_id
                   FROM Ciclo_Recomendacion
                   WHERE id = ? AND user_id = ?""",
                (ciclo_id, user_id),
            ).fetchone()
        if not row:
            return None
        return self._row_a_ciclo(row)

    def obtener_por_usuario(self, user_id: str, limit: int = 50) -> list[CicloRecomendacion]:
        with self.obtener_conexion() as con:
            rows = con.execute(
                """SELECT id, user_id, emocion_pre_id, estrategia, creado_en,
                          pelicula_id, emocion_post_id
                   FROM Ciclo_Recomendacion
                   WHERE user_id = ?
                   ORDER BY creado_en DESC
                   LIMIT ?""",
                (user_id, limit),
            ).fetchall()
        return [self._row_a_ciclo(r) for r in rows]

    def cerrar_ciclo(self, ciclo_id: int, user_id: str,
                     pelicula_id: str, emocion_post_id: int) -> bool:
        try:
            with self.obtener_conexion() as con:
                con.execute(
                    """UPDATE Ciclo_Recomendacion
                       SET pelicula_id = ?, emocion_post_id = ?
                       WHERE id = ? AND user_id = ?""",
                    (pelicula_id, emocion_post_id, ciclo_id, user_id),
                )
                con.commit()
            return True
        except Exception:
            return False

    def borrar_por_usuario(self, user_id: str) -> bool:
        try:
            with self.obtener_conexion() as con:
                con.execute("DELETE FROM Ciclo_Recomendacion WHERE user_id = ?", (user_id,))
                con.commit()
            return True
        except Exception:
            return False

    def _row_a_ciclo(self, row) -> CicloRecomendacion:
        return CicloRecomendacion(
            id=row["id"], user_id=row["user_id"],
            emocion_pre_id=row["emocion_pre_id"], estrategia=row["estrategia"],
            creado_en=row["creado_en"], pelicula_id=row["pelicula_id"],
            emocion_post_id=row["emocion_post_id"],
        )
