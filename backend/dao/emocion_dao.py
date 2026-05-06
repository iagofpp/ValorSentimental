from db import obtener_conexion_bd

class EmocionDAO:
    def __init__(self):
        self.obtener_conexion = obtener_conexion_bd()

    def añadir(self, user_id: str, texto: str, emocion: str, tiempo: str):
        con = self.