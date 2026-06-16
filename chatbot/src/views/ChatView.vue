<template>
  <v-main class="chat-main">
    <v-container fluid class="chat-container">
      <div class="chat-shell">
        <AppHero
          :username="username"
          :avatar="avatar"
          :history-count="history.length"
          @show-history="fullHistoryDialog = true"
          @add-viewed="openAddViewedDialog"
        />

        <MessageFeed
          :messages="messages"
          :loading="loading"
          :input="input"
          :estrategia="estrategia"
          :viewed-movie-ids="viewedMovieIds"
          @update:input="input = $event"
          @analyze="analyze"
          @mark-viewed="markAsViewed"
          @update:estrategia="estrategia = $event"
          @quick-fill="input = $event"
        />
      </div>
    </v-container>

    <!-- Rating Dialog -->
    <v-dialog v-model="ratingDialog.open" max-width="420" persistent>
      <v-card class="dialog-card" rounded="xl" elevation="24">
        <v-card-title class="dialog-title pa-5 pb-3">
          <v-icon color="amber-darken-1" size="20" class="mr-2">mdi-star</v-icon>
          Valora la película
        </v-card-title>
        <v-card-text class="px-5 pb-2">
          <p class="dialog-movie-name mb-4">{{ ratingDialog.movieTitle }}</p>
          <div class="rating-stars-row mb-3">
            <v-icon
              v-for="n in 5"
              :key="n"
              :color="n <= ratingDialog.value ? 'amber-darken-1' : 'blue-grey'"
              size="34"
              style="cursor: pointer"
              @click="ratingDialog.value = n"
            >
              {{ n <= ratingDialog.value ? 'mdi-star' : 'mdi-star-outline' }}
            </v-icon>
            <span class="rating-label">{{ ratingDialog.value }} / 5</span>
          </div>
          <v-slider
            v-model="ratingDialog.value"
            min="1"
            max="5"
            step="0.5"
            color="amber-darken-1"
            track-color="rgba(128,128,128,0.15)"
            hide-details
          />
        </v-card-text>
        <v-card-actions class="px-5 pb-4 pt-1">
          <v-spacer />
          <v-btn variant="text" color="blue-grey" @click="cancelRating">Cancelar</v-btn>
          <v-btn color="amber-darken-1" variant="flat" rounded="lg" @click="submitRating">Confirmar</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <!-- Full History Dialog -->
    <v-dialog v-model="fullHistoryDialog" max-width="500" scrollable>
      <v-card class="dialog-card" rounded="xl" elevation="24">
        <v-card-title class="dialog-title pa-5 pb-3">
          <v-icon color="amber-darken-1" size="20" class="mr-2">mdi-filmstrip</v-icon>
          Historial completo
        </v-card-title>
        <v-card-text class="px-4 pb-2" style="max-height: 420px; overflow-y: auto;">
          <template v-if="history.length">
            <div
              v-for="item in history"
              :key="item.id"
              class="fh-item"
            >
              <div class="fh-body">
                <div class="fh-movie">{{ item.titulo || item.movie_id }}</div>
                <div class="fh-meta">
                  <span v-if="item.valoracion != null" class="fh-rating">{{ item.valoracion }}★</span>
                  <span class="fh-date">{{ formatDate(item.visto_en) }}</span>
                </div>
              </div>
            </div>
          </template>
          <div v-else class="fh-empty">No hay películas en el historial.</div>
        </v-card-text>
        <v-card-actions class="px-5 pb-4 pt-2">
          <v-btn
            variant="tonal"
            color="error"
            size="small"
            :disabled="!history.length || clearHistoryLoading"
            @click="fullHistoryDialog = false; confirmClearDialog = true"
          >
            <v-icon size="16" class="mr-1">mdi-delete-sweep-outline</v-icon>
            Borrar todo
          </v-btn>
          <v-spacer />
          <v-btn
            variant="tonal"
            color="primary"
            size="small"
            @click="fullHistoryDialog = false; openAddViewedDialog()"
          >
            <v-icon size="16" class="mr-1">mdi-movie-plus-outline</v-icon>
            Añadir
          </v-btn>
          <v-btn variant="text" color="blue-grey" @click="fullHistoryDialog = false">Cerrar</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <!-- Add Viewed Movies Dialog -->
    <v-dialog v-model="addViewedDialog" max-width="500" scrollable persistent>
      <v-card class="dialog-card" rounded="xl" elevation="24">
        <v-card-title class="dialog-title pa-5 pb-2">
          <v-icon color="primary" size="20" class="mr-2">mdi-movie-plus-outline</v-icon>
          Marcar películas vistas
        </v-card-title>
        <v-card-text class="px-5 pb-2">
          <p class="dialog-subtitle mb-4">
            Añade películas que ya hayas visto para que el recomendador aprenda mejor tus gustos.
          </p>
          <MoviePicker v-model="addViewedSelection" :viewed-ids="viewedMovieIdList" />
        </v-card-text>
        <v-card-actions class="px-5 pb-4 pt-1">
          <v-spacer />
          <v-btn variant="text" color="blue-grey" :disabled="addViewedLoading" @click="closeAddViewedDialog">
            Cancelar
          </v-btn>
          <v-btn
            color="primary"
            variant="flat"
            rounded="lg"
            :loading="addViewedLoading"
            :disabled="!addViewedSelection.length"
            @click="saveAddViewed"
          >
            Guardar{{ addViewedSelection.length ? ` (${addViewedSelection.length})` : '' }}
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <!-- Confirm Clear Dialog -->
    <v-dialog v-model="confirmClearDialog" max-width="380">
      <v-card class="dialog-card" rounded="xl" elevation="24">
        <v-card-title class="dialog-title pa-5 pb-3">
          <v-icon color="error" size="20" class="mr-2">mdi-delete-sweep-outline</v-icon>
          Borrar historial
        </v-card-title>
        <v-card-text class="px-5">
          <p class="dialog-subtitle">
            Se eliminará todo tu historial de visionado. Esta acción no se puede deshacer.
          </p>
        </v-card-text>
        <v-card-actions class="px-5 pb-4 pt-2">
          <v-spacer />
          <v-btn variant="text" color="blue-grey" @click="confirmClearDialog = false">Cancelar</v-btn>
          <v-btn
            color="error"
            variant="flat"
            rounded="lg"
            :loading="clearHistoryLoading"
            @click="confirmClearHistory"
          >
            Borrar todo
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <!-- Snackbar -->
    <v-snackbar
      v-model="snackbar.show"
      :color="snackbar.color"
      timeout="3000"
      location="bottom end"
      rounded="lg"
    >
      {{ snackbar.text }}
    </v-snackbar>
  </v-main>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import AppHero from "../components/AppHero.vue";
