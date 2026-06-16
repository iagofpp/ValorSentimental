from dataclasses import dataclass

@dataclass
class Usuario:
    id: str
    username: str
    token: str
    avatar: str | None = None

@dataclass
class Pelicula:
    id: str
    titulo: str
    genero: str | None

@dataclass
class Emocion:
    id: int
    user_id: str
    texto_analizado: str | None
    emocion: str
    valencia: str
    analizado_en: str

@dataclass
class HistorialPelicula:
    id: int
    user_id: str
    pelicula_id: str
    emocion_id: int | None
    valoracion: float | None
    texto_sesion: str | None
    visto_en: str