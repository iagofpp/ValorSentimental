from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Usuario:
    id: str
    name: str
    token: str

@dataclass
class PeliculaVista:
    id: int
    user_id: str
    movie_id: str
    titulo: str
    emocion: str
    valoracion: float | None
    texto: str
    tiempo: str

@dataclass
class Emocion:
    id: int
    user_id: int
    texto: str
    emocion: str
    tiempo: str

@dataclass
class Ciclo:
    id: int
    user_id: str
    texto_pre: str
    texto_post: str
    emocion_pre_: str
    emocion_post: str
    valencia_pre: str
    valencia_post: str
    tiempo_pre: str
    tiempo_post: str
    estrategia: int
    movie_id: str | None
    movie_titulo: str | None
