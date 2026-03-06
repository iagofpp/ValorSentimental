from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pysentimiento import create_analyzer

app = FastAPI(title="Sentiment API - robertuito")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Carga del modelo al arrancar (tarda unos segundos la primera vez)
print("⏳ Cargando modelo pysentimiento/robertuito-sentiment-analysis...")
sentiment_analyzer = create_analyzer(task="sentiment", lang="es")
print("✅ Modelo cargado correctamente.")

LABEL_MAP = {
    "POS": "positivo",
    "NEG": "negativo",
    "NEU": "neutro",
}

EMOJI_MAP = {
    "POS": "😊",
    "NEG": "😞",
    "NEU": "😐",
}


class TextRequest(BaseModel):
    text: str


class SentimentResponse(BaseModel):
    label: str          # "POS" | "NEG" | "NEU"
    label_es: str       # "positivo" | "negativo" | "neutro"
    emoji: str
    score: float        # probabilidad de la etiqueta ganadora
    probas: dict        # {"POS": 0.x, "NEG": 0.x, "NEU": 0.x}


@app.get("/")
def root():
    return {"status": "ok", "model": "pysentimiento/robertuito-sentiment-analysis"}


@app.post("/analyze", response_model=SentimentResponse)
def analyze(req: TextRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="El texto no puede estar vacío.")

    result = sentiment_analyzer.predict(req.text)
    label = result.output           # "POS", "NEG" o "NEU"
    probas = result.probas          # {"POS": 0.x, "NEG": 0.x, "NEU": 0.x}

    return SentimentResponse(
        label=label,
        label_es=LABEL_MAP[label],
        emoji=EMOJI_MAP[label],
        score=round(probas[label], 4),
        probas={k: round(v, 4) for k, v in probas.items()},
    )
