from conexion_bd import ConexionBD
from do import Pelicula

class PeliculaDAO:
    def __init__(self):
        self._bd = ConexionBD.instancia()

    def obtener_conexion(self):
        return self._bd.obtener_conexion()

    def guardar_si_no_existe(self, pelicula_id: str, titulo: str,
                             genero: str | None = None) -> Pelicula:
        with self.obtener_conexion() as con:
            con.execute(
                """INSERT INTO Peliculas (id, titulo, genero)
                   VALUES (?, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET
                       genero = COALESCE(Peliculas.genero, excluded.genero)""",
                (pelicula_id, titulo, genero),
            )
            con.commit()
            row = con.execute(
                "SELECT id, titulo, genero FROM Peliculas WHERE id = ?",
                (pelicula_id,),
            ).fetchone()
        return self._row_a_pelicula(row)

    def obtener_por_id(self, pelicula_id: str) -> Pelicula | None:
        with self.obtener_conexion() as con:
            row = con.execute(
                "SELECT id, titulo, genero FROM Peliculas WHERE id = ?",
                (pelicula_id,),
            ).fetchone()
        if not row:
            return None
        return self._row_a_pelicula(row)

    def buscar_por_titulo(self, texto: str, limit: int = 20) -> list[Pelicula]:
        with self.obtener_conexion() as con:
            rows = con.execute(
                """SELECT id, titulo, genero FROM Peliculas
                   WHERE titulo LIKE ?
                   ORDER BY titulo
                   LIMIT ?""",
                (f"%{texto}%", limit),
            ).fetchall()
        return [self._row_a_pelicula(r) for r in rows]

    def actualizar(self, pelicula_id: str, titulo: str | None = None,
                   genero: str | None = None) -> bool:
        campos = {k: v for k, v in {"titulo": titulo, "genero": genero}.items() if v is not None}
        if not campos:
            return False
        sets = ", ".join(f"{col} = ?" for col in campos)
        valores = list(campos.values()) + [pelicula_id]
        try:
            with self.obtener_conexion() as con:
                con.execute(f"UPDATE Peliculas SET {sets} WHERE id = ?", valores)
                con.commit()
            return True
        except Exception:
            return False

    def _row_a_pelicula(self, row) -> Pelicula:
        return Pelicula(id=row["id"], titulo=row["titulo"], genero=row["genero"])
