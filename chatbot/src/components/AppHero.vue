<template>
  <v-sheet class="hero pa-5 mb-4" rounded="xl" elevation="0">
    <div class="hero-top">
      <div>
        <p class="kicker">Laboratorio Emocional</p>
        <h1 class="hero-title">Valor Sentimental</h1>
      </div>
      <v-chip size="small" variant="tonal" color="amber-darken-2">Usuario {{ userIdLabel }}</v-chip>
    </div>
    <p class="hero-subtitle">
      Analiza texto en espanol, detecta valencia con modelo circunflejo y recomienda peliculas
      en modo novedad o afinidad.
    </p>
  </v-sheet>
</template>

<script setup>
defineProps({
  userIdLabel: {
    type: String,
    default: "anon",
  },
});
</script>

<style scoped>
.hero {
  border: 1px solid color-mix(in srgb, var(--vs-border), transparent 35%);
  background:
    linear-gradient(130deg, #10253de6, #152840d1),
    repeating-linear-gradient(45deg, #ffffff08 0, #ffffff08 1px, transparent 1px, transparent 9px);
  backdrop-filter: blur(8px);
}

.hero-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.kicker {
  margin: 0;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  font-size: 0.72rem;
  color: #f3c76a;
}

.hero-title {
  margin: 4px 0 0;
  font-family: "Fraunces", serif;
  font-size: clamp(1.4rem, 3vw, 2rem);
  line-height: 1.1;
}

.hero-subtitle {
  margin: 12px 0 0;
  max-width: 74ch;
  color: var(--vs-muted);
  line-height: 1.45;
}

@media (max-width: 960px) {
  .hero-top {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
