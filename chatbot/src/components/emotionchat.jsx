import { useEffect, useMemo, useState } from "react";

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
  const [userId, setUserId] = useState("");
  const [history, setHistory] = useState([]);
  const [followupByCycle, setFollowupByCycle] = useState({});

  useEffect(() => {
    const existing = localStorage.getItem("vs_user_id");
    if (existing) {
      setUserId(existing);
      return;
    }

    const generated =
      typeof crypto !== "undefined" && crypto.randomUUID
        ? crypto.randomUUID()
        : `anon_${Date.now()}_${Math.random().toString(16).slice(2)}`;

    localStorage.setItem("vs_user_id", generated);
    setUserId(generated);
  }, []);

  useEffect(() => {
    if (!userId) return;

    async function fetchHistory() {
      try {
        const res = await fetch(
          `http://localhost:5000/historial?user_id=${encodeURIComponent(userId)}&limit=20`
        );
        const data = await res.json();
        setHistory(data.items || []);
      } catch {
        setHistory([]);
      }
    }

    fetchHistory();
  }, [userId]);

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
        body: JSON.stringify({ texto: text, user_id: userId }),
      });
      const data = await res.json();
      setMessages(prev => [
        ...prev,
        {
          type: "result",
          text,
          chatbotText: data.chatbot_texto || "",
          emotions: data.emociones || [],
          dominantEmotion: data.emocion_dominante || "neutral",
          dominantValence: data.valencia_dominante || "neutro",
          previousEmotion: data.emocion_anterior || null,
          transitionMovie: data.pelicula_transicion || null,
          recommendationMode: data.modo_recomendacion || "similar",
          recommendationCycleId: data.ciclo_recomendacion_id || null,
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

  const viewedMovieIds = useMemo(() => {
    return new Set(history.map((item) => String(item.movie_id)));
  }, [history]);

  function askMovieRating() {
    const raw = window.prompt("Valora la pelicula recomendada del 1 al 5 (puedes usar decimales)");
    if (raw === null) return null;

    const value = Number(raw.trim());
    if (!Number.isFinite(value) || value < 1 || value > 5) {
      window.alert("La valoracion debe ser un numero entre 1 y 5.");
      return null;
    }

    return Math.round(value * 10) / 10;
  }

  async function markAsViewed(movie, dominantEmotion, sourceText, recommendationCycleId) {
    if (!userId) return;

    const rating = askMovieRating();
    if (rating === null) return;

    const payload = {
      user_id: userId,
      movie_id: String(movie.movieId),
      title: movie.title || "",
      emotion: dominantEmotion || "",
      user_rating: rating,
      session_text: sourceText || "",
    };

    try {
      const res = await fetch("http://localhost:5000/historial/visto", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!res.ok) return;
      const saved = await res.json();
      setHistory((prev) => [saved, ...prev].slice(0, 20));

      const postText = window.prompt(
        "Despues de ver la recomendacion, como te sientes ahora?"
      );

      if (!postText || !postText.trim() || !recommendationCycleId) return;

      const followupRes = await fetch("http://localhost:5000/recomendacion/seguimiento", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          user_id: userId,
          ciclo_recomendacion_id: recommendationCycleId,
          movie_id: String(movie.movieId),
          title: movie.title || "",
          texto_post: postText.trim(),
        }),
      });

      if (!followupRes.ok) return;
      const followupData = await followupRes.json();
      setFollowupByCycle((prev) => ({
        ...prev,
        [String(recommendationCycleId)]: followupData,
      }));
    } catch {
      // No bloquea la experiencia principal del chat si falla el historial.
    }
  }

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
        {history.length > 0 && (
          <div style={styles.historyCard}>
            <div style={styles.historyTitle}>Tu historial de visualizacion</div>
            <ul style={styles.historyList}>
              {history.slice(0, 6).map((item) => (
                <li key={item.id} style={styles.historyItem}>
                  <span style={styles.historyMovie}>{item.title || item.movie_id}</span>
                  <span style={styles.historyMeta}>
                    {item.emotion || "neutral"}
                    {item.user_rating != null ? ` · ${item.user_rating}/5` : ""}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}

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
                {msg.chatbotText && <div style={styles.botText}>{msg.chatbotText}</div>}
                <div style={{ ...styles.dominantBadge, background: dom.color + "22", color: dom.color }}>
                  {dom.emoji} {dom.label} — {(dom.score * 100).toFixed(1)}% · valencia {msg.dominantValence}
                </div>

                {msg.previousEmotion && (
                  <div style={styles.transitionHint}>
                    Transicion detectada: <strong>{msg.previousEmotion}</strong> → <strong>{msg.dominantEmotion}</strong>
                    {msg.transitionMovie?.title ? ` (pelicula asociada: ${msg.transitionMovie.title})` : ""}
                  </div>
                )}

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
                    Peliculas recomendadas para: <strong>{msg.dominantEmotion}</strong> ({msg.recommendationMode})
                  </div>
                  {msg.recommendations.length === 0 ? (
                    <div style={styles.recoEmpty}>No hay recomendaciones disponibles.</div>
                  ) : (
                    <ul style={styles.recoList}>
                      {msg.recommendations.slice(0, 8).map((movie) => (
                        <li key={movie.movieId} style={styles.recoItem}>
                          <div style={styles.recoMain}>
                            <span style={styles.recoMovie}>{movie.title}</span>
                            <span style={styles.recoGenres}>{movie.genres}</span>
                          </div>
                          <button
                            style={styles.viewBtn}
                            onClick={() => markAsViewed(movie, msg.dominantEmotion, msg.text, msg.recommendationCycleId)}
                            disabled={viewedMovieIds.has(String(movie.movieId))}
                          >
                            {viewedMovieIds.has(String(movie.movieId)) ? "Vista" : "Marcar vista"}
                          </button>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>

                {msg.recommendationCycleId && followupByCycle[String(msg.recommendationCycleId)] && (
                  <div style={styles.followupCard}>
                    <div>
                      Seguimiento circunflejo: <strong>{followupByCycle[String(msg.recommendationCycleId)].pre_emotion}</strong>
                      ({followupByCycle[String(msg.recommendationCycleId)].pre_valence}) →
                      <strong> {followupByCycle[String(msg.recommendationCycleId)].post_emotion}</strong>
                      ({followupByCycle[String(msg.recommendationCycleId)].post_valence})
                    </div>
                    <div>
                      Cambio emocional: {followupByCycle[String(msg.recommendationCycleId)].cambio_emocional ? "si" : "no"} ·
                      Cambio valencia: {followupByCycle[String(msg.recommendationCycleId)].cambio_valencia ? "si" : "no"}
                    </div>
                  </div>
                )}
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
  historyCard: { background: "#1e2535", borderRadius: 12, padding: 14, border: "1px solid #334155" },
  historyTitle: { fontSize: 13, color: "#cbd5e1", marginBottom: 8, fontWeight: "bold" },
  historyList: { margin: 0, paddingLeft: 18, display: "flex", flexDirection: "column", gap: 6 },
  historyItem: { display: "flex", justifyContent: "space-between", gap: 8, fontSize: 12, color: "#cbd5e1" },
  historyMovie: { fontWeight: "bold" },
  historyMeta: { color: "#94a3b8", textTransform: "capitalize" },
  card: { background: "#1e2535", borderRadius: 12, padding: 20, border: "1px solid #334155", borderLeft: "4px solid" },
  cardText: { fontSize: 15, color: "#cbd5e1", marginBottom: 12, fontStyle: "italic" },
  botText: { fontSize: 13, color: "#dbeafe", background: "#1d4ed822", border: "1px solid #1d4ed855", borderRadius: 8, padding: "10px 12px", marginBottom: 12, lineHeight: 1.4 },
  dominantBadge: { display: "inline-block", padding: "4px 12px", borderRadius: 20, fontSize: 14, fontWeight: "bold", marginBottom: 14 },
  transitionHint: { marginBottom: 10, fontSize: 12, color: "#cbd5e1", background: "#0ea5e922", border: "1px solid #0ea5e955", borderRadius: 8, padding: "8px 10px" },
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
  recoItem: { fontSize: 12, color: "#cbd5e1", display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 },
  recoMain: { display: "flex", flexDirection: "column", gap: 3 },
  recoMovie: { fontWeight: "bold", marginRight: 6 },
  recoGenres: { color: "#94a3b8" },
  viewBtn: { background: "#334155", border: "1px solid #475569", color: "#e2e8f0", borderRadius: 8, padding: "4px 8px", fontSize: 11, cursor: "pointer" },
  followupCard: { marginTop: 12, fontSize: 12, color: "#e2e8f0", background: "#22c55e22", border: "1px solid #22c55e55", borderRadius: 8, padding: "8px 10px", display: "flex", flexDirection: "column", gap: 4 },
  inputArea: { display: "flex", gap: 10, padding: "14px 20px", borderTop: "1px solid #1e2535", background: "#0f1117" },
  textarea: { flex: 1, background: "#1e2535", border: "1px solid #334155", borderRadius: 10, color: "#e2e8f0", padding: "10px 14px", fontSize: 14, resize: "none", fontFamily: "inherit", outline: "none" },
  sendBtn: { background: "#FFD93D", color: "#0f1117", border: "none", borderRadius: 10, padding: "0 20px", fontWeight: "bold", cursor: "pointer", fontSize: 14 },
};