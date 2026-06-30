"""
Genera el texto que muestra el chatbot a partir del estado emocional y las
recomendaciones. Usa Groq como generador principal y una plantilla de respaldo
si la llamada falla.
"""

import requests as http_requests

from config import GROQ_TOKEN, GROQ_TEXT_MODEL, GROQ_CHAT_URL

def construir_respuesta_manual(
    emocion_dominante: str,
    modo_recomendacion: str,
    recomendaciones: list[dict],
) -> str:
    """Respuesta de plantilla cuando no hay generacion por LLM disponible."""
    if modo_recomendacion == "diferente":
        mode_text = "Como estas en un estado positivo, te propongo explorar peliculas distintas a tu historial."
    else:
        mode_text = "Como estas en un estado negativo, te propongo peliculas similares a tu historial para mantener una zona conocida."

    if recomendaciones:
        top_title = recomendaciones[0].get("title", "una pelicula")
        reco_text = f"Primera sugerencia: {top_title}."
    else:
        reco_text = "No encontre recomendaciones para ese estado emocional en este momento."

    return f"Estado actual: {emocion_dominante}. {mode_text} {reco_text}"


def _construir_prompt(
    emocion_dominante: str,
    modo_recomendacion: str,
    recomendaciones: list[dict],
    generos_historial: list[str],
) -> str:
    titulos_peliculas_top = [str(row.get("title", "")).strip() for row in recomendaciones[:3] if row.get("title")]
    titulos_peliculas_top_text = ", ".join(titulos_peliculas_top) if titulos_peliculas_top else "sin recomendaciones"
    generos_text = ", ".join(generos_historial) if generos_historial else "sin historial"

    return (
        "Eres un asistente de recomendaciones de peliculas. "
        "Redacta una respuesta breve en espanol (maximo 2 frases), clara y empatica. "
        "Incluye estado emocional actual, explicacion de por que el modo de recomendacion es ese, "
        "y menciona solo una pelicula sugerida si existe. Si la emocion es negativa se prefieren peliculas conocidas, si es positiva desconocidas. "
        f"Estado actual: {emocion_dominante}. "
        f"Modo: {modo_recomendacion}. "
        f"Generos mas vistos por el usuario: {generos_text}. "
        f"Peliculas sugeridas: {titulos_peliculas_top_text}. "
    )


def generar_texto_chatbot(
    emocion_dominante: str,
    modo_recomendacion: str,
    recomendaciones: list[dict],
    generos_historial: list[str] | None = None,
) -> tuple[str, str]:
    """
    Genera el texto final. Intenta Groq y, si falla, cae en la plantilla de
    construir_respuesta_manual(). Devuelve (texto, fuente).
    """
    respuesta_manual = construir_respuesta_manual(
        emocion_dominante=emocion_dominante,
        modo_recomendacion=modo_recomendacion,
        recomendaciones=recomendaciones,
    )

    try:
        prompt = _construir_prompt(
            emocion_dominante=emocion_dominante,
            modo_recomendacion=modo_recomendacion,
            recomendaciones=recomendaciones,
            generos_historial=generos_historial or [],
        )

        url = GROQ_CHAT_URL
        headers = {
            "Authorization": f"Bearer {GROQ_TOKEN}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": GROQ_TEXT_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 120,
            "temperature": 0.7,
            "top_p": 0.9,
        }
        res = http_requests.post(url, headers=headers, json=payload, timeout=20)
        res.raise_for_status()
        data = res.json()
        generated = str(data["choices"][0]["message"]["content"]).strip() if data.get("choices") else ""
        if generated:
            return generated, "groq"

        print("Aviso: Groq devolvio respuesta vacia. Se usa plantilla.")
    except Exception as exc:
        print(f"Aviso: fallo generando texto con Groq ({exc}). Se usa plantilla.")

    return respuesta_manual, "template-fallback"
