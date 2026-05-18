"""
Este archivo contiene la logica del analisis de sentimientos de los textos introducidos por los usuarios.
Intenta usar la Inference API de HuggingFace; si falla, carga el modelo localmente via transformers.
"""

import requests as http_requests

from config import EMOTION_MAP, NEGATIVE_EMOTIONS, POSITIVE_EMOTIONS, HF_EMOTION_MODEL, HF_TOKEN


AROUSAL_BY_MODEL_LABEL = {
    "surprise": 0.9,
    "anger": 0.85,
    "joy": 0.8,
    "fear": 0.8,
    "disgust": 0.7,
    "others": 0.4,
    "sadness": 0.3,
}

AROUSAL_BY_EMOTION_ES = {
    "sorpresa": 0.9,
    "ira": 0.85,
    "alegria": 0.8,
    "miedo": 0.8,
    "asco": 0.7,
    "neutral": 0.4,
    "tristeza": 0.3,
}

VALENCE_BY_MODEL_LABEL = {
    "joy": 1.0,
    "surprise": 1.0,
    "others": 0.5,
    "sadness": 0.0,
    "anger": 0.0,
    "fear": 0.0,
    "disgust": 0.0,
}

def mapeo_emocion_valencia(emocion: str) -> str:
    """
    Funcion que mapea una emocion puntual a su valencia (positivo, negativo o neutro) segun las listas de emociones positivas y negativas.

    Args: 
        - emocion: Una emocion puntual en español (e.g. "alegria", "tristeza", "ira", etc.)
    Returns:
        - La valencia de la emocion dada, que puede ser "positivo", "negativo" o "neutro".
    """
    
    if emocion in POSITIVE_EMOTIONS:
        return "positivo"
    if emocion in NEGATIVE_EMOTIONS:
        return "negativo"
    return "neutro"


_pipeline_emociones = None

_HF_INFERENCE_API_URL = f"https://router.huggingface.co/hf-inference/models/{HF_EMOTION_MODEL}"


def _analizar_via_api(texto: str) -> list[dict] | None:
    """Llama a la Inference API de HuggingFace. Devuelve la lista de scores o None si falla."""
    if not HF_TOKEN:
        return None
    try:
        res = http_requests.post(
            _HF_INFERENCE_API_URL,
            headers={"Authorization": f"Bearer {HF_TOKEN}"},
            json={"inputs": texto},
            timeout=15,
        )
        res.raise_for_status()
        data = res.json()
        # La API devuelve [[{label, score}, ...]] para clasificacion
        raw = data[0] if isinstance(data, list) and data and isinstance(data[0], list) else data
        if isinstance(raw, list) and raw and "label" in raw[0]:
            return sorted(raw, key=lambda x: x["score"], reverse=True)
    except Exception as exc:
        print(f"Aviso: fallo Inference API de emociones ({exc}). Se prueba modelo local.")
    return None


def crear_clasificador_emociones():
    """Devuelve None — la carga local se hace bajo demanda en analizar_texto si la API falla."""
    return None


def _obtener_pipeline_local():
    """Carga el pipeline local de transformers la primera vez que se necesita."""
    global _pipeline_emociones
    if _pipeline_emociones is None:
        try:
            from transformers import pipeline
            _pipeline_emociones = pipeline(
                "text-classification",
                model=HF_EMOTION_MODEL,
                top_k=None,
            )
            print("Modelo de emociones cargado localmente.")
        except Exception as exc:
            print(f"Aviso: no se pudo cargar el modelo local de emociones ({exc}). Se usara neutral.")
    return _pipeline_emociones


def analizar_texto(modelo, texto: str) -> tuple[list[dict], str, str]:
    """
    Analiza un texto. Primero intenta la Inference API de HuggingFace;
    si falla, usa el modelo local via transformers como fallback.

    Returns:
        - resultado: lista de {"label": ..., "score": ...} ordenada de mayor a menor.
        - emocion_dominante: emocion con mayor score en español.
        - valencia: "positivo", "negativo" o "neutro".
    """
    resultado = _analizar_via_api(texto)

    if resultado is None:
        clf = modelo if modelo is not None else _obtener_pipeline_local()
        try:
            if clf is not None:
                raw = clf(texto)[0]
                resultado = sorted(raw, key=lambda x: x["score"], reverse=True)
            else:
                resultado = [{"label": "others", "score": 1.0}]
        except Exception as exc:
            print(f"Aviso: fallo analisis de emociones local ({exc}). Se usa neutral.")
            resultado = [{"label": "others", "score": 1.0}]

    dominant_model = resultado[0]["label"] if resultado else "others"
    dominant_es = EMOTION_MAP.get(dominant_model, "neutral")
    dominant_valence = mapeo_emocion_valencia(dominant_es)
    return resultado, dominant_es, dominant_valence

def estimar_arousal_emocion_es(emocion_es: str) -> float:
    """
    Estima arousal para una emocion puntual en espanol.
    """
    key = str(emocion_es or "").strip().lower()
    return float(AROUSAL_BY_EMOTION_ES.get(key, AROUSAL_BY_MODEL_LABEL["others"]))


def calculo_arousal(resultado: list[dict], historical_data: list | None = None) -> float:
    """
    Calcula el nivel de arousal (activación) basado en las etiquetas de emoción
    y sus scores, normalizando el resultado en un rango de 0 a 1.

    Args: 
        - resultado: Lista de diccionarios con las emociones detectadas y sus scores, ordenada de mayor a menor score. 
        - historical_data: Lista de diccionarios con el historial de emociones del usuario
    Returns:
        - arousal_final: Un valor entre 0 y 1 que representa el nivel de arousal del texto analizado
    """

    if not resultado:
        return 0.0

    arousal_total = 0.0
    suma_scores = 0.0

    for item in resultado:
        label = str(item.get("label", "others") or "others").strip().lower()
        score = float(item.get("score", 0.0) or 0.0)

        peso = AROUSAL_BY_MODEL_LABEL.get(label, AROUSAL_BY_MODEL_LABEL["others"])

        arousal_total += score * peso
        suma_scores += score

    # Evitar división por cero si todos los scores son 0
    if suma_scores <= 0:
        return 0.0

    # Normalización: 
    # Dado que los pesos máximos están en 0.9, el resultado ya vive 
    # naturalmente en el rango [0, 1]. 
    # Dividimos por la suma de scores para obtener el promedio ponderado.
    arousal_final = arousal_total / suma_scores
    return round(max(0.0, min(1.0, arousal_final)), 4)


def calcular_valencia_continua(resultado: list[dict]) -> float:
    """
    Calcula valencia continua en [0,1] usando toda la distribucion de emociones.
    0: totalmente negativa, 0.5: neutra, 1: totalmente positiva.
    """
    if not resultado:
        return 0.5

    suma_ponderada = 0.0
    suma_scores = 0.0
    for item in resultado:
        label = str(item.get("label", "others") or "others").strip().lower()
        score = float(item.get("score", 0.0) or 0.0)
        peso_valencia = VALENCE_BY_MODEL_LABEL.get(label, 0.5)
        suma_ponderada += score * peso_valencia
        suma_scores += score

    if suma_scores <= 0:
        return 0.5

    valencia = suma_ponderada / suma_scores
    return round(max(0.0, min(1.0, valencia)), 4)


