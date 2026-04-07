import { createApp } from "vue";
import App from "./App.vue";
import "vuetify/styles";
import "@mdi/font/css/materialdesignicons.css";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import * as directives from "vuetify/directives";

// Estilos globales glassmorphism + liquid + VIP
const globalStyles = document.createElement("style");
globalStyles.textContent = `
  :root {
    /* Colores VIP - Dorado y Plateado */
    --vip-gold: #d4af37;
    --vip-gold-light: #f4e4c1;
    --vip-silver: #c0c0c0;
    --vip-platinum: #e8e8e8;
    
    /* Glassmorphism */
    --glass-blur: 25px;
    --glass-opacity: 0.25;
    --glass-border: 1px solid rgba(255, 255, 255, 0.18);
    
    /* Colores modernos */
    --primary-gradient: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    --secondary-gradient: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
    --accent-gold: #d4af37;
    --dark-bg: #0a0e27;
    --darker-bg: #05070a;
  }

  * {
    box-sizing: border-box;
  }

  html, body {
    margin: 0;
    padding: 0;
    overflow-x: hidden;
  }

  body {
    background: linear-gradient(135deg, #0a0e27 0%, #1a1f3a 50%, #0d1626 100%);
    background-attachment: fixed;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
    color: #f0f0f0;
  }

  /* Animación de fondo animado */
  @keyframes gradientShift {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
  }

  /* Efecto glow VIP */
  @keyframes vipGlow {
    0%, 100% { box-shadow: 0 0 20px rgba(212, 175, 55, 0.5), inset 0 0 20px rgba(212, 175, 55, 0.1); }
    50% { box-shadow: 0 0 40px rgba(212, 175, 55, 0.8), inset 0 0 30px rgba(212, 175, 55, 0.2); }
  }

  /* Efecto liquid */
  @keyframes liquidFlow {
    0%, 100% { transform: translateY(0px) rotate(0deg); }
    50% { transform: translateY(-4px) rotate(1deg); }
  }

  .v-app {
    background: transparent !important;
  }
`;
document.head.appendChild(globalStyles);

const vuetify = createVuetify({
  components,
  directives,
  theme: {
    defaultTheme: 'vsDark',
    themes: {
      vsLight: {
        dark: false,
        colors: {
          background: '#f6f7fb',
          surface: '#ffffff',
          primary: '#667eea',
          secondary: '#d4af37',
        },
      },
      vsDark: {
        dark: true,
        colors: {
          background: '#0a0e27',
          surface: 'rgba(30, 41, 82, 0.4)',
          primary: '#667eea',
          secondary: '#d4af37',
          accent: '#764ba2',
          error: '#f5576c',
          warning: '#d4af37',
          info: '#667eea',
          success: '#11bc9d',
        },
      },
    },
  },
  icons: {
    defaultSet: "mdi",
  },
});

createApp(App).use(vuetify).mount("#root");
