"""
Analisis de sentimientos del texto del usuario. El modelo de transformers se
carga localmente bajo demanda; si no se puede cargar, se degrada a neutral.
"""

from config import EMOTION_MAP, NEGATIVE_EMOTIONS, POSITIVE_EMOTIONS, HF_EMOTION_MODEL


# Coordenadas (valencia, arousal) en [-1, 1] das emocions de Ekman no modelo de
# Russell. Proxectamos a distribucion de emocions sobre estes eixos e
# renormalizamos a [0, 1] para obter valencia e arousal continuos.
RUSSELL_COORDS: dict[str, tuple[float, float]] = {
    # label do modelo: (valencia, arousal) en [-1, 1]
    "joy":      (0.8, 0.5),
    "sadness":  (-0.6, -0.5),
    "fear":     (-0.6, 0.8),
    "anger":    (-0.7, 0.7),
    "surprise": (0.0, 0.6),
    "disgust":  (-0.5, 0.1),
    "others":   (0.0, 0.0),
}

# Coordenada por defecto (neutra) cando a etiqueta non se reconece.
_COORD_NEUTRA: tuple[float, float] = (0.0, 0.0)

# Mapa auxiliar emocion_es -> coordenadas, derivado de EMOTION_MAP.
_COORDS_POR_EMOCION_ES: dict[str, tuple[float, float]] = {
    es: RUSSELL_COORDS[label]
    for label, es in EMOTION_MAP.items()
    if label in RUSSELL_COORDS
}


def _normalizar_a_unidade(valor: float) -> float:
    """Pasa un valor do intervalo [-1, 1] ao intervalo [0, 1]."""
    return max(0.0, min(1.0, (valor + 1.0) / 2.0))


def _coords_por_label(label: str) -> tuple[float, float]:
    return RUSSELL_COORDS.get(str(label or "").strip().lower(), _COORD_NEUTRA)

def mapeo_emocion_valencia(emocion: str) -> str:
    """Devuelve la valencia ("positivo"/"negativo"/"neutro") de una emocion en español."""
    if emocion in POSITIVE_EMOTIONS:
        return "positivo"
    if emocion in NEGATIVE_EMOTIONS:
        return "negativo"
    return "neutro"


_pipeline_emociones = None


def crear_clasificador_emociones():
    """Devuelve None — la carga del modelo se hace bajo demanda en analizar_texto."""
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
    Clasifica el texto y devuelve (resultado, emocion_dominante, valencia), donde
    resultado es la lista de {"label", "score"} ordenada de mayor a menor.
    """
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
    """Arousal en [0, 1] dunha emocion en espanol, dende a sua coordenada de Russell."""
    key = str(emocion_es or "").strip().lower()
    _, arousal = _COORDS_POR_EMOCION_ES.get(key, _COORD_NEUTRA)
    return _normalizar_a_unidade(arousal)


def calculo_arousal(resultado: list[dict], historical_data: list | None = None) -> float:
    """
    Media ponderada do arousal das emocions detectadas, renormalizada a [0, 1]
    (0.5 = neutro). ``historical_data`` mantense por compatibilidade, non se usa.
    """
    if not resultado:
        return 0.5

    arousal_total = 0.0
    suma_scores = 0.0

    for item in resultado:
        label = str(item.get("label", "others") or "others").strip().lower()
        score = float(item.get("score", 0.0) or 0.0)

        _, arousal = _coords_por_label(label)

        arousal_total += score * arousal
        suma_scores += score

    if suma_scores <= 0:
        return 0.5

    arousal_proxectado = arousal_total / suma_scores
    return round(_normalizar_a_unidade(arousal_proxectado), 4)


def calcular_valencia_continua(resultado: list[dict]) -> float:
    """
    Valencia continua en [0, 1] (0 negativa, 0.5 neutra, 1 positiva) como media
    ponderada das emocions detectadas.
    """
    if not resultado:
        return 0.5

    suma_ponderada = 0.0
    suma_scores = 0.0
    for item in resultado:
        label = str(item.get("label", "others") or "others").strip().lower()
        score = float(item.get("score", 0.0) or 0.0)
        valencia, _ = _coords_por_label(label)
        suma_ponderada += score * valencia
        suma_scores += score

    if suma_scores <= 0:
        return 0.5

    valencia_proxectada = suma_ponderada / suma_scores
    return round(_normalizar_a_unidade(valencia_proxectada), 4)