import MessageFeed from "../components/MessageFeed.vue";
import MoviePicker from "../components/MoviePicker.vue";
import API_BASE_URL from "../config.js";

const messages    = ref([]);
const input       = ref("");
const loading     = ref(false);
const userId      = ref("");
const username    = ref("");
const avatar      = ref(localStorage.getItem("vs_avatar") || "");
const history     = ref([]);
const estrategia  = ref(localStorage.getItem("vs_estrategia") || "v1");
const clearHistoryLoading = ref(false);

const pendingViewOp  = ref(null);
const fullHistoryDialog  = ref(false);
const ratingDialog   = ref({ open: false, value: 3, movieTitle: "" });
const confirmClearDialog = ref(false);
const snackbar       = ref({ show: false, text: "", color: "success" });

const addViewedDialog    = ref(false);
const addViewedSelection = ref([]);
const addViewedLoading   = ref(false);

const viewedMovieIds = computed(() => new Set(history.value.map(i => String(i.movie_id))));
const viewedMovieIdList = computed(() => history.value.map(i => String(i.movie_id)));

let cleanupVP = () => {};
onUnmounted(() => cleanupVP());

function formatDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleDateString("es-ES", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

function showSnack(text, color = "success") {
  snackbar.value = { show: true, text, color };
}

// Cabeceras con el token de sesión. El backend deriva el user_id del token,
// por lo que toda petición a datos del usuario debe ir autenticada.
function authHeaders(extra = {}) {
  const token = localStorage.getItem("vs_token") || "";
  return { ...extra, Authorization: `Bearer ${token}` };
}

onMounted(async () => {
  const vv = window.visualViewport;
  if (vv) {
    const update = () => {
      const kbH = Math.max(0, window.innerHeight - vv.height);
      document.documentElement.style.setProperty("--keyboard-height", `${kbH}px`);
    };
    vv.addEventListener("resize", update);
    cleanupVP = () => {
      vv.removeEventListener("resize", update);
      document.documentElement.style.removeProperty("--keyboard-height");
    };
  }

  const storedUserId = localStorage.getItem("vs_user_id") || "";
  const storedToken = localStorage.getItem("vs_token") || "";
  const storedUsername = localStorage.getItem("vs_username") || "";

  if (storedToken) {
    try {
      const res = await fetch(`${API_BASE_URL}/auth/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: storedToken }),
      });
      if (res.ok) {
        userId.value = storedUserId;
        username.value = storedUsername;
        try {
          const data = await res.json();
          avatar.value = data.avatar || "";
          if (data.avatar) localStorage.setItem("vs_avatar", data.avatar);
          else localStorage.removeItem("vs_avatar");
        } catch { /* mantenemos el avatar cacheado */ }
      } else {
        localStorage.removeItem("vs_user_id");
        localStorage.removeItem("vs_username");
        localStorage.removeItem("vs_token");
        localStorage.removeItem("vs_avatar");
      }
    } catch {
      localStorage.removeItem("vs_user_id");
      localStorage.removeItem("vs_username");
      localStorage.removeItem("vs_token");
      localStorage.removeItem("vs_avatar");
    }
  }
});

watch(estrategia, v => localStorage.setItem("vs_estrategia", v));

watch(userId, async id => {
  if (!id) return;
  try {
    const res  = await fetch(`${API_BASE_URL}/historial?limit=20`, { headers: authHeaders() });
    const data = await res.json();
    history.value = data.items || [];
  } catch { history.value = []; }
});

async function analyze() {
  if (!input.value.trim() || loading.value) return;
  const text = input.value.trim();
  messages.value.push({ type: "user", text });
  input.value  = "";
  loading.value = true;
  try {
    const res  = await fetch(`${API_BASE_URL}/analizar`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ texto: text, estrategia: estrategia.value }),
    });
    const data = await res.json();
    messages.value.push({
      type: "result",
      text,
      chatbotText:          data.chatbot_texto         || "",
      emotions:             data.emociones             || [],
      dominantEmotion:      data.emocion_dominante     || "neutral",
      dominantValence:      data.valencia_dominante    || "neutro",
      valenciaContinuous:   data.valencia_continua     ?? null,
      arousalActual:        data.arousal_actual        ?? null,
      estrategia:           data.estrategia            || estrategia.value,
      debugRecommendation:  data.debug_recomendacion   || {},
      recommendationMode:   data.modo_recomendacion    || "similar",
      recommendations:      data.recomendaciones       || [],
    });
  } catch {
    messages.value.push({ type: "error", text: "Error al conectar con el " });
  } finally {
    loading.value = false;
  }
}

function markAsViewed(movie, dominantEmotion, sourceText) {
  if (!userId.value) return;
  pendingViewOp.value = { movie, dominantEmotion, sourceText };
  ratingDialog.value  = { open: true, value: 3, movieTitle: movie.title || "" };
}

function cancelRating() {
  ratingDialog.value.open = false;
  pendingViewOp.value     = null;
}

async function submitRating() {
  if (!pendingViewOp.value) return;
  const { movie, dominantEmotion, sourceText } = pendingViewOp.value;
  const rating = ratingDialog.value.value;
  ratingDialog.value.open = false;
  pendingViewOp.value     = null;
  try {
    const res = await fetch(`${API_BASE_URL}/historial/visto`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        movie_id:     String(movie.movieId),
        title:        movie.title     || "",
        emotion:      dominantEmotion || "",
        user_rating:  rating,
        session_text: sourceText      || "",
      }),
    });
    if (!res.ok) { showSnack("No se pudo guardar el visionado.", "error"); return; }
    const saved = await res.json();
    history.value = [saved, ...history.value].slice(0, 20);
    showSnack("¡Película guardada en tu historial!");
  } catch { showSnack("Error de conexión.", "error"); }
}

function openAddViewedDialog() {
  if (!userId.value) { showSnack("Inicia sesión para añadir películas.", "error"); return; }
  addViewedSelection.value = [];
  addViewedDialog.value = true;
}

function closeAddViewedDialog() {
  addViewedDialog.value = false;
  addViewedSelection.value = [];
}

async function saveAddViewed() {
  if (!addViewedSelection.value.length || !userId.value) return;
  addViewedLoading.value = true;
  try {
    const res = await fetch(`${API_BASE_URL}/onboarding/historial`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        peliculas: addViewedSelection.value.map(p => ({
          movie_id: p.movie_id,
          titulo: p.titulo,
          genero: p.genero,
        })),
      }),
    });
    if (!res.ok) { showSnack("No se pudieron guardar las películas.", "error"); return; }
    const count = addViewedSelection.value.length;
    closeAddViewedDialog();
    // Recargamos el historial para reflejar las nuevas películas
    try {
      const hres = await fetch(`${API_BASE_URL}/historial?limit=20`, { headers: authHeaders() });
      const hdata = await hres.json();
      history.value = hdata.items || history.value;
    } catch { /* el historial se actualizará en la próxima carga */ }
    showSnack(count === 1 ? "Película añadida a tu historial." : `${count} películas añadidas a tu historial.`);
  } catch {
    showSnack("Error de conexión.", "error");
  } finally {
    addViewedLoading.value = false;
  }
}

async function confirmClearHistory() {
  clearHistoryLoading.value = true;
  try {
    const res = await fetch(`${API_BASE_URL}/historial`, {
      method: "DELETE",
      headers: authHeaders({ "Content-Type": "application/json" }),
    });
    if (!res.ok) { showSnack("No se pudo borrar el historial.", "error"); return; }
    history.value = [];
    showSnack("Historial borrado correctamente.");
  } catch { showSnack("Error de conexión.", "error"); }
  finally {
    clearHistoryLoading.value = false;
    confirmClearDialog.value  = false;
  }
}
</script>

<style scoped>
/* Full-screen app layout: fills the viewport on desktop and mobile.
   --keyboard-height (set from visualViewport) keeps the input visible
   when the on-screen keyboard opens on phones. */
.chat-main {
  height: calc(100vh - var(--keyboard-height, 0px));
  height: calc(100dvh - var(--keyboard-height, 0px));
  overflow: hidden;
}

.chat-main :deep(.v-main__wrap) {
  height: 100%;
  overflow: hidden;
}

.chat-container {
  max-width: 100%;
  height: 100%;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  position: relative;
}

/* Single unified chat window: top bar + feed + composer share one panel
   that spans the entire screen. */
.chat-shell {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  /* Misma tonalidad base que la LandingPage: el fondo neutro del tema,
     dejando que el hero y el composer aporten el matiz con --vs-panel. */
  background: var(--vs-bg-gradient);
  overflow: hidden;
}


/* Full history dialog */
.fh-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 8px 10px;
  border-radius: 10px;
  margin-bottom: 4px;
  background: var(--vs-movie-bg);
  border: 1px solid var(--vs-border);
}

.fh-body  { min-width: 0; flex: 1; }

.fh-movie {
  color: var(--vs-text);
  font-weight: 600;
  font-size: 0.88rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.fh-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.76rem;
  color: var(--vs-muted);
  margin-top: 1px;
}

.fh-rating { color: #F59E0B; font-weight: 600; }

.fh-date   { color: var(--vs-muted); font-size: 0.72rem; }

.fh-empty {
  text-align: center;
  padding: 30px 0;
  font-size: 0.85rem;
  color: var(--vs-muted);
}
</style>
