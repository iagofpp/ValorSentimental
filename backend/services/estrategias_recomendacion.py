from abc import ABC, abstractmethod

from config import POSITIVE_EMOTIONS
from modelos_servicios import ContextoEmocional, PerfilUsuario
from services.calculos import (
    calcular_pertenencia_zona_confort,
    grado_confort_vector,
    normalizar_valencia_actual,
    obtener_generos_pelicula,
    percentil_desde_cero,
    puntuacion_calidad_personalizada,
    sample_from_ranked,
    valencia_a_factor,
)


class EstrategiaRecomendacion(ABC):
    @abstractmethod
    def recomendar(
        self,
        peliculas_candidatas: list[dict],
        perfil: PerfilUsuario,
        media_global_ratings: float,
        limit: int,
        contexto: ContextoEmocional,
        debug_context: dict | None,
    ) -> list[dict]: ...


class EstrategiaV1(EstrategiaRecomendacion):
    """Clasificador binario: emocion positiva → fuera de zona de confort, negativa → dentro."""

    def recomendar(self, peliculas_candidatas, perfil, media_global_ratings, limit, contexto, debug_context):
        is_positive = contexto.emocion_es in POSITIVE_EMOTIONS

        if is_positive:
            outside = [r for r in peliculas_candidatas if not (obtener_generos_pelicula(r) & perfil.zona_confort)]
            base = outside if outside else peliculas_candidatas
        else:
            inside = [r for r in peliculas_candidatas if obtener_generos_pelicula(r) & perfil.zona_confort]
            base = inside if inside else peliculas_candidatas

        ranked = sorted(base, key=lambda r: puntuacion_calidad_personalizada(r, media_global_ratings, perfil), reverse=True)
        return sample_from_ranked(ranked, limit)


class EstrategiaV2(EstrategiaRecomendacion):
    """Intensidad adaptativa: grado de confort continuo ponderado por calidad."""

    def recomendar(self, peliculas_candidatas, perfil, media_global_ratings, limit, contexto, debug_context):
        is_positive = contexto.emocion_es in POSITIVE_EMOTIONS

        if is_positive:
            outside = [r for r in peliculas_candidatas if not (obtener_generos_pelicula(r) & perfil.zona_confort)]
            base = outside if outside else peliculas_candidatas
            ranked = sorted(
                base,
                key=lambda r: (1.0 - grado_confort_vector(r, perfil.zona_confort))
                              * puntuacion_calidad_personalizada(r, media_global_ratings, perfil),
                reverse=True,
            )
        else:
            inside = [r for r in peliculas_candidatas if obtener_generos_pelicula(r) & perfil.zona_confort]
            base = inside if inside else peliculas_candidatas
            ranked = sorted(
                base,
                key=lambda r: grado_confort_vector(r, perfil.zona_confort)
                              * puntuacion_calidad_personalizada(r, media_global_ratings, perfil),
                reverse=True,
            )

        return sample_from_ranked(ranked, limit)


class EstrategiaV3(EstrategiaRecomendacion):
    """Target de confort continuo: Cd = 0.5 + A * (0.5 - V), donde A es arousal percentilado."""

    def recomendar(self, peliculas_candidatas, perfil, media_global_ratings, limit, contexto, debug_context):
        a = percentil_desde_cero(contexto.arousal_actual, contexto.historico_arousal)

        if isinstance(contexto.valencia_actual, (int, float)):
            v = valencia_a_factor(contexto.valencia_actual)
        else:
            v = valencia_a_factor(normalizar_valencia_actual(contexto.valencia_actual, contexto.emocion_es))

        if 0.45 <= v <= 0.55:
            target_confort = 0.5
        else:
            target_confort = max(0.0, min(1.0, 0.5 + a * (0.5 - v)))

        if debug_context is not None:
            valencia_label = (
                normalizar_valencia_actual(contexto.valencia_actual, contexto.emocion_es)
                if not isinstance(contexto.valencia_actual, (int, float))
                else ("positivo" if v > 0.5 else "negativo" if v < 0.5 else "neutro")
            )
            debug_context["arousal_percentil"] = round(a, 4)
            debug_context["valencia_factor"] = round(v, 4)
            debug_context["target_confort"] = round(target_confort, 4)
            debug_context["valencia_normalizada"] = valencia_label

        ranked = sorted(
            peliculas_candidatas,
            key=lambda peli: (
                1 - abs(calcular_pertenencia_zona_confort(peli, perfil.probabilidades_generos) - target_confort)
            ) * puntuacion_calidad_personalizada(peli, media_global_ratings, perfil),
            reverse=True,
        )
        return sample_from_ranked(ranked, limit)


class EstrategiaFactory:
    _registro: dict[str, type[EstrategiaRecomendacion]] = {
        "v1": EstrategiaV1,
        "v2": EstrategiaV2,
        "v3": EstrategiaV3,
    }

    @classmethod
    def crear(cls, nombre: str) -> EstrategiaRecomendacion:
        clase = cls._registro.get(nombre)
        if clase is None:
            raise ValueError(f"Estrategia desconocida: '{nombre}'. Disponibles: {list(cls._registro)}")
        return clase()

    @classmethod
    def registrar(cls, nombre: str, clase: type[EstrategiaRecomendacion]) -> None:
        cls._registro[nombre] = clase

    @classmethod
    def estrategias_disponibles(cls) -> list[str]:
        return list(cls._registro)
