"""
Crea y configura la app Flask.
Las rutas son delegadores delgados: validan la entrada, llaman al servicio correspondiente y serializan la respuesta.
"""

import dataclasses
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from flask_cors import CORS

from db import iniciar_historial_usuario
from repositories.history_repository import (
    añadir_evento_emocional,
    borrar_historial_usuario,
    guardar_estado_posterior,
    obtener_ciclo_recomendacion,
    obtener_peliculas_del_historial,
    obtener_relacion_pelicula_emocion,
    añadir_pelicula_a_historial,
)
from services.analysis_service import AnalysisService
from services.emotion_service import analizar_texto, crear_clasificador_emociones
from services.recommender_service import cargar_dataset_movies


def create_app() -> Flask:
    app = Flask(__name__)
    CORS(app)

    print("Cargando modelo...")
    modelo = crear_clasificador_emociones()
    movies_df, media_rating_global = cargar_dataset_movies()
    iniciar_historial_usuario()
    print(
        f"Listo. Dataset de recomendaciones: {len(movies_df)} peliculas "
        f"(rating global medio={media_rating_global:.3f})"
    )

    analysis_service = AnalysisService(modelo, movies_df, media_rating_global)

    @app.route("/analizar", methods=["POST"])
    def analizar():
        payload = request.json or {}
        texto = payload.get("texto", "")
        user_id = str(payload.get("user_id", "")).strip()
        estrategia = str(payload.get("estrategia") or "v1").strip().lower()

        resultado = analysis_service.analizar(texto, user_id, estrategia)
        return jsonify(dataclasses.asdict(resultado))

    @app.route("/recomendacion/seguimiento", methods=["POST"])
    def seguimiento_recomendacion():
        payload = request.json or {}
        user_id = str(payload.get("user_id", "")).strip()
        texto_posterior = str(payload.get("texto_post", "")).strip()
        id_pelicula = str(payload.get("id_pelicula") or payload.get("movie_id") or "").strip()
        titulo_pelicula = str(payload.get("title", "")).strip()

        try:
            cycle_id = int(payload.get("ciclo_recomendacion_id", 0))
        except (TypeError, ValueError):
            cycle_id = 0

        if not user_id or not cycle_id or not texto_posterior:
            return jsonify({"error": "user_id, ciclo_recomendacion_id y texto_post son obligatorios"}), 400

        cycle = obtener_ciclo_recomendacion(cycle_id=cycle_id, user_id=user_id)
        if not cycle:
            return jsonify({"error": "ciclo de recomendacion no encontrado"}), 404

        momento_analisis = datetime.now(timezone.utc).isoformat()
        result_post, emocion_posterior, valencia_posterior = analizar_texto(modelo, texto_posterior)

        añadir_evento_emocional(
            user_id=user_id,
            text=texto_posterior,
            emotion=emocion_posterior,
            analyzed_at=momento_analisis,
        )
        guardar_estado_posterior(
            cycle_id=cycle_id,
            user_id=user_id,
            post_text=texto_posterior,
            post_emotion=emocion_posterior,
            post_valence=valencia_posterior,
            post_analyzed_at=momento_analisis,
            movie_id=id_pelicula,
            movie_title=titulo_pelicula,
        )

        return jsonify(
            {
                "ciclo_recomendacion_id": cycle_id,
                "id_pelicula": id_pelicula,
                "title": titulo_pelicula,
                "pre_emotion": cycle.get("pre_emotion"),
                "pre_valence": cycle.get("pre_valence"),
                "post_emotion": emocion_posterior,
                "post_valence": valencia_posterior,
                "cambio_emocional": cycle.get("pre_emotion") != emocion_posterior,
                "cambio_valencia": cycle.get("pre_valence") != valencia_posterior,
                "emociones_post": result_post,
            }
        )

    @app.route("/historial/visto", methods=["POST"])
    def guardar_visto():
        payload = request.json or {}
        user_id = str(payload.get("user_id", "")).strip()
        id_pelicula = str(payload.get("id_pelicula") or payload.get("movie_id") or "").strip()

        if not user_id or not id_pelicula:
            return jsonify({"error": "user_id y id_pelicula son obligatorios"}), 400

        momento_visionado = datetime.now(timezone.utc).isoformat()
        titulo_pelicula = str(payload.get("title", "")).strip()
        emocion = str(payload.get("emotion", "")).strip()
        texto = str(payload.get("session_text", "")).strip()
        rating_usuario_raw = payload.get("user_rating")
        rating_usuario = None

        if rating_usuario_raw is not None and str(rating_usuario_raw).strip() != "":
            try:
                rating_usuario = float(rating_usuario_raw)
            except (TypeError, ValueError):
                return jsonify({"error": "rating_usuario debe ser numerica entre 1 y 5"}), 400
            if rating_usuario < 1 or rating_usuario > 5:
                return jsonify({"error": "rating_usuario debe estar entre 1 y 5"}), 400

        id_anadida = añadir_pelicula_a_historial(
            user_id=user_id,
            movie_id=id_pelicula,
            title=titulo_pelicula,
            emotion=emocion,
            user_rating=rating_usuario,
            session_text=texto,
            viewed_at=momento_visionado,
        )

        return jsonify(
            {
                "id": id_anadida,
                "user_id": user_id,
                "movie_id": id_pelicula,
                "title": titulo_pelicula,
                "emotion": emocion,
                "user_rating": rating_usuario,
                "session_text": texto,
                "viewed_at": momento_visionado,
                "momento_visionado": momento_visionado,
            }
        ), 201

    @app.route("/historial", methods=["GET", "DELETE"])
    def obtener_historial():
        if request.method == "DELETE":
            payload = request.json or {}
            user_id = str(payload.get("user_id", "") or request.args.get("user_id", "")).strip()
            if not user_id:
                return jsonify({"error": "user_id es obligatorio"}), 400
            deleted = borrar_historial_usuario(user_id)
            return jsonify({"ok": True, "user_id": user_id, "deleted": deleted})

        user_id = str(request.args.get("user_id", "")).strip()
        if not user_id:
            return jsonify({"error": "user_id es obligatorio"}), 400

        try:
            limit = int(request.args.get("limit", 30))
        except ValueError:
            limit = 30
        limit = max(1, min(limit, 200))

        historial = obtener_peliculas_del_historial(user_id=user_id, limit=limit)
        return jsonify({"items": historial, "count": len(historial)})

    @app.route("/historial/transiciones", methods=["GET"])
    def obtener_transiciones():
        user_id = str(request.args.get("user_id", "")).strip()
        if not user_id:
            return jsonify({"error": "user_id es obligatorio"}), 400

        try:
            limit = int(request.args.get("limit", 20))
        except ValueError:
            limit = 20
        limit = max(1, min(limit, 100))

        items = obtener_relacion_pelicula_emocion(user_id=user_id, limit=limit)
        return jsonify({"items": items, "count": len(items)})

    return app
