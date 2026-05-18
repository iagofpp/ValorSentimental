"""
Motor de recomendaciones de peliculas basado en el estado emocional del usuario y su historial de visualizacion.
Combina calidad global (suavizado bayesiano), similitud de generos y preferencias personales.
Adapta la estrategia segun el estado emocional usando el patron Strategy con EstrategiaFactory.
"""

from dao.fachada_dao import FachadaDAO
from modelos_servicios import ContextoEmocional
from services.estrategias_recomendacion import EstrategiaFactory
from services.calculos import construir_perfil_usuario, recomendar_calidad_aleatoria

_dao = FachadaDAO.obtener_instancia()


def obtener_historial_usuario(user_id: str, limit: int = 200) -> list[dict]:
    entradas = _dao.historial.obtener_por_usuario(user_id, limit=limit)
    return [{"movie_id": h.pelicula_id, "user_rating": h.valoracion} for h in entradas]

def recomendar_peliculas(
    contexto: ContextoEmocional,
    user_id: str,
    limit: int,
    movies_df: list[dict],
    media_global_ratings: float,
    estrategia_recomendacion: str,
    debug_context: dict | None = None,
) -> list[dict]:
    if not movies_df:
        return []

    history_rows = obtener_historial_usuario(user_id) if user_id else []
    perfil = construir_perfil_usuario(movies_df, history_rows)

    peliculas_no_vistas = [r for r in movies_df if str(r.get("movieId", "")).strip() not in perfil.peliculas_vistas]
    peliculas_candidatas = peliculas_no_vistas if peliculas_no_vistas else movies_df

    if not peliculas_candidatas:
        return []

    if not perfil.tiene_historial:
        return recomendar_calidad_aleatoria(peliculas_candidatas, media_global_ratings, limit)

    try:
        estrategia = EstrategiaFactory.crear(estrategia_recomendacion)
    except ValueError:
        return recomendar_calidad_aleatoria(peliculas_candidatas, media_global_ratings, limit)

    return estrategia.recomendar(peliculas_candidatas, perfil, media_global_ratings, limit, contexto, debug_context)
