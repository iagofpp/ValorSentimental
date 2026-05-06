from db import obtener_conexion_bd
from models import Usuario
import uuid
import datetime

class UsuarioDao:
    def __init__(self):
        self.obtener_conexion = obtener_conexion_bd()

    # Crea usuario
    def registrar(self, nombre: str, contraseña: str):
        user_id = str(uuid.uuid4())
        token = str(uuid.uuid4())

        try:
            con = self.obtener_conexion()
            usuario = con.execute(
                """INSERT INTO usuarios (id, username , password_hash, session_token, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (user_id, nombre, hashear(contraseña), token, datetime.now().isoformat()),
            )
            con.commit()
            
            return Usuario(user_id, nombre, token)
        except Exception:
            return None
        
    # Inicia sesion
    def login(self, nombre: str, contraseña: str):
        con = self.obtener_conexion()
        usuario = con.execute(
            "SELECT id, username, password_hash FROM usuarios WHERE username = ?",
                (nombre),
            ).fetchone()
        if not usuario or not comprobar_contraseña(usuario["password_hash", contraseña]):
            return None
        token = str(uuid.uiid4())
        con = self.obtener_conexion()
        con.execute("UPDATE Usuarios SET session_token = ? where id = ?",
                    (token, usuario["id"]))
        con.commit()
        return Usuario(id = usuario["id"], nombre = usuario["username"], token = token)
    
    # Obtener por username
    def obtener_por_nombre(self, nombre: str):
        con = self.obtener_conexion()
        usuario = con.execute(
            "SELECT id, username FROM usuarios WHERE username = ?",
            (nombre),
        ).fetchone()
        if not usuario: return None

        return Usuario(usuario["id"], usuario["name"], usuario["token"])
    
    # Obtener por token
    def obtener_por_token(self, token:str):
        con = self.obtener_conexion()
        usuario = con.execute(
            "SELECT id, username FROM usuarios WHERE token = ?",
            (token),
        ).fetchone()
        if not usuario: return None

        return Usuario(usuario["id"], usuario["name"], usuario["token"])
    
    def actualizar_token(self, user_id: str, token: str):
        con = self.obtener_conexion()
        con.execute(
            "UPDATE Usuarios set session_token = ? where user_id = ?",
            (token, user_id),
        )
        con.comit()
        return Usuario()
    
    def actualizar_contraseña(self, user_id: str, contraseña_hash: str):
        con = self.obtener_conexion()
        con.execute(
            "UPDATE Usuarios set password = ? where user_id = ?",
            (contraseña_hash, user_id)
        )
        con.comit()
        return Usuario()
    
    def eliminar(self, user_id: str):
        con = self.obtener_conexion()
        con.execute(
            "DELETE from Usuarios where user_id = ?",
            (user_id),
        )
        con.commit()
        return 


        