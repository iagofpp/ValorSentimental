<template>
  <v-app class="sentimental-app">
    <v-main>
      <v-container fluid class="app-container">
        <AppHero :user-id-label="userIdLabel" />

        <v-row align="start">
          <SidePanel
            :history="history"
            :clear-loading="clearHistoryLoading"
            @clear-history="clearHistory"
          />

          <MessageFeed
            :messages="messages"
            :loading="loading"
            :input="input"
            :estrategia="estrategia"
            :viewed-movie-ids="viewedMovieIds"
            :followup-by-cycle="followupByCycle"
            @update:input="input = $event"
            @analyze="analyze"
            @mark-viewed="markAsViewed"
            @update:estrategia="estrategia = $event"
          />
        </v-row>
      </v-container>
    </v-main>
  </v-app>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import AppHero from "./components/AppHero.vue";
import MessageFeed from "./components/MessageFeed.vue";
import SidePanel from "./components/SidePanel.vue";


const messages = ref([]);
const input = ref("");
const loading = ref(false);
const userId = ref("");
const history = ref([]);
const estrategia = ref(localStorage.getItem("vs_estrategia") || "v1");
const followupByCycle = ref({});
const clearHistoryLoading = ref(false);

const viewedMovieIds = computed(() => new Set(history.value.map((item) => String(item.movie_id))));
const userIdLabel = computed(() => (userId.value ? userId.value.slice(0, 8) : "anon"));

onMounted(() => {
  const existing = localStorage.getItem("vs_user_id");
  if (existing) {
    userId.value = existing;
    return;
  }

  const generated =
    typeof crypto !== "undefined" && crypto.randomUUID
      ? crypto.randomUUID()
      : `anon_${Date.now()}_${Math.random().toString(16).slice(2)}`;

  localStorage.setItem("vs_user_id", generated);
  userId.value = generated;
});

watch(estrategia, (value) => {
  localStorage.setItem("vs_estrategia", value);
});

watch(userId, async (id) => {
  if (!id) return;
  try {
    const res = await fetch(`http://localhost:5000/historial?user_id=${encodeURIComponent(id)}&limit=20`);
    const data = await res.json();
    history.value = data.items || [];
  } catch {
    history.value = [];
  }
});

async function analyze() {
  if (!input.value.trim() || loading.value) return;
  const text = input.value.trim();
  messages.value.push({ type: "user", text });
  input.value = "";
  loading.value = true;

  try {
    const res = await fetch("http://localhost:5000/analizar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ texto: text, user_id: userId.value, estrategia: estrategia.value }),
    });
    const data = await res.json();

    messages.value.push({
      type: "result",
      text,
      chatbotText: data.chatbot_texto || "",
      emotions: data.emociones || [],
      dominantEmotion: data.emocion_dominante || "neutral",
      dominantValence: data.valencia_dominante || "neutro",
      valenciaContinuous: data.valencia_continua ?? null,
      arousalActual: data.arousal_actual ?? null,
      estrategia: data.estrategia || estrategia.value,
      debugRecommendation: data.debug_recomendacion || {},
      previousEmotion: data.emocion_anterior || null,
      transitionMovie: data.pelicula_transicion || null,
      recommendationMode: data.modo_recomendacion || "similar",
      recommendationCycleId: data.ciclo_recomendacion_id || null,
      recommendations: data.recomendaciones || [],
    });
  } catch {
    messages.value.push({ type: "error", text: "Error al conectar con el backend." });
  } finally {
    loading.value = false;
  }
}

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
  if (!userId.value) return;

  const rating = askMovieRating();
  if (rating === null) return;

  const payload = {
    user_id: userId.value,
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
    history.value = [saved, ...history.value].slice(0, 20);

    const postText = window.prompt("Despues de ver la recomendacion, como te sientes ahora?");
    if (!postText || !postText.trim() || !recommendationCycleId) return;

    const followupRes = await fetch("http://localhost:5000/recomendacion/seguimiento", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        user_id: userId.value,
        ciclo_recomendacion_id: recommendationCycleId,
        movie_id: String(movie.movieId),
        title: movie.title || "",
        texto_post: postText.trim(),
      }),
    });

    if (!followupRes.ok) return;
    const followupData = await followupRes.json();
    followupByCycle.value = {
      ...followupByCycle.value,
      [String(recommendationCycleId)]: followupData,
    };
  } catch {
    // No bloquea la experiencia principal del chat si falla el historial.
  }
}

async function clearHistory() {
  if (!userId.value || clearHistoryLoading.value) return;

  const confirmed = window.confirm("Se borrara tu historial de visionado. Quieres continuar?");
  if (!confirmed) return;

  clearHistoryLoading.value = true;
  try {
    const res = await fetch("http://localhost:5000/historial", {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: userId.value }),
    });

    if (!res.ok) {
      window.alert("No se pudo borrar el historial.");
      return;
    }

    history.value = [];
    window.alert("Historial borrado correctamente.");
  } catch {
    window.alert("No se pudo conectar con el backend para borrar el historial.");
  } finally {
    clearHistoryLoading.value = false;
  }
}
</script>

<style>
@import url("https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Space+Grotesk:wght@400;500;700&display=swap");

:root {
  /* Variables para glassmorphism + VIP */
  --vs-bg-1: #05070a;
  --vs-bg-2: #0a0e27;
  --vs-bg-3: #1a1f3a;
  --vs-panel: rgba(30, 41, 82, 0.35);
  --vs-panel-hover: rgba(30, 41, 82, 0.5);
  --vs-border: rgba(212, 175, 55, 0.2);
  --vs-text: #f0f6ff;
  --vs-muted: #a8b8d0;
  --vs-gold: #d4af37;
  --vs-gold-glow: rgba(212, 175, 55, 0.4);
  --vs-glass-blur: 30px;
  --vs-glass-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
}

html,
body,
#root {
  height: 100%;
}

body {
  margin: 0;
  background: linear-gradient(135deg, #0a0e27 0%, #1a1f3a 50%, #0d1626 100%);
  background-attachment: fixed;
  color: var(--vs-text);
  overflow-x: hidden;
}

.sentimental-app {
  font-family: "Space Grotesk", "Segoe UI", sans-serif;
  color: var(--vs-text);
  background: transparent;
}

.app-container {
  max-width: 1400px;
  margin: 0 auto;
  padding: 32px 20px 40px;
  position: relative;
}

/* Efectos de fondo animado */
@keyframes vipGlowPulse {
  0%, 100% {
    box-shadow: 0 0 30px rgba(212, 175, 55, 0.3), inset 0 0 30px rgba(212, 175, 55, 0.05);
  }
  50% {
    box-shadow: 0 0 50px rgba(212, 175, 55, 0.5), inset 0 0 40px rgba(212, 175, 55, 0.1);
  }
}

@keyframes liquidFlow {
  0%, 100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-2px);
  }
}

/* Decoraciones VIP */
.app-container::before {
  content: '';
  position: fixed;
  top: -50%;
  right: -10%;
  width: 600px;
  height: 600px;
  background: radial-gradient(circle, rgba(212, 175, 55, 0.15) 0%, transparent 70%);
  border-radius: 50%;
  pointer-events: none;
  z-index: 0;
}

.app-container::after {
  content: '';
  position: fixed;
  bottom: -20%;
  left: -5%;
  width: 500px;
  height: 500px;
  background: radial-gradient(circle, rgba(102, 126, 234, 0.1) 0%, transparent 70%);
  border-radius: 50%;
  pointer-events: none;
  z-index: 0;
}
</style>
