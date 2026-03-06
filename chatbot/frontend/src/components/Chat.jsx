import { useState, useRef, useEffect } from "react";
import "./Chat.css";

const SENTIMENT_COLOR = {
  positivo: "#22c55e",
  negativo: "#ef4444",
  neutro: "#94a3b8",
};

function SentimentBadge({ sentiment }) {
  if (!sentiment) return null;
  const color = SENTIMENT_COLOR[sentiment.label_es] ?? "#94a3b8";
  return (
    <div className="sentiment-badge" style={{ borderColor: color }}>
      <span className="sentiment-label" style={{ color }}>
        {sentiment.emoji} {sentiment.label_es.toUpperCase()} · {Math.round(sentiment.score * 100)}%
      </span>
      <div className="probas">
        {Object.entries(sentiment.probas).map(([k, v]) => (
          <span key={k} className="proba-item">
            {k}: {Math.round(v * 100)}%
          </span>
        ))}
      </div>
    </div>
  );
}

function Message({ msg }) {
  const isUser = msg.role === "user";
  return (
    <div className={`message-row ${isUser ? "user" : "bot"}`}>
      <div className={`bubble ${isUser ? "bubble-user" : "bubble-bot"}`}>
        {/* Renderiza saltos de línea y negritas simples */}
        {msg.text.split("\n").map((line, i) => {
          const parts = line.split(/\*\*(.*?)\*\*/g);
          return (
            <p key={i}>
              {parts.map((p, j) =>
                j % 2 === 1 ? <strong key={j}>{p}</strong> : p
              )}
            </p>
          );
        })}
      </div>
      {!isUser && msg.sentiment && <SentimentBadge sentiment={msg.sentiment} />}
    </div>
  );
}

export default function Chat() {
  const [messages, setMessages] = useState([
    {
      role: "bot",
      text: "¡Hola! Soy tu asistente con análisis de sentimiento. Cuéntame algo y analizaré cómo te sientes 😊",
      sentiment: null,
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  // Auto-scroll al último mensaje
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const sendMessage = async () => {
    const text = input.trim();
    if (!text || loading) return;

    setMessages((prev) => [...prev, { role: "user", text, sentiment: null }]);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        { role: "bot", text: data.reply, sentiment: data.sentiment },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "bot", text: "❌ Error al conectar con el servidor.", sentiment: null },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKey = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="chat-container">
      <div className="messages-area">
        {messages.map((msg, i) => (
          <Message key={i} msg={msg} />
        ))}
        {loading && (
          <div className="message-row bot">
            <div className="bubble bubble-bot typing">
              <span /><span /><span />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <div className="input-area">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKey}
          placeholder="Escribe tu mensaje... (Enter para enviar)"
          rows={2}
          disabled={loading}
        />
        <button onClick={sendMessage} disabled={loading || !input.trim()}>
          Enviar
        </button>
      </div>
    </div>
  );
}
