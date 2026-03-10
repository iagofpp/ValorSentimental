# server.py
from flask import Flask, request, jsonify
from flask_cors import CORS
from transformers import pipeline

app = Flask(__name__)
CORS(app)

print("Cargando modelo...")
clf = pipeline("text-classification", model="pysentimiento/robertuito-emotion-analysis", top_k=None, device=-1)
print("Listo.")

@app.route("/analizar", methods=["POST"])
def analizar():
    texto = request.json.get("texto", "")
    resultado = sorted(clf(texto)[0], key=lambda x: x["score"], reverse=True)
    return jsonify(resultado)

if __name__ == "__main__":
    app.run(port=5000)