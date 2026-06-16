import dataclasses
import re
from datetime import datetime, timezone
from pathlib import Path

import requests as http_requests
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from config import OMDB_API_KEY
from dao.fachada_dao import FachadaDAO
from base_datos import iniciar_historial_usuario
from vo import PeliculaVistaVO
from services.pipeline import AnalysisService
from services.analisis_sentimientos import crear_clasificador_emociones
from services.movielens_service import cargar_dataset_movies


_poster_cache: dict[str, str | None] = {}
_movies_index: dict[str, dict] = {}

_FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"


def _genero_pelicula(movie_id: str) -> str | None:
    row = _movies_index.get(str(movie_id))
    if not row:
        return None
    genres_raw = str(row.get("genres", "") or "").strip()
    return genres_raw if genres_raw and genres_raw != "(no genres listed)" else None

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

_dao = FachadaDAO.obtener_instancia()


def _token_de_peticion() -> str:
    """Obtiene el token de sesión de la cabecera Authorization, el body JSON o la query."""
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth[len("Bearer "):].strip()
        if token:
            return token
    payload = request.get_json(silent=True) or {}
    token = str(payload.get("token", "")).strip()
    if token:
        return token
    return str(request.args.get("token", "")).strip()


def _usuario_autenticado():
    """Devuelve el Usuario asociado al token de la petición, o None si no es válido.

    El user_id se deriva siempre del token (no se confía en el que envíe el
    cliente), garantizando el aislamiento de datos entre usuarios (RNF-01.6).
    """
    token = _token_de_peticion()
    if not token:
        return None
    return _dao.usuario.obtener_por_token(token)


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
    usuario = _dao.usuario.registrar(username, password)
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
    usuario = _dao.usuario.login(username, password)
    if not usuario:
        return jsonify({"error": "Credenciales incorrectas"}), 401
    return jsonify({
        "user_id": usuario.id,
        "username": usuario.username,
        "token": usuario.token,
        "avatar": usuario.avatar,
    })

@app.route("/auth/logout", methods=["POST"])
def logout():
    payload = request.json or {}
    token = str(payload.get("token", "")).strip()
    _dao.usuario.cerrar_sesion(token)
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
    usuario = _dao.usuario.obtener_por_token(token)
    if not usuario:
        return jsonify({"error": "Sesión inválida"}), 401
    if not _dao.usuario.verificar_contraseña(usuario.id, old_password):
        return jsonify({"error": "La contraseña actual es incorrecta"}), 401
    if not _dao.usuario.actualizar_contraseña(usuario.id, new_password):
        return jsonify({"error": "No se pudo actualizar la contraseña"}), 500
    return jsonify({"ok": True})

@app.route("/auth/verify", methods=["POST"])
def verify_token():
    payload = request.json or {}
    token = str(payload.get("token", "")).strip()
    if not token:
        return jsonify({"valid": False}), 400
    usuario = _dao.usuario.obtener_por_token(token)
    if not usuario:
        return jsonify({"valid": False}), 401
    return jsonify({
        "valid": True,
        "user_id": usuario.id,
        "username": usuario.username,
        "avatar": usuario.avatar,
    })


@app.route("/auth/avatar", methods=["POST"])
def update_avatar():
    payload = request.json or {}
    token = str(payload.get("token", "")).strip()
    avatar = payload.get("avatar")
    if not token:
        return jsonify({"error": "token es obligatorio"}), 400

    usuario = _dao.usuario.obtener_por_token(token)
    if not usuario:
        return jsonify({"error": "Sesión inválida"}), 401

    # avatar vacío/None => eliminar la foto de perfil
    if avatar is None or str(avatar).strip() == "":
        avatar_valor: str | None = None
    else:
        avatar_valor = str(avatar).strip()
        if not avatar_valor.startswith("data:image/"):
            return jsonify({"error": "La imagen debe ser un data URL válido"}), 400
        # ~2 MB de margen para el data URL en base64.
        if len(avatar_valor) > 2_000_000:
            return jsonify({"error": "La imagen es demasiado grande"}), 413

    if not _dao.usuario.actualizar_avatar(usuario.id, avatar_valor):
        return jsonify({"error": "No se pudo guardar la imagen"}), 500
    return jsonify({"ok": True, "avatar": avatar_valor})

