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
            :viewed-movie-ids="viewedMovieIds"
            :followup-by-cycle="followupByCycle"
            @update:input="input = $event"
            @analyze="analyze"
            @mark-viewed="markAsViewed"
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
      body: JSON.stringify({ texto: text, user_id: userId.value }),
    });
    const data = await res.json();

    messages.value.push({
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
  --vs-bg-1: #0e1a2b;
  --vs-bg-2: #10253d;
  --vs-panel: #102033cc;
  --vs-border: #3a5675;
  --vs-text: #dbe7f5;
  --vs-muted: #9fb3c8;
}

html,
body,
#root {
  height: 100%;
}

body {
  margin: 0;
  background:
    radial-gradient(circle at 10% 20%, #103657 0%, transparent 35%),
    radial-gradient(circle at 90% 0%, #3b2d58 0%, transparent 30%),
    linear-gradient(140deg, var(--vs-bg-1), var(--vs-bg-2));
  color: var(--vs-text);
}

.sentimental-app {
  font-family: "Space Grotesk", "Segoe UI", sans-serif;
  color: var(--vs-text);
}

.app-container {
  max-width: 1280px;
  margin: 0 auto;
  padding: 24px 16px 28px;
}
</style>
