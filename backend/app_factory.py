"""
Crea y configura la app Flask.
Las rutas son delegadores delgados: validan la entrada, llaman al servicio correspondiente y serializan la respuesta.
"""

import dataclasses
from datetime import datetime, timezone

import requests as http_requests
from flask import Flask, jsonify, request
from flask_cors import CORS

from db import iniciar_historial_usuario
from repositories.auth_repository import (
    cambiar_contraseña,
    cerrar_sesion,
    eliminar_cuenta,
    iniciar_sesion,
    registrar_usuario,
)
from repositories.history_repository import (
    añadir_evento_emocional,
    borrar_historial_usuario,
    guardar_estado_posterior,
    obtener_ciclo_recomendacion,
    obtener_peliculas_del_historial,
    obtener_relacion_pelicula_emocion,
    añadir_pelicula_a_historial,
)
from config import OMDB_API_KEY
from services.analysis_service import AnalysisService
from services.emotion_service import analizar_texto, crear_clasificador_emociones
from services.recommender_service import cargar_dataset_movies


_poster_cache: dict[str, str | None] = {}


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

    @app.route("/auth/register", methods=["POST"])
    def register():
        payload = request.json or {}
        username = str(payload.get("username", "")).strip()
        password = str(payload.get("password", "")).strip()
        email = str(payload.get("email", "")).strip()
        if not username or not password:
            return jsonify({"error": "username y password son obligatorios"}), 400
        if len(username) < 3:
            return jsonify({"error": "El usuario debe tener al menos 3 caracteres"}), 400
        if len(password) < 6:
            return jsonify({"error": "La contraseña debe tener al menos 6 caracteres"}), 400
        result = registrar_usuario(username, password, email)
        if not result:
            return jsonify({"error": "El nombre de usuario ya existe"}), 409
        return jsonify(result), 201

    @app.route("/auth/login", methods=["POST"])
    def login():
        payload = request.json or {}
        username = str(payload.get("username", "")).strip()
        password = str(payload.get("password", "")).strip()
        if not username or not password:
            return jsonify({"error": "username y password son obligatorios"}), 400
        result = iniciar_sesion(username, password)
        if not result:
            return jsonify({"error": "Credenciales incorrectas"}), 401
        return jsonify(result)

    @app.route("/auth/logout", methods=["POST"])
    def logout():
        payload = request.json or {}
        token = str(payload.get("token", "")).strip()
        cerrar_sesion(token)
        return jsonify({"ok": True})

    @app.route("/auth/password", methods=["POST"])
    def change_password():
        payload      = request.json or {}
        token        = str(payload.get("token",        "")).strip()
        old_password = str(payload.get("old_password", "")).strip()
        new_password = str(payload.get("new_password", "")).strip()
        if not token or not old_password or not new_password:
            return jsonify({"error": "token, old_password y new_password son obligatorios"}), 400
        if len(new_password) < 6:
            return jsonify({"error": "La nueva contraseña debe tener al menos 6 caracteres"}), 400
        if not cambiar_contraseña(token, old_password, new_password):
            return jsonify({"error": "Contraseña actual incorrecta o sesión inválida"}), 401
        return jsonify({"ok": True})

    @app.route("/auth/account", methods=["DELETE"])
    def delete_account():
        payload = request.json or {}
        token = str(payload.get("token", "")).strip()
        if not token:
            return jsonify({"error": "token es obligatorio"}), 400
        result = eliminar_cuenta(token)
        if not result:
            return jsonify({"error": "Token inválido o cuenta no encontrada"}), 401
        return jsonify({"ok": True, "deleted_user": result["username"]})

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

    @app.route("/poster/<imdb_id>", methods=["GET"])
    def get_poster(imdb_id):
        key = str(imdb_id).strip()
        if not key or key == "0":
            return jsonify({"poster_url": None})

        if key in _poster_cache:
            return jsonify({"poster_url": _poster_cache[key]})

        if not OMDB_API_KEY:
            _poster_cache[key] = None
            return jsonify({"poster_url": None})

        try:
            resp = http_requests.get(
                "https://www.omdbapi.com/",
                params={"i": f"tt{key}", "apikey": OMDB_API_KEY},
                timeout=5,
            )
            poster = resp.json().get("Poster") if resp.ok else None
            url = poster if poster and poster != "N/A" else None
        except Exception:
            url = None

        _poster_cache[key] = url
        return jsonify({"poster_url": url})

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
