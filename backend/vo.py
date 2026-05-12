from dataclasses import dataclass

from do import Emocion

@dataclass(frozen=True)
class EmocionVO:
    """Vista plana de una Emocion para transferir entre capas."""
    id: int
    emocion: str
    valencia: str
    analizado_en: str
    texto_analizado: str | None = None

    @staticmethod
    def desde(e: Emocion) -> "EmocionVO":
        return EmocionVO(
            id=e.id,
            emocion=e.emocion,
            valencia=e.valencia,
            analizado_en=e.analizado_en,
            texto_analizado=e.texto_analizado,
        )

@dataclass(frozen=True)
class PeliculaVistaVO:
    """Vista plana de Historial + Pelicula para serializar a JSON."""
    id: int
    user_id: str
    movie_id: str
    titulo: str
    emocion: str | None
    valoracion: float | None
    texto_sesion: str | None
    visto_en: str