<template>
  <v-sheet class="hero pa-5 mb-4" rounded="xl" elevation="0">
    <div class="hero-top">
      <div>
        <p class="kicker">Laboratorio Emocional</p>
        <h1 class="hero-title">Valor Sentimental</h1>
      </div>
      <v-chip size="small" variant="tonal" color="primary">Usuario {{ userIdLabel }}</v-chip>
    </div>
    <p class="hero-subtitle">
      Analiza texto en espanol, detecta valencia con modelo circunflejo y recomienda peliculas
      en modo novedad o afinidad.
    </p>
    <v-btn variant="tonal" @click="toggleTheme">
      Cambiar tema
    </v-btn>
  </v-sheet>
</template>

<script setup>
import { useTheme } from 'vuetify'

const theme = useTheme()

function toggleTheme() {
  theme.global.name.value = theme.global.current.value.dark ? 'vsLight' : 'vsDark'
}
  
defineProps({
  userIdLabel: {
    type: String,
    default: "anon",
  },
});
</script>

<style scoped>
.hero {
  border: 1px solid color-mix(in srgb, var(--vs-border), transparent 55%);
  background: linear-gradient(135deg, var(--vs-glass-bg-a), var(--vs-glass-bg-b));
  box-shadow: var(--vs-glass-shadow);
  backdrop-filter: blur(14px) saturate(130%);
  -webkit-backdrop-filter: blur(14px) saturate(130%);
}

.hero::before {
  background:
    radial-gradient(600px 220px at 20% 0%,
      rgba(255,255,255,0.65),
      rgba(255,255,255,0) 60%),
    repeating-linear-gradient(
      45deg,
      var(--vs-glass-stripe) 0,
      var(--vs-glass-stripe) 1px,
      transparent 1px,
      transparent 12px
    );
}

.hero-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.kicker {
  margin: 0;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  font-size: 0.72rem;
  font-weight: 650;
  color: color-mix(in srgb, #b45309, #000 10%); /* ámbar más “ink” */
}

.hero-title {
  margin: 6px 0 0;
  font-family: "Fraunces", serif;
  font-size: clamp(1.55rem, 3vw, 2.15rem);
  line-height: 1.1;
  color: color-mix(in srgb, #0f172a, transparent 5%);
}

.hero-subtitle {
  margin: 14px 0 0;
  max-width: 74ch;
  color: color-mix(in srgb, #0f172a, transparent 35%);
  line-height: 1.55;
}

@media (max-width: 960px) {
  .hero-top {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
