"""
Facade que orquesta el pipeline completo de analisis emocional y recomendacion.
Desacopla la logica de negocio de las rutas Flask.
"""

from datetime import datetime, timezone

from config import POSITIVE_EMOTIONS
from dao.fachada_dao import FachadaDAO
from modelos_servicios import ContextoEmocional, ResultadoAnalisis
from vo import EmocionVO
from services.chatbot import generar_texto_chatbot
from services.analisis_sentimientos import (
    analizar_texto,
    calcular_valencia_continua,
    calculo_arousal,
    estimar_arousal_emocion_es,
)
from services.recomendacion import recomendar_peliculas, obtener_historial_usuario
from services.calculos import construir_perfil_usuario


class AnalysisService:
    def __init__(self, modelo, movies_df: list[dict], media_global_ratings: float) -> None:
        self._modelo = modelo
        self._movies_df = movies_df
        self._media_global_ratings = media_global_ratings
        self._dao = FachadaDAO.obtener_instancia()

    def analizar(self, texto: str, user_id: str, estrategia: str) -> ResultadoAnalisis:
        momento_analisis = datetime.now(timezone.utc).isoformat()

        # Emoción previa antes de registrar la actual
        emocion_previa_obj = self._dao.emocion.obtener_ultima(user_id)
        emocion_previa_vo = EmocionVO.desde(emocion_previa_obj) if emocion_previa_obj else None

        resultado, emocion_dominante, valencia_dominante = analizar_texto(self._modelo, texto)
        arousal_actual = calculo_arousal(resultado)
        valencia_continua = calcular_valencia_continua(resultado)

        historial_eventos = self._dao.emocion.obtener_por_usuario(user_id=user_id, limit=200)
        historico_arousal = [
            estimar_arousal_emocion_es(e.emocion)
            for e in historial_eventos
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

        # Registrar emoción actual
        emocion_actual = self._dao.emocion.añadir(
            user_id=user_id,
            texto=texto,
            emocion=emocion_dominante,
            valencia=valencia_dominante,
            tiempo=momento_analisis,
        )

        # Crear ciclo vinculado a la emoción recién registrada
        cycle_id = None
        if emocion_actual:
            ciclo = self._dao.ciclo.crear(
                user_id=user_id,
                emocion_pre_id=emocion_actual.id,
                estrategia=modo_recomendacion,
                tiempo_pre=momento_analisis,
            )
            cycle_id = ciclo.id if ciclo else None

        # Película vista entre la emoción previa y la actual
        pelicula_transicion = None
        if emocion_previa_vo:
            hp = self._dao.historial.obtener_entre_fechas(
                user_id=user_id,
                inicio=emocion_previa_vo.analizado_en,
                fin=momento_analisis,
            )
            if hp:
                peli = self._dao.pelicula.obtener_por_id(hp[0].pelicula_id)
                if peli:
                    pelicula_transicion = {
                        "movie_id": peli.id,
                        "title": peli.titulo,
                        "viewed_at": hp[0].visto_en,
                    }

        # VO plano para chatbot (espera dict con claves "emotion" y "analyzed_at")
        emocion_previa_dict = (
            {"emotion": emocion_previa_vo.emocion, "analyzed_at": emocion_previa_vo.analizado_en}
            if emocion_previa_vo else None
        )

        history_rows = obtener_historial_usuario(user_id)
        perfil = construir_perfil_usuario(self._movies_df, history_rows)
        generos_historial = sorted(
            perfil.ranking_generos.keys(),
            key=lambda g: perfil.ranking_generos[g],
        )[:5]

        chatbot_texto, chatbot_fuente = generar_texto_chatbot(
            emocion_dominante=emocion_dominante,
            modo_recomendacion=modo_recomendacion,
            recomendaciones=recomendaciones,
            emocion_previa=emocion_previa_dict,
            pelicula_transicion=pelicula_transicion,
            generos_historial=generos_historial,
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
            emocion_anterior=emocion_previa_vo.emocion if emocion_previa_vo else None,
            modo_recomendacion=modo_recomendacion,
            ciclo_recomendacion_id=cycle_id,
            chatbot_texto=chatbot_texto,
            chatbot_fuente=chatbot_fuente,
            pelicula_transicion=pelicula_transicion,
            recomendaciones=recomendaciones,
        )
