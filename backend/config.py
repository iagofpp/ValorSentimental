"""
Este archivo contiene rutas, constantes y configuracion como modelos pre-cargados
que se utilizan en varias partes del 
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv(Path(__file__).parent / ".env")

# El directorio raiz del proyecto es /ValorSentimental.
ROOT_DIR = Path(__file__).resolve().parent.parent
# La base de datos de historial se guarda en /ValorSentimental/backend/history.db.
HISTORY_DB_PATH = ROOT_DIR / "backend" / "history.db"

# Se mapean las 6 emociones de Eckman y neutral, para traducir la salida del modelo.
EMOTION_MAP = {
    "joy": "alegria",
    "sadness": "tristeza",
    "anger": "ira",
    "fear": "miedo",
    "disgust": "asco",
    "surprise": "sorpresa",
    "others": "neutral",
}

# Se indican emociones positivas y negativas manualmente.
POSITIVE_EMOTIONS = {"alegria", "sorpresa", "neutral"}
NEGATIVE_EMOTIONS = {"tristeza", "ira", "miedo", "asco"}

# HuggingFace — token en https://huggingface.co/settings/tokens
HF_TOKEN = os.getenv("HF_TOKEN", "")
# Modelo de emociones: cargado localmente via transformers (no usa Inference API)
HF_EMOTION_MODEL = "pysentimiento/robertuito-emotion-analysis"
# Modelo de texto: usa el nuevo router de HuggingFace Inference Providers
HF_TEXT_MODEL = "meta-llama/Llama-3.2-3B-Instruct"
HF_INFERENCE_URL = "https://router.huggingface.co/hf-inference/models"

# Valoracion minima para considerar que al usuario le gusto la pelicula.
LIKE_THRESHOLD = 4.0
# Prior de suavizado para score global (evita sesgo por pocas valoraciones).
GLOBAL_PRIOR_COUNT = 50.0

# OMDB API key — set in environment variable OMDB_API_KEY.
# Free key at https://www.omdbapi.com/apikey.aspx (1000 requests/day)
OMDB_API_KEY = os.getenv("OMDB_API_KEY", "")
