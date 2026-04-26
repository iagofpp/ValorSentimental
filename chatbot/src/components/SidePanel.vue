<template>
  <v-col cols="12" md="4">

    <!-- History -->
    <v-card class="panel-card" rounded="xl" elevation="0">
      <div class="panel-header px-4 pt-4 pb-2">
        <div class="panel-label">
          <v-icon size="14" color="amber-darken-1" class="mr-1">mdi-filmstrip</v-icon>
          Visto recientemente
        </div>
        <v-btn
          size="x-small"
          variant="tonal"
          color="error"
          icon
          :disabled="!history.length || clearLoading"
          title="Borrar historial"
          @click="emit('clear-history')"
        >
          <v-icon size="15">mdi-delete-sweep-outline</v-icon>
        </v-btn>
      </div>

      <v-card-text class="pt-1 pb-3">
        <template v-if="history.length">
          <div
            v-for="item in history.slice(0, 8)"
            :key="item.id"
            class="history-item"
          >
            <span class="history-emoji">{{ emotionInfoBySpanish(item.emotion).emoji }}</span>
            <div class="history-body">
              <div class="history-movie">{{ item.title || item.movie_id }}</div>
              <div class="history-meta">
                <span>{{ item.emotion || "neutral" }}</span>
                <span v-if="item.user_rating != null" class="history-rating">
                  {{ item.user_rating }}★
                </span>
              </div>
            </div>
          </div>
        </template>
        <div v-else class="empty-history">
          <v-icon size="26" color="blue-grey" class="mb-2">mdi-movie-open-outline</v-icon>
          <p>Aún no has marcado ninguna película como vista.</p>
        </div>
      </v-card-text>
    </v-card>

    <!-- How it works -->
    <v-card class="panel-card mt-3" rounded="xl" elevation="0">
      <div class="panel-header px-4 pt-4 pb-2">
        <div class="panel-label">
          <v-icon size="14" color="primary" class="mr-1">mdi-information-outline</v-icon>
          Cómo funciona
        </div>
      </div>
      <v-card-text class="pt-1 pb-3">
        <div v-for="item in howItems" :key="item.title" class="how-item">
          <div class="how-icon" :style="{ background: item.bg }">
            <v-icon size="16" :color="item.color">{{ item.icon }}</v-icon>
          </div>
          <div>
            <div class="how-title">{{ item.title }}</div>
            <div class="how-desc">{{ item.desc }}</div>
          </div>
        </div>
      </v-card-text>
    </v-card>

  </v-col>
</template>

<script setup>
import { emotionInfoBySpanish } from "../constants/emotions";

defineProps({
  history:      { type: Array,   default: () => [] },
  clearLoading: { type: Boolean, default: false },
});

const emit = defineEmits(["clear-history"]);

const howItems = [
  {
    icon:  "mdi-emoticon-happy-outline",
    color: "amber-darken-1",
    bg:    "rgba(245,158,11,0.1)",
    title: "Estado positivo",
    desc:  "Te recomiendo películas nuevas que no hayas visto.",
  },
  {
    icon:  "mdi-heart-outline",
    color: "primary",
    bg:    "rgba(102,126,234,0.1)",
    title: "Estado negativo",
    desc:  "Busco películas cercanas a lo que ya te gustó.",
  },
  {
    icon:  "mdi-chart-bell-curve",
    color: "teal-darken-1",
    bg:    "rgba(20,184,166,0.1)",
    title: "Seguimiento emocional",
    desc:  "Compara cómo te sentiste antes y después de ver la película.",
  },
];
</script>

<style scoped>
.panel-card {
  border: 1.5px solid var(--vs-border);
  background: var(--vs-panel);
  backdrop-filter: blur(var(--vs-glass-blur)) saturate(120%);
  -webkit-backdrop-filter: blur(var(--vs-glass-blur)) saturate(120%);
  box-shadow: var(--vs-card-shadow);
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.panel-label {
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--vs-muted);
  display: flex;
  align-items: center;
}

/* History */
.history-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 8px 10px;
  border-radius: 10px;
  margin-bottom: 4px;
  background: var(--vs-movie-bg);
  border: 1px solid var(--vs-border);
  transition: background 0.18s ease;
}

.history-item:hover { background: var(--vs-movie-hover); }

.history-emoji { font-size: 1.1rem; line-height: 1.4; flex-shrink: 0; }

.history-body  { min-width: 0; }

.history-movie {
  color: var(--vs-text);
  font-weight: 600;
  font-size: 0.88rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.history-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.76rem;
  color: var(--vs-muted);
  margin-top: 1px;
}

.history-rating { color: #F59E0B; font-weight: 600; }

.empty-history {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 20px 0;
  text-align: center;
}

.empty-history p {
  margin: 0;
  font-size: 0.82rem;
  color: var(--vs-muted);
  max-width: 22ch;
  line-height: 1.5;
}

/* How it works */
.how-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 14px;
}

.how-item:last-child { margin-bottom: 0; }

.how-icon {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.how-title {
  font-weight: 600;
  font-size: 0.86rem;
  color: var(--vs-text);
  margin-bottom: 2px;
}

.how-desc {
  font-size: 0.78rem;
  color: var(--vs-muted);
  line-height: 1.45;
}
</style>
