from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Entidades de dominio (mapeadas 1:1 con tablas)
# ---------------------------------------------------------------------------

@dataclass
class Usuario:
    id: str
    username: str
    token: str


@dataclass
class Pelicula:
    id: str
    titulo: str
    anio: str | None
    genero: str | None
    poster_url: str | None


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


@dataclass
class CicloRecomendacion:
    id: int
    user_id: str
    emocion_pre_id: int
    estrategia: int
    creado_en: str
    pelicula_id: str | None
    emocion_post_id: int | None


# ---------------------------------------------------------------------------
# Value Objects (VOs) — datos de solo lectura que cruzan capas
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Modelos internos de servicios
# ---------------------------------------------------------------------------

@dataclass
class ContextoEmocional:
    emocion_es: str
    arousal_actual: float
    valencia_actual: float
    historico_arousal: list[float] = field(default_factory=list)


@dataclass
class PerfilUsuario:
    peliculas_vistas: set[str] = field(default_factory=set)
    probabilidades_generos: dict[str, float] = field(default_factory=dict)
    contador_generos_gustados: dict = field(default_factory=dict)
    medias_rating_por_genero: dict[str, float] = field(default_factory=dict)
    zona_confort: set[str] = field(default_factory=set)
    ranking_generos: dict[str, int] = field(default_factory=dict)
    tiene_historial: bool = False


@dataclass
class ResultadoAnalisis:
    emociones: list[dict]
    emocion_dominante: str
    valencia_dominante: str
    valencia_continua: float
    arousal_actual: float
    estrategia: str
    debug_recomendacion: dict
    historico_arousal_size: int
    emocion_anterior: str | None
    modo_recomendacion: str
    ciclo_recomendacion_id: int | None
    chatbot_texto: str
    chatbot_fuente: str
    pelicula_transicion: dict | None
    recomendaciones: list[dict]
