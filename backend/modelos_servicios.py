from dataclasses import dataclass, field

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