@app.route("/auth/account", methods=["DELETE"])
def delete_account():
    payload = request.json or {}
    token = str(payload.get("token", "")).strip()
    if not token:
        return jsonify({"error": "token es obligatorio"}), 400
    usuario = _dao.usuario.obtener_por_token(token)
    if not usuario:
        return jsonify({"error": "Token inválido o cuenta no encontrada"}), 401
    # Borrado atómico: historial + emociones + cuenta en una única transacción.
    # Si falla cualquier paso se revierte todo y la cuenta queda intacta.
    if not _dao.eliminar_cuenta_completa(usuario.id):
        return jsonify({"error": "No se pudo eliminar la cuenta; no se realizó ningún cambio"}), 500
    return jsonify({"ok": True, "deleted_user": usuario.username})


# ------------------------------------------------------------------
# Análisis
# ------------------------------------------------------------------

@app.route("/analizar", methods=["POST"])
def analizar():
    usuario = _usuario_autenticado()
    if not usuario:
        return jsonify({"error": "Sesión inválida o token ausente"}), 401
    payload = request.json or {}
    texto = payload.get("texto", "")
    estrategia = str(payload.get("estrategia") or "v1").strip().lower()
    resultado = _analysis_service.analizar(texto, usuario.id, estrategia)
    return jsonify(dataclasses.asdict(resultado))


# ------------------------------------------------------------------
# Historial de visionado
# ------------------------------------------------------------------

