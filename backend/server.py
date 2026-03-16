from pathlib import Path
import csv

from flask import Flask, jsonify, request
from flask_cors import CORS
from transformers import pipeline

app = Flask(__name__)
CORS(app)

EMOTION_MAP = {
    "joy": "alegria",
    "sadness": "tristeza",
    "anger": "ira",
    "fear": "miedo",
    "disgust": "asco",
    "surprise": "sorpresa",
    "others": "neutral",
}


def load_movies_dataset() -> list[dict]:
    root_dir = Path(__file__).resolve().parent.parent
    candidates = [
        root_dir / "data" / "procesado" / "peliculas_100_emociones.csv",
        root_dir / "data" / "procesado" / "peliculas_conocidas.csv",
    ]

    for path in candidates:
        if path.exists():
            with open(path, "r", encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            for row in rows:
                if "estados_emocionales" not in row and "estado_emocional" in row:
                    row["estados_emocionales"] = row.get("estado_emocional", "")
            return rows

    return []


def recommend_movies(emotion_es: str, limit: int = 12) -> list[dict]:
    if not MOVIES_DF:
        return []

    filtered = []
    for row in MOVIES_DF:
        parts = row.get("estados_emocionales", "").split("|")
        if emotion_es in parts:
            filtered.append(row)

    if not filtered:
        return []

    filtered.sort(
        key=lambda r: (
            float(r.get("rating_count", 0) or 0),
            float(r.get("rating_mean", 0) or 0),
        ),
        reverse=True,
    )

    return filtered[:limit]


print("Cargando modelo...")
clf = pipeline(
    "text-classification",
    model="pysentimiento/robertuito-emotion-analysis",
    top_k=None,
    device=-1,
)
MOVIES_DF = load_movies_dataset()
print(f"Listo. Dataset de recomendaciones: {len(MOVIES_DF)} peliculas")


@app.route("/analizar", methods=["POST"])
def analizar():
    texto = request.json.get("texto", "")
    resultado = sorted(clf(texto)[0], key=lambda x: x["score"], reverse=True)

    dominant_model = resultado[0]["label"] if resultado else "others"
    dominant_es = EMOTION_MAP.get(dominant_model, "neutral")
    recomendaciones = recommend_movies(dominant_es, limit=12)

    return jsonify(
        {
            "emociones": resultado,
            "emocion_dominante": dominant_es,
            "recomendaciones": recomendaciones,
        }
    )


if __name__ == "__main__":
    app.run(port=5000)
