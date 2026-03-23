from transformers import pipeline

from config import EMOTION_MAP, NEGATIVE_EMOTIONS, POSITIVE_EMOTIONS


def mapeo_emocion_valencia(emocion: str) -> str:
    # Convierte una emocion puntual a valencia (positivo, negativo o neutro).
    if emocion in POSITIVE_EMOTIONS:
        return "positivo"
    if emocion in NEGATIVE_EMOTIONS:
        return "negativo"
    return "neutro"


def create_emotion_classifier():
    # Modelo local de clasificacion emocional en espanol.
    return pipeline(
        "text-classification",
        model="pysentimiento/robertuito-emotion-analysis",
        top_k=None,
        device=-1,
    )


def analyze_text(clf, texto: str) -> tuple[list[dict], str, str]:
    # Ordena por score para devolver la emocion dominante en la primera posicion.
    resultado = sorted(clf(texto)[0], key=lambda x: x["score"], reverse=True)
    dominant_model = resultado[0]["label"] if resultado else "others"
    dominant_es = EMOTION_MAP.get(dominant_model, "neutral")
    dominant_valence = mapeo_emocion_valencia(dominant_es)
    return resultado, dominant_es, dominant_valence
