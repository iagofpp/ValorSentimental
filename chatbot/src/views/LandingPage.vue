<template>
  <v-main class="landing-main">

    <!-- ── Navbar ── -->
    <header class="landing-nav">
      <div class="nav-content">
        <div class="nav-brand">
          <v-icon color="primary" size="22">mdi-movie-open-play-outline</v-icon>
          <span class="nav-title">Valor Sentimental</span>
        </div>
        <div class="nav-actions">
          <v-btn icon size="small" variant="text" class="mr-1" :title="isDark ? 'Modo claro' : 'Modo oscuro'" @click="toggleTheme">
            <v-icon size="18">{{ isDark ? 'mdi-weather-sunny' : 'mdi-weather-night' }}</v-icon>
          </v-btn>
          <v-btn color="primary" variant="flat" rounded="lg" size="small" to="/chat" prepend-icon="mdi-chat-outline">
            Ir al chat
          </v-btn>
        </div>
      </div>
    </header>

    <!-- ── Hero ── -->
    <section class="hero-section">
      <div class="hero-blob hero-blob-1" />
      <div class="hero-blob hero-blob-2" />
      <div class="hero-inner">
        <div class="hero-badge">
          <v-icon size="13" color="primary" class="mr-1">mdi-star-four-points</v-icon>
          Análisis emocional · Recomendación cinematográfica
        </div>
        <h1 class="hero-title">
          Tu mood,<br />tu película perfecta.
        </h1>
        <p class="hero-desc">
          Cuéntanos cómo te sientes. Analizamos tus emociones con inteligencia artificial
          y te recomendamos la película más adecuada para tu estado de ánimo.
        </p>
        <div class="hero-cta-row">
          <v-btn
            color="primary"
            variant="flat"
            size="large"
            rounded="xl"
            to="/chat"
            prepend-icon="mdi-movie-open-play-outline"
            class="cta-btn"
          >
            Comenzar ahora
          </v-btn>
          <div class="emotion-row" title="6 emociones básicas detectadas">
            <span v-for="(info, key) in EMOTIONS" :key="key" class="emotion-pill" :style="{ background: info.color + '22', borderColor: info.color + '44' }">
              {{ info.emoji }}
            </span>
          </div>
        </div>
      </div>
    </section>

    <!-- ── How it works ── -->
    <section class="section">
      <div class="section-inner">
        <p class="section-eyebrow">El proceso</p>
        <h2 class="section-title">¿Cómo funciona?</h2>
        <p class="section-sub">En tres pasos sencillos pasamos de tus palabras a tu película perfecta.</p>
        <div class="steps-grid">
          <div v-for="step in steps" :key="step.num" class="step-card">
            <div class="step-num-badge">{{ step.num }}</div>
            <div class="step-icon-wrap" :style="{ background: step.color + '18', borderColor: step.color + '30' }">
              <v-icon :color="step.iconColor" size="26">{{ step.icon }}</v-icon>
            </div>
            <h3 class="step-title">{{ step.title }}</h3>
            <p class="step-desc">{{ step.desc }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- ── Emotional Model ── -->
    <section class="section section-alt">
      <div class="section-inner">
        <div class="model-grid">
          <div class="model-text">
            <p class="section-eyebrow">Modelo emocional</p>
            <h2 class="section-title text-left">El espacio circunflejo</h2>
            <p class="model-desc">
              Detectamos emociones con un <strong>modelo transformer de Hugging Face</strong>
              entrenado en las <strong>6 emociones básicas de Ekman</strong>.
            </p>
            <p class="model-desc mt-3">
              Cada emoción se mapea al <strong>modelo circunflejo de Russell</strong>:
              un espacio bidimensional de <em>valencia</em> (positivo ↔ negativo)
              × <em>arousal</em> (activación alta ↔ baja). Esto nos permite no solo
              identificar qué sientes, sino con qué intensidad y hacia dónde guiarte.
            </p>
            <div class="emotion-chips mt-4">
              <v-chip
                v-for="(info, key) in EMOTIONS"
                :key="key"
                size="small"
                variant="flat"
                :style="{ background: info.color + '22', color: info.color, border: '1px solid ' + info.color + '55' }"
                class="emotion-chip"
              >
                {{ info.emoji }} {{ info.label }}
              </v-chip>
            </div>
          </div>
          <div class="circumplex-wrap">
            <div class="circumplex">
              <div class="axis-line axis-h" />
              <div class="axis-line axis-v" />
              <span class="axis-label top">Alta activación</span>
              <span class="axis-label bottom">Baja activación</span>
              <span class="axis-label left">Negativo</span>
              <span class="axis-label right">Positivo</span>
              <div
                v-for="(e, key) in circomplexPositions"
                :key="key"
                class="cx-dot"
                :style="{
                  left:       e.x + '%',
                  top:        e.y + '%',
                  background: EMOTIONS[key].color + '22',
                  borderColor:EMOTIONS[key].color,
                  color:      EMOTIONS[key].color,
                }"
              >
                {{ EMOTIONS[key].emoji }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ── Algorithms ── -->
    <section class="section">
      <div class="section-inner">
        <p class="section-eyebrow">Estrategias de recomendación</p>
        <h2 class="section-title">Tres algoritmos</h2>
        <p class="section-sub">Cada estrategia modela de forma distinta la relación entre emoción y película.</p>
        <div class="algo-grid">
          <div v-for="algo in algorithms" :key="algo.key" class="algo-card" :style="{ '--a': algo.color }">
            <div class="algo-top">
              <v-chip size="x-small" variant="flat" :style="{ background: algo.color + '20', color: algo.color }" class="mr-2">
                {{ algo.key }}
              </v-chip>
              <span class="algo-name">{{ algo.name }}</span>
            </div>
            <p class="algo-desc">{{ algo.desc }}</p>
            <div class="algo-tags">
              <span v-for="tag in algo.tags" :key="tag" class="algo-tag">{{ tag }}</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ── Tech stack ── -->
    <section class="section section-alt">
      <div class="section-inner">
        <p class="section-eyebrow">Stack tecnológico</p>
        <h2 class="section-title">Herramientas usadas</h2>
        <div class="tech-grid">
          <div v-for="tech in techStack" :key="tech.name" class="tech-card">
            <v-icon :color="tech.color" size="30" class="mb-2">{{ tech.icon }}</v-icon>
            <div class="tech-name">{{ tech.name }}</div>
            <div class="tech-role">{{ tech.role }}</div>
          </div>
        </div>
      </div>
    </section>

    <!-- ── CTA Footer ── -->
    <section class="section cta-section">
      <div class="section-inner cta-inner">
        <v-icon size="36" color="primary" class="mb-4">mdi-movie-open-star-outline</v-icon>
        <h2 class="cta-title">¿Listo para descubrir tu película?</h2>
        <p class="cta-sub">Escribe cómo te sientes y te encontramos la película perfecta.</p>
        <v-btn color="primary" variant="flat" size="large" rounded="xl" to="/chat" class="mt-6 cta-btn">
          Comenzar ahora →
        </v-btn>
      </div>
    </section>

    <footer class="landing-footer">
      <div class="footer-inner">
        <div class="footer-brand">
          <v-icon color="primary" size="15" class="mr-1">mdi-movie-open-play-outline</v-icon>
          Valor Sentimental
        </div>
        <p class="footer-copy">Proyecto de investigación en recomendación cinematográfica emocional · 2026</p>
      </div>
    </footer>

  </v-main>
</template>

<script setup>
import { computed } from "vue";
import { useTheme } from "vuetify";
import { EMOTIONS } from "../constants/emotions";

const theme  = useTheme();
const isDark = computed(() => theme.global.current.value.dark);
function toggleTheme() {
  theme.global.name.value = isDark.value ? "vsLight" : "vsDark";
}

const steps = [
  {
    num: "01",
    icon: "mdi-message-text-outline",
    iconColor: "primary",
    color: "#667eea",
    title: "Cuéntanos cómo te sientes",
    desc: "Escribe libremente sobre tu estado de ánimo. No hay respuestas incorrectas — cualquier texto funciona.",
  },
  {
    num: "02",
    icon: "mdi-brain",
    iconColor: "purple",
    color: "#764ba2",
    title: "Analizamos tus emociones",
    desc: "Un modelo de inteligencia artificial detecta tus emociones y calcula tu posición en el espacio circunflejo.",
  },
  {
    num: "03",
    icon: "mdi-filmstrip",
    iconColor: "amber-darken-1",
    color: "#d4af37",
    title: "Tu película perfecta",
    desc: "Según tu emoción dominante y valencia, el sistema selecciona películas en modo novedad o afinidad.",
  },
];

const algorithms = [
  {
    key:   "v1",
    name:  "Estrategia Básica",
    color: "#667eea",
    desc:  "Clasifica el ánimo como positivo o negativo. Estado positivo → recomienda películas no vistas (modo novedad). Estado negativo → busca películas similares a tus favoritas (modo afinidad).",
    tags:  ["Valencia binaria", "Simple", "Historial"],
  },
  {
    key:   "v2",
    name:  "Estrategia Avanzada",
    color: "#764ba2",
    desc:  "Calcula una valencia continua y el nivel de arousal para obtener un índice de «confort emocional» objetivo. Selecciona películas que maximicen el movimiento hacia ese estado óptimo.",
    tags:  ["Valencia continua", "Arousal", "Confort target"],
  },
  {
    key:   "v3",
    name:  "Estrategia Experimental",
    color: "#d4af37",
    desc:  "Rastrea el historial de arousal para modelar la trayectoria emocional en el tiempo. Usa el espacio circunflejo completo para guiarte hacia un estado emocional específico sesión a sesión.",
    tags:  ["Historial arousal", "Circunflejo", "Trayectoria"],
  },
];

const techStack = [
  { name: "Python",        icon: "mdi-language-python",     color: "#3776ab", role: "Backend principal"         },
  { name: "Flask",         icon: "mdi-flask-outline",        color: "#000000", role: "API REST"                  },
  { name: "Transformers",  icon: "mdi-robot-outline",        color: "#ff9500", role: "Detección de emociones"    },
  { name: "SQLite",        icon: "mdi-database-outline",     color: "#0099cc", role: "Persistencia de datos"     },
  { name: "Vue 3",         icon: "mdi-vuejs",                color: "#42b883", role: "Interfaz de usuario"       },
  { name: "Vuetify 4",     icon: "mdi-material-design",      color: "#1867c0", role: "Componentes UI"            },
  { name: "Vite",          icon: "mdi-lightning-bolt",       color: "#646cff", role: "Build tool"                },
  { name: "MovieLens",     icon: "mdi-filmstrip-box-multiple",color: "#e53e3e", role: "Catálogo de películas"    },
];

/* Positions of each emotion in the circumplex (0–100, top-left origin) */
const circomplexPositions = {
  joy:      { x: 68, y: 20 },
  surprise: { x: 75, y: 12 },
  fear:     { x: 28, y: 18 },
  anger:    { x: 22, y: 30 },
  disgust:  { x: 25, y: 55 },
  sadness:  { x: 30, y: 75 },
  others:   { x: 50, y: 50 },
};
</script>

<style scoped>
/* ── Layout ─────────────────────────────────────── */
.landing-main {
  min-height: 100vh;
  color: var(--vs-text);
}

/* ── Navbar ─────────────────────────────────────── */
.landing-nav {
  position: sticky;
  top: 0;
  z-index: 100;
  background: var(--vs-panel);
  backdrop-filter: blur(var(--vs-glass-blur));
  -webkit-backdrop-filter: blur(var(--vs-glass-blur));
  border-bottom: 1px solid var(--vs-border);
}

.nav-content {
  max-width: 1100px;
  margin: 0 auto;
  padding: 14px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.nav-brand {
  display: flex;
  align-items: center;
  gap: 9px;
  font-family: "Fraunces", serif;
  font-size: 1.1rem;
  font-weight: 700;
  color: var(--vs-text);
}

.nav-title { letter-spacing: -0.01em; }

.nav-actions {
  display: flex;
  align-items: center;
  gap: 6px;
}

/* ── Hero ─────────────────────────────────────── */
.hero-section {
  position: relative;
  overflow: hidden;
  padding: 90px 24px 70px;
  text-align: center;
}

.hero-blob {
  position: absolute;
  border-radius: 50%;
  pointer-events: none;
}

.hero-blob-1 {
  top: -20%;
  right: -5%;
  width: 520px;
  height: 520px;
  background: radial-gradient(circle, rgba(102,126,234,0.12) 0%, transparent 70%);
  animation: liquidFloat 12s ease-in-out infinite;
}

.hero-blob-2 {
  bottom: -15%;
  left: -5%;
  width: 420px;
  height: 420px;
  background: radial-gradient(circle, rgba(118,75,162,0.09) 0%, transparent 70%);
  animation: liquidFloat 15s ease-in-out infinite reverse;
}

.hero-inner {
  position: relative;
  z-index: 1;
  max-width: 760px;
  margin: 0 auto;
  animation: fadeInUp 0.6s ease both;
}

.hero-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: #667eea;
  background: rgba(102,126,234,0.1);
  border: 1px solid rgba(102,126,234,0.2);
  border-radius: 999px;
  padding: 4px 14px;
  margin-bottom: 24px;
}

.hero-title {
  font-family: "Fraunces", serif;
  font-size: clamp(2.4rem, 6vw, 4rem);
  font-weight: 700;
  line-height: 1.15;
  color: var(--vs-text);
  margin: 0 0 20px;
}

.hero-desc {
  font-size: clamp(0.96rem, 2vw, 1.1rem);
  color: var(--vs-muted);
  max-width: 54ch;
  margin: 0 auto 36px;
  line-height: 1.7;
}

.hero-cta-row {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 20px;
  flex-wrap: wrap;
}

.cta-btn {
  font-weight: 700;
  letter-spacing: 0.01em;
  box-shadow: 0 6px 20px rgba(102,126,234,0.3);
}

.emotion-row {
  display: flex;
  gap: 6px;
}

.emotion-pill {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  border: 1px solid;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1rem;
  transition: transform 0.2s ease;
}

.emotion-pill:hover { transform: scale(1.15); }

/* ── Section scaffolding ──────────────────────── */
.section {
  padding: 72px 24px;
}

.section-alt {
  background: var(--vs-section-alt);
}

.section-inner {
  max-width: 1100px;
  margin: 0 auto;
}

.section-eyebrow {
  margin: 0 0 8px;
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: #667eea;
}

.section-title {
  font-family: "Fraunces", serif;
  font-size: clamp(1.6rem, 3.5vw, 2.2rem);
  font-weight: 700;
  line-height: 1.2;
  color: var(--vs-text);
  margin: 0 0 12px;
  text-align: center;
}

.section-title.text-left { text-align: left; }

.section-sub {
  text-align: center;
  color: var(--vs-muted);
  font-size: 0.96rem;
  max-width: 56ch;
  margin: 0 auto 12px;
  line-height: 1.6;
}

/* ── Steps ────────────────────────────────────── */
.steps-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 20px;
  margin-top: 40px;
}

