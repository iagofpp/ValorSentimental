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
});

defineEmits(["update:input", "analyze"]);
</script>

<style scoped>
.composer-card {
  border: 1px solid color-mix(in srgb, var(--vs-border), transparent 40%);
  background: var(--vs-panel);
  backdrop-filter: blur(5px);
}

.composer-actions {
  margin-top: 10px;
  display: flex;
  justify-content: flex-end;
}
</style>
