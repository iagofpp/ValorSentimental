"""
Configura y expone la app Flask como singleton.
Las rutas son delegadores delgados: validan la entrada, llaman al servicio correspondiente y serializan la respuesta.
"""

import dataclasses
import re
from datetime import datetime, timezone

import requests as http_requests
from flask import Flask, jsonify, request
from flask_cors import CORS

from config import OMDB_API_KEY
from dao.ciclo_dao import CicloDAO
from dao.emocion_dao import EmocionDAO
from dao.historial_dao import HistorialDAO
from dao.pelicula_dao import PeliculaDAO
from dao.usuario_dao import UsuarioDao
from base_datos import iniciar_historial_usuario
from modelos import PeliculaVistaVO
from services.pipeline import AnalysisService
from services.analisis_sentimientos import analizar_texto, crear_clasificador_emociones
from services.recomendacion import cargar_dataset_movies


_poster_cache: dict[str, str | None] = {}
_movies_index: dict[str, dict] = {}  # movieId -> row, built after dataset loads


def _year_from_title(title: str) -> str | None:
    m = re.search(r"\((\d{4})\)\s*$", title or "")
    return m.group(1) if m else None


def _meta_pelicula(movie_id: str) -> tuple[str | None, str | None]:
    """Returns (anio, genero) from the in-memory dataset index."""
    row = _movies_index.get(str(movie_id))
    if not row:
        return None, None
    genres_raw = str(row.get("genres", "") or "").strip()
    genero = genres_raw if genres_raw and genres_raw != "(no genres listed)" else None
    anio = _year_from_title(str(row.get("title", "") or ""))
    return anio, genero

app = Flask(__name__)
CORS(app)

_modelo = crear_clasificador_emociones()  # Carga localmente pysentimiento/robertuito (descarga al primer arranque)
_movies_df, _media_rating_global = cargar_dataset_movies()
_movies_index = {str(r.get("movieId", "")).strip(): r for r in _movies_df}
iniciar_historial_usuario()
print(
    f"Listo. Dataset de recomendaciones: {len(_movies_df)} peliculas "
    f"(rating global medio={_media_rating_global:.3f})"
)

_analysis_service = AnalysisService(_modelo, _movies_df, _media_rating_global)

_usuario_dao = UsuarioDao()
_emocion_dao = EmocionDAO()
_ciclo_dao = CicloDAO()
_historial_dao = HistorialDAO()
_pelicula_dao = PeliculaDAO()


# ------------------------------------------------------------------
# Auth
# ------------------------------------------------------------------

@app.route("/auth/register", methods=["POST"])
def register():
    payload = request.json or {}
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", "")).strip()
    if not username or not password:
        return jsonify({"error": "username y password son obligatorios"}), 400
    if len(username) < 3:
        return jsonify({"error": "El usuario debe tener al menos 3 caracteres"}), 400
    if len(password) < 6:
        return jsonify({"error": "La contraseña debe tener al menos 6 caracteres"}), 400
    usuario = _usuario_dao.registrar(username, password)
    if not usuario:
        return jsonify({"error": "El nombre de usuario ya existe"}), 409
    return jsonify({"user_id": usuario.id, "username": usuario.username, "token": usuario.token}), 201

@app.route("/auth/login", methods=["POST"])
def login():
    payload = request.json or {}
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", "")).strip()
    if not username or not password:
        return jsonify({"error": "username y password son obligatorios"}), 400
    usuario = _usuario_dao.login(username, password)
    if not usuario:
        return jsonify({"error": "Credenciales incorrectas"}), 401
    return jsonify({"user_id": usuario.id, "username": usuario.username, "token": usuario.token})

@app.route("/auth/logout", methods=["POST"])
def logout():
    payload = request.json or {}
    token = str(payload.get("token", "")).strip()
    _usuario_dao.cerrar_sesion(token)
    return jsonify({"ok": True})

