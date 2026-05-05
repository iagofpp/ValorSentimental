import uuid
from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from db import obtener_conexion_bd


def registrar_usuario(username: str, password: str, email: str = "") -> dict | None:
    user_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    password_hash = generate_password_hash(password)
    token = str(uuid.uuid4())
    try:
        with obtener_conexion_bd() as conn:
            conn.execute(
                """INSERT INTO usuarios (id, username, email, password_hash, session_token, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (user_id, username, email, password_hash, token, created_at),
            )
            conn.commit()
        return {"user_id": user_id, "username": username, "token": token}
    except Exception:
        return None


def iniciar_sesion(username: str, password: str) -> dict | None:
    with obtener_conexion_bd() as conn:
        row = conn.execute(
            "SELECT id, username, password_hash FROM usuarios WHERE username = ?",
            (username,),
        ).fetchone()
    if not row or not check_password_hash(row["password_hash"], password):
        return None
    token = str(uuid.uuid4())
    with obtener_conexion_bd() as conn:
        conn.execute("UPDATE usuarios SET session_token = ? WHERE id = ?", (token, row["id"]))
        conn.commit()
    return {"user_id": row["id"], "username": row["username"], "token": token}


def obtener_usuario_por_token(token: str) -> dict | None:
    if not token:
        return None
    with obtener_conexion_bd() as conn:
        row = conn.execute(
            "SELECT id, username FROM usuarios WHERE session_token = ?",
            (token,),
        ).fetchone()
    return dict(row) if row else None


def cerrar_sesion(token: str) -> None:
    if not token:
        return
    with obtener_conexion_bd() as conn:
        conn.execute("UPDATE usuarios SET session_token = NULL WHERE session_token = ?", (token,))
        conn.commit()


def cambiar_contraseña(token: str, old_password: str, new_password: str) -> bool:
    user = obtener_usuario_por_token(token)
    if not user:
        return False
    with obtener_conexion_bd() as conn:
        row = conn.execute(
            "SELECT password_hash FROM usuarios WHERE id = ?", (user["id"],)
        ).fetchone()
    if not row or not check_password_hash(row["password_hash"], old_password):
        return False
    with obtener_conexion_bd() as conn:
        conn.execute(
            "UPDATE usuarios SET password_hash = ? WHERE id = ?",
            (generate_password_hash(new_password), user["id"]),
        )
        conn.commit()
    return True


def eliminar_cuenta(token: str) -> dict | None:
    user = obtener_usuario_por_token(token)
    if not user:
        return None
    user_id = user["id"]
    with obtener_conexion_bd() as conn:
        conn.execute("DELETE FROM historial_peliculas WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM eventos_emociones WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM ciclos_recomendaciones WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM usuarios WHERE id = ?", (user_id,))
        conn.commit()
    return user
