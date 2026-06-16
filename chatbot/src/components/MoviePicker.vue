<template>
  <div class="movie-picker">
    <!-- Buscador -->
    <div class="search-row">
      <v-text-field
        v-model="searchQuery"
        label="Buscar película..."
        variant="outlined"
        density="comfortable"
        prepend-inner-icon="mdi-magnify"
        hide-details
        clearable
        @input="onSearchInput"
        @click:clear="clearSearch"
      />
    </div>

    <!-- Resultados de búsqueda -->
    <div v-if="searchResults.length" class="results-list">
      <div
        v-for="peli in searchResults"
        :key="peli.movie_id"
        class="result-item"
        :class="{ 'result-item--added': isAdded(peli.movie_id), 'result-item--viewed': isViewed(peli.movie_id) }"
        @click="togglePelicula(peli)"
      >
        <div class="result-info">
          <span class="result-title">{{ peli.titulo }}</span>
          <span class="result-genre">{{ formatGenre(peli.genero) }}</span>
        </div>
        <div class="result-right">
          <span v-if="isViewed(peli.movie_id)" class="result-viewed-label">En tu historial</span>
          <span v-else-if="peli.rating_mean" class="result-rating">
            <v-icon size="13" color="amber-darken-1">mdi-star</v-icon>
            {{ peli.rating_mean.toFixed(1) }}
          </span>
          <v-icon v-if="isViewed(peli.movie_id)" color="grey-lighten-1" size="20">mdi-check-circle-outline</v-icon>
          <v-icon v-else-if="isAdded(peli.movie_id)" color="primary" size="20">mdi-check-circle</v-icon>
          <v-icon v-else size="20" color="grey-lighten-1">mdi-plus-circle-outline</v-icon>
        </div>
      </div>
    </div>

    <!-- Películas populares (cuando no hay búsqueda activa) -->
    <div v-else-if="!searchQuery" class="popular-section">
      <p class="section-label">Populares</p>
      <div class="results-list">
        <div
          v-for="peli in popularMovies"
          :key="peli.movie_id"
          class="result-item"
          :class="{ 'result-item--added': isAdded(peli.movie_id), 'result-item--viewed': isViewed(peli.movie_id) }"
          @click="togglePelicula(peli)"
        >
          <div class="result-info">
            <span class="result-title">{{ peli.titulo }}</span>
            <span class="result-genre">{{ formatGenre(peli.genero) }}</span>
          </div>
          <div class="result-right">
            <span v-if="isViewed(peli.movie_id)" class="result-viewed-label">En tu historial</span>
            <span v-else-if="peli.rating_mean" class="result-rating">
              <v-icon size="13" color="amber-darken-1">mdi-star</v-icon>
              {{ peli.rating_mean.toFixed(1) }}
            </span>
            <v-icon v-if="isViewed(peli.movie_id)" color="grey-lighten-1" size="20">mdi-check-circle-outline</v-icon>
            <v-icon v-else-if="isAdded(peli.movie_id)" color="primary" size="20">mdi-check-circle</v-icon>
            <v-icon v-else size="20" color="grey-lighten-1">mdi-plus-circle-outline</v-icon>
          </div>
        </div>
      </div>
    </div>

    <!-- Seleccionadas -->
    <div v-if="modelValue.length" class="selected-section">
      <p class="section-label">Añadidas ({{ modelValue.length }})</p>
      <div class="chips-wrap">
        <v-chip
          v-for="peli in modelValue"
          :key="peli.movie_id"
          closable
          size="small"
          class="chip-pelicula"
          @click:close="quitarPelicula(peli.movie_id)"
        >
          {{ peli.titulo }}
        </v-chip>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import API_BASE_URL from "../config.js";

const props = defineProps({
  // Películas seleccionadas (v-model)
  modelValue: { type: Array, default: () => [] },
  // IDs de películas ya presentes en el historial: se muestran como "en tu historial"
  // y no se pueden volver a añadir para evitar duplicados.
  viewedIds: { type: Array, default: () => [] },
});

