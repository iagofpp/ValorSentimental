import { useState } from "react";

const EMOTIONS = {
  joy:      { label: "Alegría",   emoji: "😄", color: "#FFD93D" },
  sadness:  { label: "Tristeza",  emoji: "😢", color: "#6EA8FE" },
  anger:    { label: "Enojo",     emoji: "😠", color: "#FF6B6B" },
  fear:     { label: "Miedo",     emoji: "😨", color: "#A78BFA" },
  surprise: { label: "Sorpresa",  emoji: "😮", color: "#FB923C" },
  disgust:  { label: "Asco",      emoji: "🤢", color: "#4ADE80" },
  others:   { label: "Neutro",    emoji: "😐", color: "#94A3B8" },
};

export default function EmotionChat() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  async function analyze() {
    if (!input.trim() || loading) return;
    const text = input.trim();
    setMessages(prev => [...prev, { type: "user", text }]);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch("http://localhost:5000/analizar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ texto: text }),
      });
      const data = await res.json();
      setMessages(prev => [
        ...prev,
        {
          type: "result",
          text,
          emotions: data.emociones || [],
          dominantEmotion: data.emocion_dominante || "neutral",
          recommendations: data.recomendaciones || [],
        },
      ]);
    } catch (e) {
      setMessages(prev => [...prev, { type: "error", text: "Error al conectar con el backend." }]);
    } finally {
      setLoading(false);
    }
  }

  const dominant = (emotions) => {
    const top = emotions[0];
    const info = EMOTIONS[top.label] || EMOTIONS.others;
    return { ...info, score: top.score };
  };

  return (
    <div style={styles.page}>
      <header style={styles.header}>
        <div style={styles.headerTitle}>
          <span style={styles.logo}>🧠</span>
          <div>
            <div style={styles.title}>Analizador de Emociones</div>
            <div style={styles.subtitle}>robertuito · pysentimiento</div>
          </div>
        </div>
      </header>

      <div style={styles.feed}>
        {messages.length === 0 && (
          <div style={styles.empty}>
            <div style={{ fontSize: 48 }}>💬</div>
            <p>Escribe algo y descubre qué emoción transmite</p>
          </div>
        )}

        {messages.map((msg, i) => {
          if (msg.type === "user") return null;

          if (msg.type === "result") {
            const dom = dominant(msg.emotions);
            return (
              <div key={i} style={{ ...styles.card, borderColor: dom.color }}>
                <div style={styles.cardText}>"{msg.text}"</div>
                <div style={{ ...styles.dominantBadge, background: dom.color + "22", color: dom.color }}>
                  {dom.emoji} {dom.label} — {(dom.score * 100).toFixed(1)}%
                </div>
                <div style={styles.bars}>
                  {msg.emotions.map((e) => {
                    const info = EMOTIONS[e.label] || EMOTIONS.others;
                    return (
                      <div key={e.label} style={styles.barRow}>
                        <span style={styles.barLabel}>{info.emoji} {info.label}</span>
                        <div style={styles.barTrack}>
                          <div style={{ ...styles.barFill, width: `${e.score * 100}%`, background: info.color }} />
                        </div>
                        <span style={styles.barPct}>{(e.score * 100).toFixed(0)}%</span>
                      </div>
                    );
                  })}
                </div>

                <div style={styles.recoSection}>
                  <div style={styles.recoTitle}>
                    Peliculas recomendadas para: <strong>{msg.dominantEmotion}</strong>
                  </div>
                  {msg.recommendations.length === 0 ? (
                    <div style={styles.recoEmpty}>No hay recomendaciones disponibles.</div>
                  ) : (
                    <ul style={styles.recoList}>
                      {msg.recommendations.slice(0, 8).map((movie) => (
                        <li key={movie.movieId} style={styles.recoItem}>
                          <span style={styles.recoMovie}>{movie.title}</span>
                          <span style={styles.recoGenres}>{movie.genres}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            );
          }

          if (msg.type === "error") {
            return <div key={i} style={styles.errorMsg}>{msg.text}</div>;
          }
          return null;
        })}

        {loading && (
          <div style={styles.loadingCard}>
            <div style={styles.spinner} />
            <span>Analizando emociones...</span>
          </div>
        )}
      </div>

      <div style={styles.inputArea}>
        <textarea
          style={styles.textarea}
          placeholder="Escribe un texto en español..."
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === "Enter" && !e.shiftKey && (e.preventDefault(), analyze())}
          rows={2}
        />
        <button style={{ ...styles.sendBtn, opacity: loading ? 0.4 : 1 }} onClick={analyze} disabled={loading}>
          Analizar →
        </button>
      </div>
    </div>
  );
}

const styles = {
  page: { display: "flex", flexDirection: "column", height: "100vh", background: "#0f1117", color: "#e2e8f0", fontFamily: "'Georgia', serif" },
  header: { display: "flex", justifyContent: "space-between", alignItems: "center", padding: "16px 20px", borderBottom: "1px solid #1e2535", background: "#0f1117" },
  headerTitle: { display: "flex", alignItems: "center", gap: 12 },
  logo: { fontSize: 32 },
  title: { fontSize: 18, fontWeight: "bold", color: "#f1f5f9" },
  subtitle: { fontSize: 11, color: "#64748b", letterSpacing: 1, textTransform: "uppercase" },
  feed: { flex: 1, overflowY: "auto", padding: 20, display: "flex", flexDirection: "column", gap: 16 },
  empty: { textAlign: "center", color: "#475569", marginTop: 60, lineHeight: 2 },
  card: { background: "#1e2535", borderRadius: 12, padding: 20, border: "1px solid #334155", borderLeft: "4px solid" },
  cardText: { fontSize: 15, color: "#cbd5e1", marginBottom: 12, fontStyle: "italic" },
  dominantBadge: { display: "inline-block", padding: "4px 12px", borderRadius: 20, fontSize: 14, fontWeight: "bold", marginBottom: 14 },
  bars: { display: "flex", flexDirection: "column", gap: 8 },
  barRow: { display: "flex", alignItems: "center", gap: 8 },
  barLabel: { width: 110, fontSize: 12, color: "#94a3b8" },
  barTrack: { flex: 1, height: 6, background: "#334155", borderRadius: 4, overflow: "hidden" },
  barFill: { height: "100%", borderRadius: 4, transition: "width 0.6s ease" },
  barPct: { width: 36, fontSize: 11, color: "#64748b", textAlign: "right" },
  loadingCard: { display: "flex", alignItems: "center", gap: 12, color: "#64748b", padding: 20 },
  spinner: { width: 18, height: 18, border: "2px solid #334155", borderTop: "2px solid #FFD93D", borderRadius: "50%", animation: "spin 0.8s linear infinite" },
  errorMsg: { color: "#FF6B6B", background: "#FF6B6B22", padding: "12px 16px", borderRadius: 8, fontSize: 14 },
  recoSection: { marginTop: 16, paddingTop: 12, borderTop: "1px solid #334155" },
  recoTitle: { fontSize: 13, color: "#cbd5e1", marginBottom: 10 },
  recoEmpty: { fontSize: 12, color: "#64748b" },
  recoList: { margin: 0, paddingLeft: 18, display: "flex", flexDirection: "column", gap: 6 },
  recoItem: { fontSize: 12, color: "#cbd5e1" },
  recoMovie: { fontWeight: "bold", marginRight: 6 },
  recoGenres: { color: "#94a3b8" },
  inputArea: { display: "flex", gap: 10, padding: "14px 20px", borderTop: "1px solid #1e2535", background: "#0f1117" },
  textarea: { flex: 1, background: "#1e2535", border: "1px solid #334155", borderRadius: 10, color: "#e2e8f0", padding: "10px 14px", fontSize: 14, resize: "none", fontFamily: "inherit", outline: "none" },
  sendBtn: { background: "#FFD93D", color: "#0f1117", border: "none", borderRadius: 10, padding: "0 20px", fontWeight: "bold", cursor: "pointer", fontSize: 14 },
};