@app.route("/historial/visto", methods=["POST"])
def guardar_visto():
    usuario = _usuario_autenticado()
    if not usuario:
        return jsonify({"error": "Sesión inválida o token ausente"}), 401
    payload = request.json or {}
    user_id = usuario.id
    id_pelicula = str(payload.get("id_pelicula") or payload.get("movie_id") or "").strip()

    if not id_pelicula:
        return jsonify({"error": "id_pelicula es obligatorio"}), 400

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

    _dao.pelicula.guardar_si_no_existe(id_pelicula, titulo_pelicula, genero=_genero_pelicula(id_pelicula))

    emocion_id = None
    if emocion_str:
        valencia = "positiva" if emocion_str in ("alegria", "sorpresa") else "negativa"
        emocion_obj = _dao.emocion.añadir(
            user_id=user_id,
            texto=texto,
            emocion=emocion_str,
            valencia=valencia,
            tiempo=momento_visionado,
        )
        emocion_id = emocion_obj.id if emocion_obj else None

    entrada = _dao.historial.añadir_pelicula(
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
    usuario = _usuario_autenticado()
    if not usuario:
        return jsonify({"error": "Sesión inválida o token ausente"}), 401
    user_id = usuario.id

    if request.method == "DELETE":
        deleted = _dao.historial.borrar_por_usuario(user_id)
        return jsonify({"ok": True, "user_id": user_id, "deleted": deleted})

    try:
        limit = int(request.args.get("limit", 30))
    except ValueError:
        limit = 30
    limit = max(1, min(limit, 200))

    vistas = _dao.historial.obtener_vistas_por_usuario(user_id=user_id, limit=limit)
    return jsonify({"items": [dataclasses.asdict(vo) for vo in vistas], "count": len(vistas)})


# ------------------------------------------------------------------
# Catálogo de películas (búsqueda y populares para onboarding)
# ------------------------------------------------------------------

_PRIOR_COUNT = 50  # same as calculos.py

def _puntuacion_bayesiana(row: dict, media_global: float) -> float:
    count = int(row.get("rating_count") or 0)
    mean = float(row.get("rating_mean") or 0.0)
    return ((count * mean) + (_PRIOR_COUNT * media_global)) / (count + _PRIOR_COUNT)


@app.route("/peliculas/populares", methods=["GET"])
def peliculas_populares():
    if not _usuario_autenticado():
        return jsonify({"error": "Sesión inválida o token ausente"}), 401
    try:
        limit = max(1, min(int(request.args.get("limit", 20)), 100))
    except ValueError:
        limit = 20

    scored = [
        {
            "movie_id": str(r.get("movieId", "")).strip(),
            "titulo": str(r.get("title", "")).strip(),
            "genero": str(r.get("genres", "")).strip(),
            "imdb_id": str(r.get("imdb_id", "")).strip(),
            "rating_mean": round(float(r.get("rating_mean") or 0.0), 2),
            "rating_count": int(r.get("rating_count") or 0),
        }
        for r in sorted(
            _movies_df,
            key=lambda r: _puntuacion_bayesiana(r, _media_rating_global),
            reverse=True,
        )[:limit]
    ]
    return jsonify({"items": scored, "count": len(scored)})


@app.route("/peliculas/buscar", methods=["GET"])
def buscar_peliculas():
    if not _usuario_autenticado():
        return jsonify({"error": "Sesión inválida o token ausente"}), 401
    q = str(request.args.get("q", "")).strip().lower()
    if not q or len(q) < 2:
        return jsonify({"error": "El parámetro q debe tener al menos 2 caracteres"}), 400
    try:
        limit = max(1, min(int(request.args.get("limit", 15)), 50))
    except ValueError:
        limit = 15

    coincidencias = [
        r for r in _movies_df
        if q in str(r.get("title", "")).lower()
    ]
    coincidencias.sort(
        key=lambda r: _puntuacion_bayesiana(r, _media_rating_global),
        reverse=True,
    )
    items = [
        {
            "movie_id": str(r.get("movieId", "")).strip(),
            "titulo": str(r.get("title", "")).strip(),
            "genero": str(r.get("genres", "")).strip(),
            "imdb_id": str(r.get("imdb_id", "")).strip(),
            "rating_mean": round(float(r.get("rating_mean") or 0.0), 2),
            "rating_count": int(r.get("rating_count") or 0),
        }
        for r in coincidencias[:limit]
    ]
    return jsonify({"items": items, "count": len(items)})


@app.route("/onboarding/historial", methods=["POST"])
def onboarding_historial():
    """Guarda un lote de películas ya vistas durante el onboarding del registro."""
    usuario = _usuario_autenticado()
    if not usuario:
        return jsonify({"error": "Sesión inválida o token ausente"}), 401
    payload = request.json or {}
    user_id = usuario.id
    peliculas = payload.get("peliculas", [])

    if not isinstance(peliculas, list):
        return jsonify({"error": "peliculas debe ser una lista"}), 400

    from datetime import datetime, timezone
    momento = datetime.now(timezone.utc).isoformat()
    guardadas = 0

    for peli in peliculas:
        movie_id = str(peli.get("movie_id", "")).strip()
        titulo = str(peli.get("titulo", "")).strip()
        if not movie_id:
            continue
        genero = _genero_pelicula(movie_id) or str(peli.get("genero", "")).strip() or None
        rating_raw = peli.get("valoracion")
        valoracion = None
        if rating_raw is not None:
            try:
                v = float(rating_raw)
                valoracion = v if 1.0 <= v <= 5.0 else None
            except (TypeError, ValueError):
                pass
        _dao.pelicula.guardar_si_no_existe(movie_id, titulo, genero=genero)
        entrada = _dao.historial.añadir_pelicula(
            user_id=user_id,
            pelicula_id=movie_id,
            emocion_id=None,
            valoracion=valoracion,
            texto=None,
            tiempo=momento,
        )
        if entrada:
            guardadas += 1

    return jsonify({"ok": True, "guardadas": guardadas}), 201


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


# ------------------------------------------------------------------
# Frontend estático
# ------------------------------------------------------------------

@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def serve_frontend(path):
    if not _FRONTEND_DIST.exists():
        return jsonify({"error": "frontend no disponible"}), 404
    target = _FRONTEND_DIST / path
    if path and target.exists() and target.is_file():
        return send_from_directory(str(_FRONTEND_DIST), path)
    return send_from_directory(str(_FRONTEND_DIST), "index.html")