.step-card {
  background: var(--vs-panel);
  border: 1px solid var(--vs-border);
  border-radius: 20px;
  padding: 28px;
  backdrop-filter: blur(var(--vs-glass-blur));
  box-shadow: var(--vs-card-shadow);
  position: relative;
  transition: box-shadow 0.25s ease, transform 0.2s ease;
}

.step-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 8px 28px rgba(102,126,234,0.15);
}

.step-num-badge {
  position: absolute;
  top: 20px;
  right: 20px;
  font-size: 0.7rem;
  font-weight: 800;
  color: var(--vs-muted);
  letter-spacing: 0.05em;
  opacity: 0.6;
}

.step-icon-wrap {
  width: 52px;
  height: 52px;
  border-radius: 14px;
  border: 1px solid;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 18px;
}

.step-title {
  font-size: 1rem;
  font-weight: 700;
  color: var(--vs-text);
  margin: 0 0 8px;
}

.step-desc {
  font-size: 0.86rem;
  color: var(--vs-muted);
  line-height: 1.6;
  margin: 0;
}

/* ── Emotional model ──────────────────────────── */
.model-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 52px;
  align-items: center;
}

@media (max-width: 800px) {
  .model-grid { grid-template-columns: 1fr; }
}

.model-desc {
  color: var(--vs-muted);
  line-height: 1.7;
  font-size: 0.95rem;
  margin: 0;
}

