<template>
  <v-col cols="12" md="4">
    <v-card class="panel-card" rounded="xl" elevation="0">
      <v-card-title class="panel-title panel-title-row">
        <span>Tu historial reciente</span>
        <v-btn
          size="small"
          variant="tonal"
          color="error"
          prepend-icon="mdi-delete-sweep-outline"
          :disabled="!history.length || clearLoading"
          @click="emit('clear-history')"
        >
          Borrar
        </v-btn>
      </v-card-title>
      <v-card-text>
        <v-list v-if="history.length" density="compact" bg-color="transparent">
          <v-list-item v-for="item in history.slice(0, 8)" :key="item.id" class="history-item">
            <template #title>
              <span class="history-movie">{{ item.title || item.movie_id }}</span>
            </template>
            <template #subtitle>
              <span class="history-meta">
                {{ item.emotion || "neutral" }}{{ item.user_rating != null ? ` · ${item.user_rating}/5` : "" }}
              </span>
            </template>
          </v-list-item>
        </v-list>
        <v-alert v-else type="info" variant="tonal" density="comfortable">
          Aun no hay peliculas marcadas como vistas.
        </v-alert>
      </v-card-text>
    </v-card>

    <v-card class="panel-card mt-4" rounded="xl" elevation="0">
      <v-card-title class="panel-title">Como funciona</v-card-title>
      <v-card-text>
        <v-list density="compact" bg-color="transparent">
          <v-list-item prepend-icon="mdi-emoticon-outline" title="Estado positivo">
            <template #subtitle>Prioriza recomendaciones nuevas frente a tu historial.</template>
          </v-list-item>
          <v-list-item prepend-icon="mdi-heart-outline" title="Estado negativo">
            <template #subtitle>Busca peliculas mas cercanas a lo que te gusto.</template>
          </v-list-item>
          <v-list-item prepend-icon="mdi-chart-bell-curve" title="Seguimiento post-visionado">
            <template #subtitle>Compara emocion y valencia antes y despues.</template>
          </v-list-item>
        </v-list>
      </v-card-text>
    </v-card>
  </v-col>
</template>

<script setup>
defineProps({
  history: {
    type: Array,
    default: () => [],
  },
  clearLoading: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits(["clear-history"]);
</script>

<style scoped>
.panel-card {
  border: 1.5px solid var(--vs-border);
  background: var(--vs-panel);
  backdrop-filter: blur(20px) saturate(120%);
  -webkit-backdrop-filter: blur(20px) saturate(120%);
  box-shadow: 0 8px 32px rgba(212, 175, 55, 0.1), inset 0 0 30px rgba(212, 175, 55, 0.03);
}

.panel-title {
  font-family: "Fraunces", serif;
  letter-spacing: 0.02em;
}

.panel-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.history-item {
  border-radius: 10px;
  margin-bottom: 6px;
  background: rgba(255, 255, 255, 0.05);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border: 1px solid rgba(212, 175, 55, 0.1);
  transition: all 0.3s ease;
}

.history-item:hover {
  background: rgba(255, 255, 255, 0.08);
  border-color: rgba(212, 175, 55, 0.2);
  box-shadow: 0 4px 12px rgba(212, 175, 55, 0.1);
}

.history-movie {
  color: #f0f6ff;
  font-weight: 600;
}

.history-meta {
  color: var(--vs-muted);
}
</style>
