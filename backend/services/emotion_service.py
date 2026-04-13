"""
Este archivo contiene la logica del analisis de sentimientos de los textos introducidos por los usuarios
"""

from transformers import pipeline

"""
Se tiene EMOTION:MAP para traducir emociones del español al ingles
Se tiene NEGATIVE_EMOTIONS y POSITIVE_EMOTIONS para mapear emociones a valencia (positivo, negativo o neutro)
"""
from config import EMOTION_MAP, NEGATIVE_EMOTIONS, POSITIVE_EMOTIONS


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


def crear_clasificador_emociones():
    """
    Funcion que crea y devuelve el modelo preentrenado de clasificacion de emociones de pysentimiento
    """
   
    return pipeline(
        "text-classification",
        model="pysentimiento/robertuito-emotion-analysis",
        top_k=None,
        device=-1,
    )


def analizar_texto(modelo, texto: str) -> tuple[list[dict], str, str]:
    """
    Funcion que analiza un texto dado con el modelo/clasificador de pysentimiento

    Args:
        - modelo: El modelo de clasificacion de emociones ya cargado (pipeline de HuggingFace).
        - texto: El texto que se desea analizar.    
    Returns:
        - resultado: Lista de diccionarios con las emociones detectadas y sus scores, ordenada de mayor a menor score. Cada diccionario tiene la forma {"label": "alegria", "score": 0.85}.
        - emocion_dominante: La emocion con mayor score, traducida al español (e.g. "alegria", "tristeza", etc.)
        - valencia: La valencia de la emocion dominante, que puede ser "positivo", "negativo" o "neutro".
    """
    # Ordena por score para devolver la emocion dominante en la primera posicion.
    resultado = sorted(modelo(texto)[0], key=lambda x: x["score"], reverse=True)
    dominant_model = resultado[0]["label"] if resultado else "others" # Si no se detecta ninguna usa others como neutral.
    dominant_es = EMOTION_MAP.get(dominant_model, "neutral") # Si no se encuentra en el mapeo, se asume neutral.
    dominant_valence = mapeo_emocion_valencia(dominant_es) # Mapea la emocion dominante a su valencia. Si es positivo, negativo o neutro.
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


