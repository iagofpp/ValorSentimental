"""
Facade que orquesta el pipeline completo de analisis emocional y recomendacion.
Desacopla la logica de negocio de las rutas Flask.
"""

from datetime import datetime, timezone

from config import POSITIVE_EMOTIONS
from models import ContextoEmocional, ResultadoAnalisis
from repositories.history_repository import (
    añadir_evento_emocional,
    crear_ciclo_recomendacion,
    obtener_historial_emocional,
    obtener_pelicula_vista_entre,
    obtener_ultima_emocion,
)
from services.chatbot_service import generar_texto_chatbot
from services.emotion_service import (
    analizar_texto,
    calcular_valencia_continua,
    calculo_arousal,
    estimar_arousal_emocion_es,
)
from services.recommender_service import recomendar_peliculas


class AnalysisService:
    def __init__(self, modelo, movies_df: list[dict], media_global_ratings: float) -> None:
        self._modelo = modelo
        self._movies_df = movies_df
        self._media_global_ratings = media_global_ratings

    def analizar(self, texto: str, user_id: str, estrategia: str) -> ResultadoAnalisis:
        momento_analisis = datetime.now(timezone.utc).isoformat()
        emocion_previa = obtener_ultima_emocion(user_id)

        resultado, emocion_dominante, valencia_dominante = analizar_texto(self._modelo, texto)
        arousal_actual = calculo_arousal(resultado)
        valencia_continua = calcular_valencia_continua(resultado)

        historial_eventos = obtener_historial_emocional(user_id=user_id, limit=200)
        historico_arousal = [
            estimar_arousal_emocion_es(str(ev.get("emotion", "")).strip())
            for ev in historial_eventos
            if ev.get("emotion")
        ]

        contexto = ContextoEmocional(
            emocion_es=emocion_dominante,
            arousal_actual=arousal_actual,
            valencia_actual=valencia_continua,
            historico_arousal=historico_arousal,
        )

        debug_reco: dict = {}
        recomendaciones = recomendar_peliculas(
            contexto=contexto,
            user_id=user_id,
            limit=5,
            movies_df=self._movies_df,
            media_global_ratings=self._media_global_ratings,
            estrategia_recomendacion=estrategia,
            debug_context=debug_reco,
        )

        modo_recomendacion = "diferente" if emocion_dominante in POSITIVE_EMOTIONS else "similar"

        cycle_id = crear_ciclo_recomendacion(
            user_id=user_id,
            pre_text=texto,
            pre_emotion=emocion_dominante,
            pre_valence=valencia_dominante,
            recommendation_mode=modo_recomendacion,
            created_at=momento_analisis,
        )

        añadir_evento_emocional(
            user_id=user_id,
            text=texto,
            emotion=emocion_dominante,
            analyzed_at=momento_analisis,
        )

        pelicula_transicion = None
        if emocion_previa:
            pelicula_transicion = obtener_pelicula_vista_entre(
                user_id=user_id,
                start_iso=emocion_previa.get("momento_analisis", ""),
                end_iso=momento_analisis,
            )

        chatbot_texto, chatbot_fuente = generar_texto_chatbot(
            emocion_dominante=emocion_dominante,
            modo_recomendacion=modo_recomendacion,
            recomendaciones=recomendaciones,
            emocion_previa=emocion_previa,
            pelicula_transicion=pelicula_transicion,
        )

        return ResultadoAnalisis(
            emociones=resultado,
            emocion_dominante=emocion_dominante,
            valencia_dominante=valencia_dominante,
            valencia_continua=valencia_continua,
            arousal_actual=arousal_actual,
            estrategia=estrategia,
            debug_recomendacion=debug_reco,
            historico_arousal_size=len(historico_arousal),
            emocion_anterior=emocion_previa.get("emotion") if emocion_previa else None,
            modo_recomendacion=modo_recomendacion,
            ciclo_recomendacion_id=cycle_id,
            chatbot_texto=chatbot_texto,
            chatbot_fuente=chatbot_fuente,
            pelicula_transicion=pelicula_transicion,
            recomendaciones=recomendaciones,
        )
