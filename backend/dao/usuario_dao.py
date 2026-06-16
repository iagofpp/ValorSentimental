import uuid
from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from conexion_bd import ConexionBD
from do import Usuario

class UsuarioDao:
    def __init__(self):
        self._bd = ConexionBD.instancia()

    def obtener_conexion(self):
        return self._bd.obtener_conexion()

    def registrar(self, nombre: str, contraseña: str) -> Usuario | None:
        user_id = str(uuid.uuid4())
        token = str(uuid.uuid4())
        created_at = datetime.now(timezone.utc).isoformat()
        try:
            with self.obtener_conexion() as con:
                con.execute(
                    """INSERT INTO Usuarios (id, username, password_hash, session_token, created_at)
                       VALUES (?, ?, ?, ?, ?)""",
                    (user_id, nombre, generate_password_hash(contraseña), token, created_at),
                )
                con.commit()
            return Usuario(id=user_id, username=nombre, token=token)
        except Exception:
            return None

    def login(self, nombre: str, contraseña: str) -> Usuario | None:
        with self.obtener_conexion() as con:
            row = con.execute(
                "SELECT id, username, password_hash, avatar FROM Usuarios WHERE username = ?",
                (nombre,),
            ).fetchone()
        if not row or not check_password_hash(row["password_hash"], contraseña):
            return None
        token = str(uuid.uuid4())
        with self.obtener_conexion() as con:
            con.execute(
                "UPDATE Usuarios SET session_token = ? WHERE id = ?",
                (token, row["id"]),
            )
            con.commit()
        return Usuario(id=row["id"], username=row["username"], token=token, avatar=row["avatar"])

    def obtener_por_id(self, user_id: str) -> Usuario | None:
        with self.obtener_conexion() as con:
            row = con.execute(
                "SELECT id, username, session_token, avatar FROM Usuarios WHERE id = ?",
                (user_id,),
            ).fetchone()
        if not row:
            return None
        return Usuario(id=row["id"], username=row["username"], token=row["session_token"] or "", avatar=row["avatar"])

    def obtener_por_nombre(self, nombre: str) -> Usuario | None:
        with self.obtener_conexion() as con:
            row = con.execute(
                "SELECT id, username, session_token, avatar FROM Usuarios WHERE username = ?",
                (nombre,),
            ).fetchone()
        if not row:
            return None
        return Usuario(id=row["id"], username=row["username"], token=row["session_token"] or "", avatar=row["avatar"])

    def obtener_por_token(self, token: str) -> Usuario | None:
        with self.obtener_conexion() as con:
            row = con.execute(
                "SELECT id, username, session_token, avatar FROM Usuarios WHERE session_token = ?",
                (token,),
            ).fetchone()
        if not row:
            return None
        return Usuario(id=row["id"], username=row["username"], token=row["session_token"], avatar=row["avatar"])

    def actualizar_token(self, user_id: str, token: str) -> bool:
        try:
            with self.obtener_conexion() as con:
                con.execute("UPDATE Usuarios SET session_token = ? WHERE id = ?", (token, user_id))
                con.commit()
            return True
        except Exception:
            return False

    def cerrar_sesion(self, token: str) -> bool:
        try:
            with self.obtener_conexion() as con:
                con.execute("UPDATE Usuarios SET session_token = NULL WHERE session_token = ?", (token,))
                con.commit()
            return True
        except Exception:
            return False

    def verificar_contraseña(self, user_id: str, contraseña: str) -> bool:
        """Comprueba que `contraseña` coincide con el hash almacenado del usuario."""
        with self.obtener_conexion() as con:
            row = con.execute(
                "SELECT password_hash FROM Usuarios WHERE id = ?",
                (user_id,),
            ).fetchone()
        if not row:
            return False
        return check_password_hash(row["password_hash"], contraseña)

    def actualizar_contraseña(self, user_id: str, contraseña_nueva: str) -> bool:
        try:
            with self.obtener_conexion() as con:
                con.execute(
                    "UPDATE Usuarios SET password_hash = ? WHERE id = ?",
                    (generate_password_hash(contraseña_nueva), user_id),
                )
                con.commit()
            return True
        except Exception:
            return False

    def actualizar_avatar(self, user_id: str, avatar: str | None) -> bool:
        try:
            with self.obtener_conexion() as con:
                con.execute(
                    "UPDATE Usuarios SET avatar = ? WHERE id = ?",
                    (avatar, user_id),
                )
                con.commit()
            return True
        except Exception:
            return False

    def eliminar(self, user_id: str) -> bool:
        try:
            with self.obtener_conexion() as con:
                con.execute("DELETE FROM Usuarios WHERE id = ?", (user_id,))
                con.commit()
            return True
        except Exception:
            return False