@app.route("/auth/password", methods=["POST"])
def change_password():
    payload = request.json or {}
    token = str(payload.get("token", "")).strip()
    old_password = str(payload.get("old_password", "")).strip()
    new_password = str(payload.get("new_password", "")).strip()
    if not token or not old_password or not new_password:
        return jsonify({"error": "token, old_password y new_password son obligatorios"}), 400
    if len(new_password) < 6:
        return jsonify({"error": "La nueva contraseña debe tener al menos 6 caracteres"}), 400
    usuario = _usuario_dao.obtener_por_token(token)
    if not usuario or not _usuario_dao.actualizar_contraseña(usuario.id, new_password):
        return jsonify({"error": "Contraseña actual incorrecta o sesión inválida"}), 401
    return jsonify({"ok": True})

@app.route("/auth/verify", methods=["POST"])
def verify_token():
    payload = request.json or {}
    token = str(payload.get("token", "")).strip()
    if not token:
        return jsonify({"valid": False}), 400
    usuario = _usuario_dao.obtener_por_token(token)
    if not usuario:
        return jsonify({"valid": False}), 401
    return jsonify({"valid": True, "user_id": usuario.id, "username": usuario.username})

@app.route("/auth/account", methods=["DELETE"])
def delete_account():
    payload = request.json or {}
    token = str(payload.get("token", "")).strip()
    if not token:
        return jsonify({"error": "token es obligatorio"}), 400
    usuario = _usuario_dao.obtener_por_token(token)
    if not usuario:
        return jsonify({"error": "Token inválido o cuenta no encontrada"}), 401
    _historial_dao.borrar_por_usuario(usuario.id)
    _emocion_dao.borrar_por_usuario(usuario.id)
    _ciclo_dao.borrar_por_usuario(usuario.id)
    _usuario_dao.eliminar(usuario.id)
    return jsonify({"ok": True, "deleted_user": usuario.username})


# ------------------------------------------------------------------
# Análisis
# ------------------------------------------------------------------

@app.route("/analizar", methods=["POST"])
def analizar():
    payload = request.json or {}
    texto = payload.get("texto", "")
    user_id = str(payload.get("user_id", "")).strip()
    estrategia = str(payload.get("estrategia") or "v1").strip().lower()
    resultado = _analysis_service.analizar(texto, user_id, estrategia)
    return jsonify(dataclasses.asdict(resultado))


# ------------------------------------------------------------------
# Seguimiento de recomendación
# ------------------------------------------------------------------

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

    ciclo = _ciclo_dao.obtener_por_id(cycle_id, user_id)
    if not ciclo:
        return jsonify({"error": "ciclo de recomendacion no encontrado"}), 404

    emocion_pre = _emocion_dao.obtener_por_id(ciclo.emocion_pre_id)

    momento_analisis = datetime.now(timezone.utc).isoformat()
    result_post, emocion_posterior, valencia_posterior = analizar_texto(_modelo, texto_posterior)

    emocion_post_obj = _emocion_dao.añadir(
        user_id=user_id,
        texto=texto_posterior,
        emocion=emocion_posterior,
        valencia=valencia_posterior,
        tiempo=momento_analisis,
    )

    if id_pelicula:
        _anio, _genero = _meta_pelicula(id_pelicula)
        _pelicula_dao.guardar_si_no_existe(id_pelicula, titulo_pelicula, anio=_anio, genero=_genero)
    if emocion_post_obj:
        _ciclo_dao.cerrar_ciclo(
            ciclo_id=cycle_id,
            user_id=user_id,
            pelicula_id=id_pelicula,
            emocion_post_id=emocion_post_obj.id,
        )

    pre_emotion = emocion_pre.emocion if emocion_pre else None
    pre_valence = emocion_pre.valencia if emocion_pre else None

    return jsonify({
        "ciclo_recomendacion_id": cycle_id,
        "id_pelicula": id_pelicula,
        "title": titulo_pelicula,
        "pre_emotion": pre_emotion,
        "pre_valence": pre_valence,
        "post_emotion": emocion_posterior,
        "post_valence": valencia_posterior,
        "cambio_emocional": pre_emotion != emocion_posterior,
        "cambio_valencia": pre_valence != valencia_posterior,
        "emociones_post": result_post,
    })


# ------------------------------------------------------------------
# Historial de visionado
# ------------------------------------------------------------------

