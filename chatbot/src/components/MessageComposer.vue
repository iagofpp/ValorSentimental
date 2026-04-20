<template>
  <v-card class="composer-card mt-4" rounded="xl" elevation="0">
    <v-card-text>
      <v-textarea
        :model-value="input"
        label="Escribe tu texto"
        placeholder="Ejemplo: hoy me siento con energia pero algo nervioso"
        auto-grow
        rows="2"
        variant="outlined"
        color="amber-darken-1"
        hide-details
        :disabled="loading"
        @update:model-value="$emit('update:input', $event)"
        @keydown.enter.exact.prevent="$emit('analyze')"
      />
      <div class="composer-actions">
        <v-btn
          color="amber-darken-1"
          variant="flat"
          :loading="loading"
          :disabled="loading"
          prepend-icon="mdi-brain"
          @click="$emit('analyze')"
        >
          Analizar texto
        </v-btn>
        <v-select
          :model-value="estrategia"
          :items="['v1', 'v2', 'v3']"
          label="Estrategia"
          variant="outlined"
          color="amber-darken-1"
          density="comfortable"
          hide-details
          class="estrategia-select"
          :disabled="loading"
          @update:model-value="$emit('update:estrategia', $event)"
        />
      </div>
    </v-card-text>
  </v-card>
</template>

<script setup>
defineProps({
  input: {
    type: String,
    default: "",
  },
  loading: {
    type: Boolean,
    default: false,
  },
  estrategia: {
    type: String,
    default: "v1",
  }
});

defineEmits(["update:input", "analyze", "update:estrategia"]);
</script>

<style scoped>
.composer-card {
  border: 1.5px solid var(--vs-border);
  background: var(--vs-panel);
  backdrop-filter: blur(20px) saturate(120%);
  -webkit-backdrop-filter: blur(20px) saturate(120%);
  box-shadow: 0 8px 32px rgba(212, 175, 55, 0.1), inset 0 0 30px rgba(212, 175, 55, 0.03);
  transition: all 0.3s ease;
}

.composer-card:focus-within {
  box-shadow: 0 8px 32px rgba(212, 175, 55, 0.2), inset 0 0 30px rgba(212, 175, 55, 0.08);
  border-color: rgba(212, 175, 55, 0.4);
}

.composer-actions {
  margin-top: 14px;
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

:deep(.v-textarea) {
  background: rgba(255, 255, 255, 0.02) !important;
}

:deep(.v-field__input) {
  color: var(--vs-text) !important;
  font-weight: 500;
}

:deep(.v-field__outline__start),
:deep(.v-field__outline__end) {
  border-color: rgba(212, 175, 55, 0.2) !important;
}

:deep(.v-btn) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
  color: white !important;
  box-shadow: 0 8px 20px rgba(102, 126, 234, 0.4);
  font-weight: 600;
  transition: all 0.3s ease;
}

:deep(.v-btn):hover:not(:disabled) {
  box-shadow: 0 12px 30px rgba(102, 126, 234, 0.6);
  transform: translateY(-2px);
}
</style>
