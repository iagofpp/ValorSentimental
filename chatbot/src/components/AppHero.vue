<template>
  <header class="hero">
    <div class="hero-inner">
      <div class="hero-brand" title="Volver al inicio" role="button" @click="router.push('/')">
        <v-icon color="primary" size="22">mdi-movie-open-play-outline</v-icon>
        <span class="brand-title">Valor Sentimental</span>
      </div>

      <div class="hero-controls">
        <v-btn
          icon
          size="small"
          variant="text"
          title="Marcar películas vistas"
          @click="$emit('add-viewed')"
        >
          <v-icon size="18">mdi-movie-plus-outline</v-icon>
        </v-btn>

        <v-btn
          v-if="historyCount > 0"
          icon
          size="small"
          variant="text"
          title="Historial de visionado"
          @click="$emit('show-history')"
        >
          <v-badge :content="historyCount" color="amber-darken-1" :max="99">
            <v-icon size="18">mdi-history</v-icon>
          </v-badge>
        </v-btn>

        <v-menu :close-on-content-click="true">
          <template #activator="{ props: menuProps }">
            <v-chip v-bind="menuProps" size="small" class="user-chip" style="cursor:pointer">
              <v-avatar v-if="avatar" start size="18" class="user-chip-avatar">
                <v-img :src="avatar" alt="Foto de perfil" cover />
              </v-avatar>
              <v-icon v-else start size="13">mdi-account-circle-outline</v-icon>
              {{ username || 'Usuario' }}
              <v-icon end size="13">mdi-chevron-down</v-icon>
            </v-chip>
          </template>
          <v-list density="compact" rounded="lg" min-width="180">
            <v-list-item prepend-icon="mdi-cog-outline" @click="router.push('/preferences')">
              <v-list-item-title>Preferencias</v-list-item-title>
            </v-list-item>
            <v-divider class="my-1" />
            <v-list-item prepend-icon="mdi-logout" @click="logout">
              <v-list-item-title>Cerrar sesión</v-list-item-title>
            </v-list-item>
          </v-list>
        </v-menu>
      </div>
    </div>
  </header>
</template>

<script setup>
import { useRouter } from "vue-router";
import API_BASE_URL from "../config.js";

defineProps({
  username:     { type: String, default: "" },
  avatar:       { type: String, default: "" },
  historyCount: { type: Number, default: 0 },
});

defineEmits(["show-history", "add-viewed"]);

const router = useRouter();

async function logout() {
  const token = localStorage.getItem("vs_token") || "";
  try {
    await fetch(`${API_BASE_URL}/auth/logout`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token }),
    });
  } catch { /* ignore */ }
  ["vs_token", "vs_user_id", "vs_username", "vs_avatar"].forEach(k => localStorage.removeItem(k));
  router.push("/login");
}
</script>

<style scoped>
.hero {
  flex-shrink: 0;
  padding: 14px 24px;
  background: var(--vs-panel);
  backdrop-filter: blur(var(--vs-glass-blur));
  -webkit-backdrop-filter: blur(var(--vs-glass-blur));
  border-bottom: 1px solid var(--vs-border);
}

.hero-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.hero-brand {
  display: flex;
  align-items: center;
  gap: 9px;
  cursor: pointer;
  transition: opacity 0.2s ease;
}

.hero-brand:hover { opacity: 0.8; }

.brand-title {
  font-family: "Fraunces", serif;
  font-size: 1.1rem;
  font-weight: 700;
  color: var(--vs-text);
  letter-spacing: -0.01em;
}

.hero-controls {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.user-chip {
  background: rgba(102,126,234,0.1) !important;
  border: 1px solid rgba(102,126,234,0.25) !important;
  color: #667eea !important;
  font-size: 0.72rem;
}

@media (max-width: 600px) {
  .hero { padding: 12px 16px; }
  .brand-title { font-size: 1rem; }
}
</style>
