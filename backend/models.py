from collections import Counter
from dataclasses import dataclass, field


@dataclass
class PerfilUsuario:
    peliculas_vistas: set[str]
    probabilidades_generos: dict[str, float]
    contador_generos_gustados: Counter
    medias_rating_por_genero: dict[str, float]
    zona_confort: set[str]
    ranking_generos: dict[str, int]
    tiene_historial: bool


@dataclass
class ContextoEmocional:
    emocion_es: str
    arousal_actual: float
    valencia_actual: float | str | None
    historico_arousal: list[float] = field(default_factory=list)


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