const emit = defineEmits(["update:modelValue"]);

// El catálogo requiere sesión: el backend valida el token de la petición.
function authHeaders() {
  const token = localStorage.getItem("vs_token") || "";
  return { Authorization: `Bearer ${token}` };
}

const popularMovies = ref([]);
const searchQuery = ref("");
const searchResults = ref([]);
let searchTimer = null;

onMounted(cargarPopulares);

async function cargarPopulares() {
  try {
    const res = await fetch(`${API_BASE_URL}/peliculas/populares?limit=20`, { headers: authHeaders() });
    if (res.ok) {
      const data = await res.json();
      popularMovies.value = data.items || [];
    }
  } catch {
    // silencioso — no bloqueamos el flujo si falla
  }
}

function onSearchInput() {
  clearTimeout(searchTimer);
  if (!searchQuery.value || searchQuery.value.trim().length < 2) {
    searchResults.value = [];
    return;
  }
  searchTimer = setTimeout(async () => {
    try {
      const q = encodeURIComponent(searchQuery.value.trim());
      const res = await fetch(`${API_BASE_URL}/peliculas/buscar?q=${q}&limit=15`, { headers: authHeaders() });
      if (res.ok) {
        const data = await res.json();
        searchResults.value = data.items || [];
      }
    } catch {
      searchResults.value = [];
    }
  }, 300);
}

function clearSearch() {
  searchQuery.value = "";
  searchResults.value = [];
}

function isViewed(movieId) {
  return props.viewedIds.includes(String(movieId));
}

function isAdded(movieId) {
  return props.modelValue.some(p => p.movie_id === movieId);
}

function togglePelicula(peli) {
  if (isViewed(peli.movie_id)) return; // ya está en el historial
  if (isAdded(peli.movie_id)) {
    quitarPelicula(peli.movie_id);
  } else {
    emit("update:modelValue", [...props.modelValue, peli]);
  }
}

function quitarPelicula(movieId) {
  emit("update:modelValue", props.modelValue.filter(p => p.movie_id !== movieId));
}

function formatGenre(genero) {
  if (!genero || genero === "(no genres listed)") return "";
  return genero.split("|").slice(0, 3).join(" · ");
}
</script>

<style scoped>
.movie-picker {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.search-row { width: 100%; }

.results-list {
  border: 1px solid var(--vs-border, rgba(102,126,234,0.15));
  border-radius: 10px;
  overflow: hidden;
  max-height: 280px;
  overflow-y: auto;
}

.result-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  cursor: pointer;
  transition: background 0.15s ease;
  border-bottom: 1px solid rgba(102,126,234,0.07);
  gap: 8px;
}

.result-item:last-child { border-bottom: none; }

.result-item:hover { background: rgba(102,126,234,0.06); }

.result-item--added { background: rgba(102,126,234,0.08); }

.result-item--viewed { cursor: default; opacity: 0.6; }

.result-item--viewed:hover { background: transparent; }

.result-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.result-title {
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--vs-text, #1a1a2e);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 280px;
}

.result-genre {
  font-size: 0.72rem;
  color: var(--vs-muted, #6b7280);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 280px;
}

.result-right {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.result-rating {
  display: flex;
  align-items: center;
  gap: 2px;
  font-size: 0.78rem;
  color: var(--vs-muted, #6b7280);
  white-space: nowrap;
}

.result-viewed-label {
  font-size: 0.7rem;
  color: var(--vs-muted, #6b7280);
  font-style: italic;
  white-space: nowrap;
}

.section-label {
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--vs-muted, #6b7280);
  margin: 0 0 8px;
}

.popular-section, .selected-section { width: 100%; }

.chips-wrap {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.chip-pelicula { font-size: 0.78rem; }

@media (max-width: 480px) {
  .result-title, .result-genre { max-width: 180px; }
}
</style>
