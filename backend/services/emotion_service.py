"""
Este archivo contiene la logica del analisis de sentimientos de los textos introducidos por los usuarios
"""

from transformers import pipeline

"""
Se tiene EMOTION:MAP para traducir emociones del español al ingles
Se tiene NEGATIVE_EMOTIONS y POSITIVE_EMOTIONS para mapear emociones a valencia (positivo, negativo o neutro)
"""
from config import EMOTION_MAP, NEGATIVE_EMOTIONS, POSITIVE_EMOTIONS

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

def calculo_arousal(resultado: list[dict], historical_data: list) -> float:
    """
    
    """

    







