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
  position: relative;
  overflow: hidden;
  border: 2px solid var(--vs-border);
  background: linear-gradient(135deg, rgba(26, 31, 58, 0.5) 0%, rgba(30, 41, 82, 0.4) 100%);
  box-shadow: 
    0 8px 32px rgba(212, 175, 55, 0.15),
    inset 0 0 50px rgba(212, 175, 55, 0.05),
    0 0 0 1px rgba(212, 175, 55, 0.1);
  backdrop-filter: blur(30px) saturate(150%);
  -webkit-backdrop-filter: blur(30px) saturate(150%);
  animation: vipGlowPulse 6s ease-in-out infinite;
}

@keyframes vipGlowPulse {
  0%, 100% {
    box-shadow: 
      0 8px 32px rgba(212, 175, 55, 0.15),
      inset 0 0 50px rgba(212, 175, 55, 0.05),
      0 0 0 1px rgba(212, 175, 55, 0.1);
  }
  50% {
    box-shadow: 
      0 8px 32px rgba(212, 175, 55, 0.3),
      inset 0 0 50px rgba(212, 175, 55, 0.1),
      0 0 30px rgba(212, 175, 55, 0.2);
  }
}

.hero::before {
  content: '';
  position: absolute;
  top: -50%;
  right: -10%;
  width: 300px;
  height: 300px;
  background: radial-gradient(circle, rgba(212, 175, 55, 0.3) 0%, transparent 70%);
  border-radius: 50%;
  pointer-events: none;
  animation: liquidFlow 8s ease-in-out infinite;
}

.hero::after {
  content: '';
  position: absolute;
  bottom: -30%;
  left: -5%;
  width: 250px;
  height: 250px;
  background: radial-gradient(circle, rgba(102, 126, 234, 0.2) 0%, transparent 70%);
  border-radius: 50%;
  pointer-events: none;
}

@keyframes liquidFlow {
  0%, 100% { transform: translate(0, 0); }
  50% { transform: translate(10px, -10px); }
}

.hero-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  position: relative;
  z-index: 1;
}

.kicker {
  margin: 0;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  font-size: 0.75rem;
  font-weight: 700;
  background: linear-gradient(90deg, #d4af37 0%, #f4e4c1 50%, #d4af37 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.hero-title {
  margin: 8px 0 0;
  font-family: "Fraunces", serif;
  font-size: clamp(1.8rem, 4vw, 2.4rem);
  line-height: 1.2;
  background: linear-gradient(135deg, #f0f6ff 0%, #d4af37 50%, #f0f6ff 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  font-weight: 700;
  text-shadow: 0 0 30px rgba(212, 175, 55, 0.3);
}

.hero-subtitle {
  margin: 16px 0 16px;
  max-width: 74ch;
  color: var(--vs-muted);
  line-height: 1.6;
  position: relative;
  z-index: 1;
}

:deep(.v-chip) {
  background: linear-gradient(135deg, rgba(212, 175, 55, 0.2), rgba(212, 175, 55, 0.1)) !important;
  border: 1px solid var(--vs-gold) !important;
  color: var(--vs-gold) !important;
  font-weight: 600;
  box-shadow: 0 0 15px rgba(212, 175, 55, 0.3);
}

:deep(.v-btn) {
  background: linear-gradient(135deg, #667eea, #764ba2) !important;
  color: white !important;
  box-shadow: 0 8px 20px rgba(102, 126, 234, 0.4);
  transition: all 0.3s ease;
}

:deep(.v-btn):hover {
  box-shadow: 0 12px 30px rgba(102, 126, 234, 0.6);
  transform: translateY(-2px);
}

@media (max-width: 960px) {
  .hero-top {
    flex-direction: column;
    align-items: flex-start;
  }

  .hero-title {
    font-size: clamp(1.5rem, 3vw, 2rem);
  }
}
</style>
