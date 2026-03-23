from datetime import datetime, timezone

from flask import Flask, jsonify, request
from flask_cors import CORS

from config import POSITIVE_EMOTIONS
from db import init_history_db
from repositories.history_repository import (
    create_recommendation_cycle,
    delete_user_history,
    get_history_items,
    get_last_emotion_event,
    get_last_viewed_between,
    get_recommendation_cycle,
    get_transition_items,
    insert_view_history,
    save_emotion_event,
    save_post_recommendation_state,
)
from services.chatbot_service import generate_chatbot_text
from services.emotion_service import analyze_text, create_emotion_classifier, mapeo_emocion_valencia
from services.recommender_service import cargar_dataset_movies, recommend_movies


def create_app() -> Flask:
    # Crea la aplicacion Flask y habilita CORS para peticiones del frontend.
    app = Flask(__name__)
    CORS(app)

    # Inicializacion unica de modelo, dataset y esquema de base de datos.
    print("Cargando modelo...")
    clf = create_emotion_classifier()

    movies_df, global_rating_mean = cargar_dataset_movies()
    init_history_db()
    print(
        f"Listo. Dataset de recomendaciones: {len(movies_df)} peliculas "
        f"(rating global medio={global_rating_mean:.3f})"
    )

    @app.route("/analizar", methods=["POST"])
    def analizar():
        # Flujo principal: clasificar emocion y devolver recomendaciones.
        texto = request.json.get("texto", "")
        user_id = str(request.json.get("user_id", "")).strip()
        previous_event = get_last_emotion_event(user_id)
        analyzed_at = datetime.now(timezone.utc).isoformat()

        resultado, dominant_es, dominant_valence = analyze_text(clf, texto)
        recomendaciones = recommend_movies(
            emotion_es=dominant_es,
            user_id=user_id,
            limit=12,
            movies_df=movies_df,
            global_rating_mean=global_rating_mean,
        )
        recommendation_mode = "diferente" if dominant_es in POSITIVE_EMOTIONS else "similar"

        cycle_id = create_recommendation_cycle(
            user_id=user_id,
            pre_text=texto,
            pre_emotion=dominant_es,
            pre_valence=dominant_valence,
            recommendation_mode=recommendation_mode,
            created_at=analyzed_at,
        )

        save_emotion_event(user_id=user_id, text=texto, emotion=dominant_es, analyzed_at=analyzed_at)

        # Si existe evento anterior, se busca pelicula puente entre ambos estados.
        transition_movie = None
        if previous_event:
            transition_movie = get_last_viewed_between(
                user_id=user_id,
                start_iso=previous_event.get("analyzed_at", ""),
                end_iso=analyzed_at,
            )

        chatbot_text, chatbot_source = generate_chatbot_text(
            dominant_emotion=dominant_es,
            recommendation_mode=recommendation_mode,
            recommendations=recomendaciones,
            previous_event=previous_event,
            transition_movie=transition_movie,
        )

        return jsonify(
            {
                "emociones": resultado,
                "emocion_dominante": dominant_es,
                "valencia_dominante": dominant_valence,
                "emocion_anterior": previous_event.get("emotion") if previous_event else None,
                "modo_recomendacion": recommendation_mode,
                "ciclo_recomendacion_id": cycle_id,
                "chatbot_texto": chatbot_text,
                "chatbot_fuente": chatbot_source,
                "pelicula_transicion": transition_movie,
                "recomendaciones": recomendaciones,
            }
        )

    @app.route("/recomendacion/seguimiento", methods=["POST"])
    def seguimiento_recomendacion():
        # Captura estado post-visionado para medir cambio emocional.
        payload = request.json or {}
        user_id = str(payload.get("user_id", "")).strip()
        post_text = str(payload.get("texto_post", "")).strip()
        movie_id = str(payload.get("movie_id", "")).strip()
        movie_title = str(payload.get("title", "")).strip()

        try:
            cycle_id = int(payload.get("ciclo_recomendacion_id", 0))
        except (TypeError, ValueError):
            cycle_id = 0

        if not user_id or not cycle_id or not post_text:
            return jsonify({"error": "user_id, ciclo_recomendacion_id y texto_post son obligatorios"}), 400

        cycle = get_recommendation_cycle(cycle_id=cycle_id, user_id=user_id)
        if not cycle:
            return jsonify({"error": "ciclo de recomendacion no encontrado"}), 404

        analyzed_at = datetime.now(timezone.utc).isoformat()
        result_post, post_emotion, post_valence = analyze_text(clf, post_text)

        save_emotion_event(user_id=user_id, text=post_text, emotion=post_emotion, analyzed_at=analyzed_at)
        save_post_recommendation_state(
            cycle_id=cycle_id,
            user_id=user_id,
            post_text=post_text,
            post_emotion=post_emotion,
            post_valence=post_valence,
            post_analyzed_at=analyzed_at,
            movie_id=movie_id,
            movie_title=movie_title,
        )

        return jsonify(
            {
                "ciclo_recomendacion_id": cycle_id,
                "movie_id": movie_id,
                "title": movie_title,
                "pre_emotion": cycle.get("pre_emotion"),
                "pre_valence": cycle.get("pre_valence"),
                "post_emotion": post_emotion,
                "post_valence": post_valence,
                "cambio_emocional": cycle.get("pre_emotion") != post_emotion,
                "cambio_valencia": cycle.get("pre_valence") != post_valence,
                "emociones_post": result_post,
            }
        )

    @app.route("/historial/visto", methods=["POST"])
    def guardar_visto():
        # Guarda una pelicula vista junto a su valoracion del usuario.
        payload = request.json or {}
        user_id = str(payload.get("user_id", "")).strip()
        movie_id = str(payload.get("movie_id", "")).strip()

        if not user_id or not movie_id:
            return jsonify({"error": "user_id y movie_id son obligatorios"}), 400

        viewed_at = datetime.now(timezone.utc).isoformat()
        title = str(payload.get("title", "")).strip()
        emotion = str(payload.get("emotion", "")).strip()
        session_text = str(payload.get("session_text", "")).strip()
        user_rating_raw = payload.get("user_rating")
        user_rating = None
        if user_rating_raw is not None and str(user_rating_raw).strip() != "":
            try:
                user_rating = float(user_rating_raw)
            except (TypeError, ValueError):
                return jsonify({"error": "user_rating debe ser numerica entre 1 y 5"}), 400
            if user_rating < 1 or user_rating > 5:
                return jsonify({"error": "user_rating debe estar entre 1 y 5"}), 400

        inserted_id = insert_view_history(
            user_id=user_id,
            movie_id=movie_id,
            title=title,
            emotion=emotion,
            user_rating=user_rating,
            session_text=session_text,
            viewed_at=viewed_at,
        )

        return jsonify(
            {
                "id": inserted_id,
                "user_id": user_id,
                "movie_id": movie_id,
                "title": title,
                "emotion": emotion,
                "user_rating": user_rating,
                "session_text": session_text,
                "viewed_at": viewed_at,
            }
        ), 201

    @app.route("/historial", methods=["GET", "DELETE"])
    def obtener_historial():
        # GET lista historial; DELETE borra historial del usuario.
        if request.method == "DELETE":
            payload = request.json or {}
            user_id = str(payload.get("user_id", "") or request.args.get("user_id", "")).strip()
            if not user_id:
                return jsonify({"error": "user_id es obligatorio"}), 400

            deleted = delete_user_history(user_id)
            return jsonify({"ok": True, "user_id": user_id, "deleted": deleted})

        user_id = str(request.args.get("user_id", "")).strip()
        if not user_id:
            return jsonify({"error": "user_id es obligatorio"}), 400

        try:
            limit = int(request.args.get("limit", 30))
        except ValueError:
            limit = 30

        limit = max(1, min(limit, 200))
        historial = get_history_items(user_id=user_id, limit=limit)
        return jsonify({"items": historial, "count": len(historial)})

    @app.route("/historial/transiciones", methods=["GET"])
    def obtener_transiciones():
        # Devuelve peliculas asociadas a cambios de emocion entre eventos.
        user_id = str(request.args.get("user_id", "")).strip()
        if not user_id:
            return jsonify({"error": "user_id es obligatorio"}), 400

        try:
            limit = int(request.args.get("limit", 20))
        except ValueError:
            limit = 20

        limit = max(1, min(limit, 100))
        items = get_transition_items(user_id=user_id, limit=limit)
        return jsonify({"items": items, "count": len(items)})

    return app