.emotion-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.emotion-chip { font-weight: 600; }

/* Circumplex diagram */
.circumplex-wrap {
  display: flex;
  justify-content: center;
}

.circumplex {
  position: relative;
  width: 320px;
  height: 320px;
  border: 1px solid var(--vs-border);
  border-radius: 16px;
  background: var(--vs-panel);
  backdrop-filter: blur(var(--vs-glass-blur));
}

.axis-line {
  position: absolute;
  background: var(--vs-border);
}

.axis-h {
  top: 50%;
  left: 8%;
  right: 8%;
  height: 1px;
}

.axis-v {
  left: 50%;
  top: 8%;
  bottom: 8%;
  width: 1px;
}

.axis-label {
  position: absolute;
  font-size: 0.62rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--vs-muted);
}

.axis-label.top    { top: 4px;   left: 50%; transform: translateX(-50%); }
.axis-label.bottom { bottom: 4px;left: 50%; transform: translateX(-50%); }
.axis-label.left   { left: 4px;  top: 50%;  transform: translateY(-50%) rotate(-90deg); font-size: 0.55rem; }
.axis-label.right  { right: 4px; top: 50%;  transform: translateY(-50%) rotate(90deg);  font-size: 0.55rem; }

.cx-dot {
  position: absolute;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 2px solid;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1rem;
  transform: translate(-50%, -50%);
  cursor: default;
  transition: transform 0.2s ease;
  backdrop-filter: blur(4px);
}