@app.route("/historial/visto", methods=["POST"])
def guardar_visto():
    payload = request.json or {}
    user_id = str(payload.get("user_id", "")).strip()
    id_pelicula = str(payload.get("id_pelicula") or payload.get("movie_id") or "").strip()

    if not user_id or not id_pelicula:
        return jsonify({"error": "user_id y id_pelicula son obligatorios"}), 400

    momento_visionado = datetime.now(timezone.utc).isoformat()
    titulo_pelicula = str(payload.get("title", "")).strip()
    emocion_str = str(payload.get("emotion", "")).strip()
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

    _anio, _genero = _meta_pelicula(id_pelicula)
    _pelicula_dao.guardar_si_no_existe(id_pelicula, titulo_pelicula, anio=_anio, genero=_genero)

    emocion_id = None
    if emocion_str:
        valencia = "positiva" if emocion_str in ("alegria", "sorpresa") else "negativa"
        emocion_obj = _emocion_dao.añadir(
            user_id=user_id,
            texto=texto,
            emocion=emocion_str,
            valencia=valencia,
            tiempo=momento_visionado,
        )
        emocion_id = emocion_obj.id if emocion_obj else None

    entrada = _historial_dao.añadir_pelicula(
        user_id=user_id,
        pelicula_id=id_pelicula,
        emocion_id=emocion_id,
        valoracion=rating_usuario,
        texto=texto,
        tiempo=momento_visionado,
    )

    vo = PeliculaVistaVO(
        id=entrada.id if entrada else 0,
        user_id=user_id,
        movie_id=id_pelicula,
        titulo=titulo_pelicula,
        emocion=emocion_str or None,
        valoracion=rating_usuario,
        texto_sesion=texto or None,
        visto_en=momento_visionado,
    )
    return jsonify(dataclasses.asdict(vo)), 201

@app.route("/historial", methods=["GET", "DELETE"])
def obtener_historial():
    if request.method == "DELETE":
        payload = request.json or {}
        user_id = str(payload.get("user_id", "") or request.args.get("user_id", "")).strip()
        if not user_id:
            return jsonify({"error": "user_id es obligatorio"}), 400
        deleted = _historial_dao.borrar_por_usuario(user_id)
        return jsonify({"ok": True, "user_id": user_id, "deleted": deleted})

    user_id = str(request.args.get("user_id", "")).strip()
    if not user_id:
        return jsonify({"error": "user_id es obligatorio"}), 400

    try:
        limit = int(request.args.get("limit", 30))
    except ValueError:
        limit = 30
    limit = max(1, min(limit, 200))

    vistas = _historial_dao.obtener_vistas_por_usuario(user_id=user_id, limit=limit)
    return jsonify({"items": [dataclasses.asdict(vo) for vo in vistas], "count": len(vistas)})


# ------------------------------------------------------------------
# Transiciones emocionales
# ------------------------------------------------------------------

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

    emociones = _emocion_dao.obtener_por_usuario(user_id, limit=500)
    entradas_h = _historial_dao.obtener_por_usuario(user_id, limit=1000)

    peliculas_map: dict[str, str] = {}
    for h in entradas_h:
        if h.pelicula_id not in peliculas_map:
            peli = _pelicula_dao.obtener_por_id(h.pelicula_id)
            peliculas_map[h.pelicula_id] = peli.titulo if peli else ""

    emociones_asc = sorted(emociones, key=lambda e: e.analizado_en)
    historial_asc = sorted(entradas_h, key=lambda h: h.visto_en)

    transition_counter: dict[tuple[str, str, str, str], int] = {}
    for idx in range(1, len(emociones_asc)):
        prev = emociones_asc[idx - 1]
        curr = emociones_asc[idx]
        if prev.emocion == curr.emocion:
            continue
        matched = None
        for h in reversed(historial_asc):
            if prev.analizado_en < h.visto_en <= curr.analizado_en:
                matched = h
                break
        if not matched:
            continue
        key = (matched.pelicula_id, peliculas_map.get(matched.pelicula_id, ""), prev.emocion, curr.emocion)
        transition_counter[key] = transition_counter.get(key, 0) + 1

    items = [
        {"movie_id": mid, "title": title, "from_emotion": fe, "to_emotion": te, "count": cnt}
        for (mid, title, fe, te), cnt in transition_counter.items()
    ]
    items.sort(key=lambda x: x["count"], reverse=True)
    return jsonify({"items": items[:limit], "count": len(items[:limit])})


# ------------------------------------------------------------------
# Poster OMDB
# ------------------------------------------------------------------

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
