<template>
  <v-sheet class="hero pa-5 mb-4" rounded="xl" elevation="0">
    <div class="hero-inner">
      <div class="hero-brand">
        <div class="hero-icon" title="Volver al inicio" role="button" @click="router.push('/')">
          <v-icon size="24" color="amber-darken-1">mdi-movie-open-play-outline</v-icon>
        </div>
        <div>
          <p class="kicker">Recomendador emocional de cine</p>
          <h1 class="hero-title">Valor Sentimental</h1>
        </div>
      </div>

      <div class="hero-controls">
        <v-chip size="small" class="user-chip">
          <v-icon start size="13">mdi-account-circle-outline</v-icon>
          {{ userIdLabel }}
        </v-chip>
        <v-btn
          icon
          size="small"
          variant="text"
          :title="isDark ? 'Modo claro' : 'Modo oscuro'"
          @click="toggleTheme"
        >
          <v-icon size="18">{{ isDark ? 'mdi-weather-sunny' : 'mdi-weather-night' }}</v-icon>
        </v-btn>
      </div>
    </div>

    <p class="hero-subtitle">
      Cuéntame cómo te sientes y te recomendaré la película perfecta para tu estado de ánimo.
    </p>
  </v-sheet>
</template>

<script setup>
import { computed } from "vue";
import { useRouter } from "vue-router";
import { useTheme } from "vuetify";

defineProps({
  userIdLabel: { type: String, default: "anon" },
});

const router = useRouter();
const theme  = useTheme();
const isDark = computed(() => theme.global.current.value.dark);
function toggleTheme() {
  theme.global.name.value = isDark.value ? "vsLight" : "vsDark";
}
</script>

<style scoped>
.hero {
  position: relative;
  overflow: hidden;
  border: 1.5px solid var(--vs-border);
  background: var(--vs-hero-bg);
  box-shadow: var(--vs-hero-shadow);
  backdrop-filter: blur(var(--vs-glass-blur)) saturate(150%);
  -webkit-backdrop-filter: blur(var(--vs-glass-blur)) saturate(150%);
}

.hero::before {
  content: '';
  position: absolute;
  top: -60%;
  right: -5%;
  width: 260px;
  height: 260px;
  background: radial-gradient(circle, rgba(102,126,234,0.12) 0%, transparent 70%);
  border-radius: 50%;
  pointer-events: none;
  animation: liquidFloat 10s ease-in-out infinite;
}

.hero-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  position: relative;
  z-index: 1;
}

.hero-brand {
  display: flex;
  align-items: center;
  gap: 14px;
}

.hero-icon {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: rgba(212,175,55,0.1);
  border: 1px solid rgba(212,175,55,0.25);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  cursor: pointer;
  transition: background 0.2s ease, transform 0.2s ease;
}

.hero-icon:hover {
  background: rgba(212,175,55,0.18);
  transform: scale(1.05);
}

.hero-controls {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}

.kicker {
  margin: 0;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  font-size: 0.68rem;
  font-weight: 700;
  color: var(--vs-gold);
  opacity: 0.9;
}

.hero-title {
  margin: 4px 0 0;
  font-family: "Fraunces", serif;
  font-size: clamp(1.4rem, 3.5vw, 2rem);
  line-height: 1.2;
  font-weight: 700;
  color: var(--vs-text);
  letter-spacing: -0.01em;
}

.hero-subtitle {
  margin: 14px 0 0;
  max-width: 72ch;
  color: var(--vs-muted);
  line-height: 1.6;
  font-size: 0.92rem;
  position: relative;
  z-index: 1;
}

.user-chip {
  background: rgba(102,126,234,0.1) !important;
  border: 1px solid rgba(102,126,234,0.25) !important;
  color: #667eea !important;
  font-size: 0.72rem;
}

@media (max-width: 600px) {
  .hero-inner { flex-wrap: wrap; }
  .hero-subtitle { font-size: 0.85rem; }
}
</style>