.cx-dot:hover { transform: translate(-50%, -50%) scale(1.2); }

/* ── Algorithms ───────────────────────────────── */
.algo-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 20px;
  margin-top: 40px;
}

.algo-card {
  background: var(--vs-panel);
  border: 1px solid var(--vs-border);
  border-top: 3px solid var(--a, #667eea);
  border-radius: 16px;
  padding: 24px;
  backdrop-filter: blur(var(--vs-glass-blur));
  box-shadow: var(--vs-card-shadow);
  transition: box-shadow 0.25s ease, transform 0.2s ease;
}

.algo-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 28px rgba(102,126,234,0.13);
}

.algo-top {
  display: flex;
  align-items: center;
  margin-bottom: 14px;
}

.algo-name {
  font-weight: 700;
  font-size: 0.96rem;
  color: var(--vs-text);
}

.algo-desc {
  font-size: 0.85rem;
  color: var(--vs-muted);
  line-height: 1.65;
  margin: 0 0 16px;
}

.algo-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.algo-tag {
  font-size: 0.7rem;
  font-weight: 600;
  padding: 3px 10px;
  border-radius: 999px;
  background: rgba(102,126,234,0.1);
  color: #667eea;
  border: 1px solid rgba(102,126,234,0.2);
}

/* ── Tech stack ───────────────────────────────── */
.tech-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(130px, 1fr));
  gap: 16px;
  margin-top: 40px;
}

