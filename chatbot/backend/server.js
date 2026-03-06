const express = require("express");
const cors = require("cors");

const app = express();
const PORT = 3001;
const SENTIMENT_API = "http://localhost:8000";

app.use(cors());
app.use(express.json());

// ── Analiza el texto llamando a la API Python ────────────────────────────────
async function analyzeSentiment(text) {
  try {
    const response = await fetch(`${SENTIMENT_API}/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    if (!response.ok) return null;
    return await response.json();
  } catch {
    return null;
  }
}

// ── Genera la respuesta del bot basándose en el sentimiento ──────────────────
function buildBotReply(message, sentiment) {
  if (!sentiment) {
    return "Lo siento, el servicio de análisis emocional no está disponible ahora mismo.";
  }

  const { label, label_es, score, emoji } = sentiment;
  const pct = Math.round(score * 100);

  const openers = {
    POS: [
      "¡Me alegra que estés bien!",
      "¡Qué positivo!",
      "Genial, se nota el buen ánimo 😊",
    ],
    NEG: [
      "Vaya, parece que no estás pasando un buen momento.",
      "Lamento escuchar eso.",
      "Entiendo que puede ser frustrante.",
    ],
    NEU: [
      "Entendido.",
      "De acuerdo.",
      "Gracias por compartirlo.",
    ],
  };

  const opener = openers[label][Math.floor(Math.random() * openers[label].length)];

  return (
    `${opener}\n\n` +
    `📊 **Análisis emocional de tu mensaje:**\n` +
    `- Sentimiento detectado: **${label_es}** ${emoji}\n` +
    `- Confianza: **${pct}%**\n` +
    `- Probabilidades → POS: ${Math.round(sentiment.probas.POS * 100)}% | ` +
    `NEG: ${Math.round(sentiment.probas.NEG * 100)}% | ` +
    `NEU: ${Math.round(sentiment.probas.NEU * 100)}%`
  );
}

// ── Endpoint principal ───────────────────────────────────────────────────────
app.post("/api/chat", async (req, res) => {
  const { message } = req.body;
  if (!message || !message.trim()) {
    return res.status(400).json({ error: "El mensaje no puede estar vacío." });
  }

  const sentiment = await analyzeSentiment(message);
  const reply = buildBotReply(message, sentiment);

  res.json({ reply, sentiment });
});

// ── Healthcheck ──────────────────────────────────────────────────────────────
app.get("/api/health", async (_req, res) => {
  try {
    const r = await fetch(`${SENTIMENT_API}/`);
    const data = await r.json();
    res.json({ backend: "ok", sentiment_api: data });
  } catch {
    res.json({ backend: "ok", sentiment_api: "unavailable" });
  }
});

app.listen(PORT, () => {
  console.log(`✅ Backend Node.js en http://localhost:${PORT}`);
  console.log(`   Conectado a Sentiment API en ${SENTIMENT_API}`);
});
