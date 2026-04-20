"""
Este archivo define la funcion create_app() encargada de crear y configurar la app
cargando los modelos, los datasets y definiendo rutas. 
Contiene los endpoints
"""

from datetime import datetime, timezone
from flask import Flask, jsonify, request
from flask_cors import CORS
from config import POSITIVE_EMOTIONS
from db import iniciar_historial_usuario
from repositories.history_repository import (
    borrar_historial_usuario,
    obtener_peliculas_del_historial,
    añadir_evento_emocional,
    crear_ciclo_recomendacion,
    obtener_ciclo_recomendacion,
    guardar_estado_posterior,
    obtener_ultima_emocion,
    obtener_historial_emocional,
    obtener_pelicula_vista_entre,
    añadir_pelicula_a_historial,
    obtener_relacion_pelicula_emocion,
)
from services.chatbot_service import generar_texto_chatbot
from services.emotion_service import (
    analizar_texto,
    calcular_valencia_continua,
    calculo_arousal,
    crear_clasificador_emociones,
    estimar_arousal_emocion_es,
)
from services.recommender_service import cargar_dataset_movies, recomendar_peliculas


def create_app() -> Flask:
    """
    Funcion que crea y configura la app Flask, cargando el modelo de clasificacion de emociones,
    el dataset de peliculas y definiendo las rutas para analizar texto, hacer seguimiento de recomendaciones y gestionar el historial de peliculas vistas.
    Se inicializa el modelo y el dataset una sola vez al crear la app

    Returns: 
        - La instancia de la app Flask configurada y lista para ejecutar.
    """
    # Crea la aplicacion Flask y habilita CORS para peticiones del frontend.
    app = Flask(__name__)
    CORS(app)

    # Inicializacion unica de modelo, dataset y esquema de base de datos.
    print("Cargando modelo...")
    modelo = crear_clasificador_emociones()

    movies_df, media_rating_global = cargar_dataset_movies()
    iniciar_historial_usuario()
    print(
        f"Listo. Dataset de recomendaciones: {len(movies_df)} peliculas "
        f"(rating global medio={media_rating_global:.3f})"
    )

    @app.route("/analizar", methods=["POST"])
    def analizar():
        """
        Endpoint para analizar el texto del usuario, detectar su emocion dominante, 
        recomendar peliculas en base a esa emocion, y generar una respuesta del chatbot 
        que explique el estado emocional y las recomendaciones dadas.
        """
        # Obtiene texto y usuario del request
        texto = request.json.get("texto", "") # Si no hay se asume vacio
        user_id = str(request.json.get("user_id", "")).strip()
        emocion_previa = obtener_ultima_emocion(user_id)
        momento_analisis = datetime.now(timezone.utc).isoformat()

        # Se analiza el texto y se recomiendan peliculas en base a la emocion dominante detectada.
        resultado, dominant_es, dominant_valence = analizar_texto(modelo, texto)
        arousal_actual = calculo_arousal(resultado)
        valencia_continua = calcular_valencia_continua(resultado)

        historial_eventos = obtener_historial_emocional(user_id=user_id, limit=200)
        historico_arousal = [
            estimar_arousal_emocion_es(str(evento.get("emotion", "")).strip())
            for evento in historial_eventos
            if evento.get("emotion")
        ]

        estrategia = str(request.json.get("estrategia") or "v1").strip().lower()
        debug_reco = {}

        recomendaciones = recomendar_peliculas(
            emotion_es = dominant_es,
            user_id = user_id,
            limit = 5, # Se deben recomendar entre 3 y 5 para no abrumar al usuario
            movies_df = movies_df,
            media_global_ratings = media_rating_global,
            estrategia_recomendacion = estrategia,
            arousal_actual = arousal_actual,
            historico_arousal = historico_arousal,
            valencia_actual = valencia_continua,
            debug_context = debug_reco,
        )
        # Se indica un modo de recomendacion
        recommendation_mode = "diferente" if dominant_es in POSITIVE_EMOTIONS else "similar"

        cycle_id = crear_ciclo_recomendacion(
            user_id = user_id,
            pre_text = texto,
            pre_emotion = dominant_es,
            pre_valence = dominant_valence,
            recommendation_mode = recommendation_mode,
            created_at = momento_analisis,
        )

        # Se añade el evento emocional al historial del usuario para seguimiento futuro.
        añadir_evento_emocional(user_id = user_id, text = texto, emotion = dominant_es, analyzed_at = momento_analisis)

        # Si existe evento anterior, se busca pelicula puente entre ambos estados.
        pelicula_de_transicion = None
        if emocion_previa:
            pelicula_de_transicion = obtener_pelicula_vista_entre(
                user_id = user_id,
                start_iso = emocion_previa.get("momento_analisis", ""),
                end_iso = momento_analisis,
            )

        # Se genera el texto del chatbot explicando 
        chatbot_text, chatbot_source = generar_texto_chatbot(
            emocion_dominante = dominant_es,
            modo_recomendacion = recommendation_mode,
            recomendaciones = recomendaciones,
            emocion_previa = emocion_previa,
            pelicula_transicion = pelicula_de_transicion,
        )

        # Se devuelve toda la informacion relevante al frontend en un JSON para mostrar al usuario.
        return jsonify(
            {
                "emociones": resultado,
                "emocion_dominante": dominant_es,
                "valencia_dominante": dominant_valence,
                "valencia_continua": valencia_continua,
                "arousal_actual": arousal_actual,
                "estrategia": estrategia,
                "debug_recomendacion": debug_reco,
                "historico_arousal_size": len(historico_arousal),
                "emocion_anterior": emocion_previa.get("emotion") if emocion_previa else None,
                "modo_recomendacion": recommendation_mode,
                "ciclo_recomendacion_id": cycle_id,
                "chatbot_texto": chatbot_text,
                "chatbot_fuente": chatbot_source,
                "pelicula_transicion": pelicula_de_transicion,
                "recomendaciones": recomendaciones,
            }
        )

    @app.route("/recomendacion/seguimiento", methods=["POST"])
    def seguimiento_recomendacion():
        """
        Endpoint para seguir las recomendaciones hechas al usuario, capturando su estado emocional 
        posterior a ver las peliculas recomendadas y midiendo cambios emocionales.
        """
        # Se obtiene el payload del request 
        payload = request.json or {}
        # Se obtienen del payload los campos necesarios
        user_id = str(payload.get("user_id", "")).strip() 
        texto_posterior = str(payload.get("texto_post", "")).strip()
        id_pelicula = str(payload.get("id_pelicula") or payload.get("movie_id") or "").strip()
        titulo_pelicula = str(payload.get("title", "")).strip()

        # Se valida que el ciclo de recomendacion exista
        try:
            cycle_id = int(payload.get("ciclo_recomendacion_id", 0))
        except (TypeError, ValueError):
            cycle_id = 0
        
        # Si alguno de los campos no existen se devuelve un error
        if not user_id or not cycle_id or not texto_posterior:
            return jsonify({"error": "user_id, ciclo_recomendacion_id y texto_post son obligatorios"}), 400

        # Se obtiene el ciclo de recomendacion para validar que exista y obtener su emocion previa.
        cycle = obtener_ciclo_recomendacion(cycle_id=cycle_id, user_id=user_id)
        if not cycle:
            return jsonify({"error": "ciclo de recomendacion no encontrado"}), 404

        # Se analiza el texto posterior para detectar emocion y valencia,
        momento_analisis = datetime.now(timezone.utc).isoformat()
        result_post, emocion_posterior, valencia_posterior = analizar_texto(modelo, texto_posterior)

        # Se registra la emocion posterior al visionado en el historial
        añadir_evento_emocional(user_id = user_id, text = texto_posterior, emotion = emocion_posterior, analyzed_at = momento_analisis)
        # Se modifica el ciclo de recomendacion anterior con la informacion posterior
        guardar_estado_posterior(
            cycle_id=cycle_id,
            user_id = user_id,
            post_text = texto_posterior,
            post_emotion = emocion_posterior,
            post_valence = valencia_posterior,
            post_analyzed_at = momento_analisis,
            movie_id = id_pelicula,
            movie_title = titulo_pelicula,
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
        """
        Guarda una pelicula vista junto a su valoracion del usuario en el historial
        """
        # Guarda una pelicula vista junto a su valoracion del usuario.
        payload = request.json or {}
        user_id = str(payload.get("user_id", "")).strip()
        id_pelicula = str(payload.get("id_pelicula") or payload.get("movie_id") or "").strip()

        # Si no existen usuario o pelicula se devuelve un error
        if not user_id or not id_pelicula:
            return jsonify({"error": "user_id y id_pelicula son obligatorios"}), 400

        # Se obtiene el momento actual para registrar cuando se vio la pelicula y se extrae la info del payload
        momento_visionado = datetime.now(timezone.utc).isoformat()
        titulo_pelicula = str(payload.get("title", "")).strip()
        emocion = str(payload.get("emotion", "")).strip()
        texto = str(payload.get("session_text", "")).strip()
        rating_usuario_raw = payload.get("user_rating")
        rating_usuario = None
        # Se valida que la valoracion del usuario sea un numero entre 1 y 5, si no es asi se devuelve un error.
        if rating_usuario_raw is not None and str(rating_usuario_raw).strip() != "":
            try:
                rating_usuario = float(rating_usuario_raw)
            except (TypeError, ValueError):
                return jsonify({"error": "rating_usuario debe ser numerica entre 1 y 5"}), 400
            if rating_usuario < 1 or rating_usuario > 5:
                return jsonify({"error": "rating_usuario debe estar entre 1 y 5"}), 400

        id_pelicula_anadida = añadir_pelicula_a_historial(
            user_id = user_id,
            movie_id = id_pelicula,
            title = titulo_pelicula,
            emotion = emocion,
            user_rating = rating_usuario,
            session_text = texto,
            viewed_at = momento_visionado,
        )

        return jsonify(
            {
                "id": id_pelicula_anadida,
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
        """
        Endpoint encargado de obtener el historial de peliculas vistas por un usuario
        o borrar todo el historial de un usuario segun el metodo HTTP utilizado.
        """
        # GET lista historial; DELETE borra historial del usuario.
        if request.method == "DELETE":
            payload = request.json or {}
            user_id = str(payload.get("user_id", "") or request.args.get("user_id", "")).strip()
            if not user_id:
                return jsonify({"error": "user_id es obligatorio"}), 400
            
            # Se borra el historial y se devuelve un mensaje indicandolo
            deleted = borrar_historial_usuario(user_id)
            return jsonify({"ok": True, "user_id": user_id, "deleted": deleted})

        # En caso de no ser DELETE
        user_id = str(request.args.get("user_id", "")).strip()
        if not user_id:
            return jsonify({"error": "user_id es obligatorio"}), 400

        try:
            limit = int(request.args.get("limit", 30))
        except ValueError:
            limit = 30
        
        limit = max(1, min(limit, 200))
        # Se obtienen las peliculas del historial del usuario con el limite indicado.
        historial = obtener_peliculas_del_historial(user_id=user_id, limit=limit)
        return jsonify({"items": historial, "count": len(historial)})

    @app.route("/historial/transiciones", methods=["GET"])
    def obtener_transiciones():
        """
        Endpoint encargado de obtener peliculas asociadas a cambios emocionales entre eventos
        """
        # Devuelve peliculas asociadas a cambios de emocion entre eventos.
        user_id = str(request.args.get("user_id", "")).strip()
        if not user_id:
            return jsonify({"error": "user_id es obligatorio"}), 400

        try:
            limit = int(request.args.get("limit", 20))
        except ValueError:
            limit = 20

        limit = max(1, min(limit, 100)) # Limite entre 1 y 100 para evitar consultas muy grandes
        # Se obtienen las peliculas asociadas a cambios emocionales entre eventos del historial del usuario.
        items = obtener_relacion_pelicula_emocion(user_id=user_id, limit=limit)
        return jsonify({"items": items, "count": len(items)})

    return app