.tech-card {
  background: var(--vs-panel);
  border: 1px solid var(--vs-border);
  border-radius: 14px;
  padding: 20px 14px;
  text-align: center;
  backdrop-filter: blur(var(--vs-glass-blur));
  box-shadow: var(--vs-card-shadow);
  transition: box-shadow 0.2s ease, transform 0.2s ease;
}

.tech-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(102,126,234,0.12);
}

.tech-name {
  font-weight: 700;
  font-size: 0.86rem;
  color: var(--vs-text);
  margin-bottom: 3px;
}

.tech-role {
  font-size: 0.72rem;
  color: var(--vs-muted);
}

/* ── CTA section ──────────────────────────────── */
.cta-section { padding: 80px 24px; }

.cta-inner {
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.cta-title {
  font-family: "Fraunces", serif;
  font-size: clamp(1.5rem, 3.5vw, 2rem);
  font-weight: 700;
  color: var(--vs-text);
  margin: 0 0 12px;
}

.cta-sub {
  color: var(--vs-muted);
  font-size: 0.96rem;
  margin: 0;
}

/* ── Footer ───────────────────────────────────── */
.landing-footer {
  border-top: 1px solid var(--vs-border);
  padding: 24px;
}

.footer-inner {
  max-width: 1100px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}

.footer-brand {
  display: flex;
  align-items: center;
  font-weight: 700;
  font-size: 0.86rem;
  color: var(--vs-text);
}

.footer-copy {
  font-size: 0.76rem;
  color: var(--vs-muted);
  margin: 0;
  text-align: center;
}
</style>
