import requests as http_requests

from config import OLLAMA_URL, TEXT_MODEL_NAME


def build_chatbot_response(
    dominant_emotion: str,
    recommendation_mode: str,
    recommendations: list[dict],
    previous_event: dict | None,
    transition_movie: dict | None,
) -> str:
    if recommendation_mode == "diferente":
        mode_text = "Como estas en un estado positivo, te propongo explorar peliculas distintas a tu historial."
    else:
        mode_text = "Como estas en un estado negativo, te propongo peliculas similares a tu historial para mantener una zona conocida."

    if recommendations:
        top_title = recommendations[0].get("title", "una pelicula")
        reco_text = f"Primera sugerencia: {top_title}."
    else:
        reco_text = "No encontre recomendaciones para ese estado emocional en este momento."

    if not previous_event:
        transition_text = "Este es tu primer punto de referencia emocional para analizar transiciones futuras."
    else:
        prev_emotion = previous_event.get("emotion", "neutral")
        if prev_emotion == dominant_emotion:
            transition_text = f"Tu estado se mantiene en {dominant_emotion}."
        else:
            transition_text = f"Detecto una transicion de {prev_emotion} a {dominant_emotion}."

        if transition_movie:
            movie_title = transition_movie.get("title") or transition_movie.get("movie_id", "pelicula marcada")
            transition_text += f" Ultima pelicula vista entre ambos estados: {movie_title}."

    return f"Estado actual: {dominant_emotion}. {mode_text} {reco_text} {transition_text}"


def _build_text_generation_prompt(
    dominant_emotion: str,
    recommendation_mode: str,
    recommendations: list[dict],
    previous_event: dict | None,
    transition_movie: dict | None,
) -> str:
    top_titles = [str(row.get("title", "")).strip() for row in recommendations[:3] if row.get("title")]
    top_titles_text = ", ".join(top_titles) if top_titles else "sin recomendaciones"
    prev_emotion = previous_event.get("emotion") if previous_event else "ninguna"
    transition_movie_title = ""
    if transition_movie:
        transition_movie_title = str(transition_movie.get("title") or transition_movie.get("movie_id") or "").strip()

    return (
        "Eres un asistente de recomendaciones de peliculas. "
        "Redacta una respuesta breve en espanol (maximo 3 frases), clara y empatica. "
        "Incluye estado emocional actual, explicacion de por que el modo de recomendacion es ese, "
        "y menciona una pelicula sugerida si existe. "
        f"Estado actual: {dominant_emotion}. "
        f"Modo: {recommendation_mode}. "
        f"Emocion anterior: {prev_emotion}. "
        f"Peliculas sugeridas: {top_titles_text}. "
        f"Pelicula asociada a transicion: {transition_movie_title or 'ninguna'}."
    )


def generate_chatbot_text(
    dominant_emotion: str,
    recommendation_mode: str,
    recommendations: list[dict],
    previous_event: dict | None,
    transition_movie: dict | None,
) -> tuple[str, str]:
    template_text = build_chatbot_response(
        dominant_emotion=dominant_emotion,
        recommendation_mode=recommendation_mode,
        recommendations=recommendations,
        previous_event=previous_event,
        transition_movie=transition_movie,
    )

    try:
        prompt = _build_text_generation_prompt(
            dominant_emotion=dominant_emotion,
            recommendation_mode=recommendation_mode,
            recommendations=recommendations,
            previous_event=previous_event,
            transition_movie=transition_movie,
        )
        payload = {
            "model": TEXT_MODEL_NAME,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "top_p": 0.9,
                "num_predict": 120,
            },
        }
        res = http_requests.post(OLLAMA_URL, json=payload, timeout=20)
        if res.ok:
            data = res.json()
            generated = str(data.get("response", "")).strip()
            if generated:
                return generated, "ollama"

        print(f"Aviso: Ollama devolvio HTTP {res.status_code}. Se usa plantilla.")
    except Exception as exc:
        print(f"Aviso: fallo generando texto con Ollama ({exc}). Se usa plantilla.")

    return template_text, "template-fallback"
