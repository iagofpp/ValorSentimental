from conexion_bd import ConexionBD
from modelos import Emocion


class EmocionDAO:
    def __init__(self):
        self._bd = ConexionBD.instancia()

    def obtener_conexion(self):
        return self._bd.obtener_conexion()

    def añadir(self, user_id: str, texto: str, emocion: str, valencia: str, tiempo: str) -> Emocion | None:
        try:
            with self.obtener_conexion() as con:
                cur = con.execute(
                    """INSERT INTO Emociones (user_id, texto_analizado, emocion, valencia, analizado_en)
                       VALUES (?, ?, ?, ?, ?)""",
                    (user_id, texto, emocion, valencia, tiempo),
                )
                con.commit()
            return Emocion(
                id=cur.lastrowid, user_id=user_id,
                texto_analizado=texto, emocion=emocion,
                valencia=valencia, analizado_en=tiempo,
            )
        except Exception:
            return None

    def obtener_por_usuario(self, user_id: str, limit: int = 50) -> list[Emocion]:
        with self.obtener_conexion() as con:
            rows = con.execute(
                """SELECT id, user_id, texto_analizado, emocion, valencia, analizado_en
                   FROM Emociones
                   WHERE user_id = ?
                   ORDER BY analizado_en DESC
                   LIMIT ?""",
                (user_id, limit),
            ).fetchall()
        return [self._row_a_emocion(r) for r in rows]

    def obtener_ultima(self, user_id: str) -> Emocion | None:
        with self.obtener_conexion() as con:
            row = con.execute(
                """SELECT id, user_id, texto_analizado, emocion, valencia, analizado_en
                   FROM Emociones
                   WHERE user_id = ?
                   ORDER BY analizado_en DESC
                   LIMIT 1""",
                (user_id,),
            ).fetchone()
        if not row:
            return None
        return self._row_a_emocion(row)

    def obtener_por_id(self, emocion_id: int) -> Emocion | None:
        with self.obtener_conexion() as con:
            row = con.execute(
                """SELECT id, user_id, texto_analizado, emocion, valencia, analizado_en
                   FROM Emociones WHERE id = ?""",
                (emocion_id,),
            ).fetchone()
        if not row:
            return None
        return self._row_a_emocion(row)

    def borrar_por_usuario(self, user_id: str) -> bool:
        try:
            with self.obtener_conexion() as con:
                con.execute("DELETE FROM Emociones WHERE user_id = ?", (user_id,))
                con.commit()
            return True
        except Exception:
            return False

    def _row_a_emocion(self, row) -> Emocion:
        return Emocion(
            id=row["id"], user_id=row["user_id"],
            texto_analizado=row["texto_analizado"], emocion=row["emocion"],
            valencia=row["valencia"], analizado_en=row["analizado_en"],
        )
