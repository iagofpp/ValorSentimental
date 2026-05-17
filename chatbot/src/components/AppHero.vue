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
              <v-icon start size="13">mdi-account-circle-outline</v-icon>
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
            <v-divider class="my-1" />
            <v-list-item prepend-icon="mdi-account-remove-outline" @click="deleteDialog = true">
              <v-list-item-title class="text-error">Eliminar cuenta</v-list-item-title>
            </v-list-item>
          </v-list>
        </v-menu>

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

    <!-- Delete account confirmation dialog -->
    <v-dialog v-model="deleteDialog" max-width="380">
      <v-card rounded="xl" elevation="24" style="background: var(--vs-panel); border: 1.5px solid var(--vs-border);">
        <v-card-title class="pa-5 pb-3" style="font-family:'Fraunces',serif; font-size:1.1rem;">
          <v-icon color="error" size="20" class="mr-2">mdi-account-remove-outline</v-icon>
          Eliminar cuenta
        </v-card-title>
        <v-card-text class="px-5" style="color: var(--vs-muted); font-size:0.9rem; line-height:1.6;">
          Se eliminarán tu cuenta y todos tus datos permanentemente. Esta acción no se puede deshacer.
        </v-card-text>
        <v-card-actions class="px-5 pb-4 pt-2">
          <v-spacer />
          <v-btn variant="text" color="blue-grey" @click="deleteDialog = false">Cancelar</v-btn>
          <v-btn color="error" variant="flat" rounded="lg" :loading="deleteLoading" @click="confirmDelete">
            Eliminar todo
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <p class="hero-subtitle">
      Cuéntame cómo te sientes y te recomendaré la película perfecta para tu estado de ánimo.
    </p>
  </v-sheet>
</template>

<script setup>
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import { useTheme } from "vuetify";
import API_BASE_URL from "../config.js";

defineProps({
  username:     { type: String, default: "" },
  historyCount: { type: Number, default: 0 },
});

defineEmits(["show-history"]);

const router      = useRouter();
const theme       = useTheme();
const isDark      = computed(() => theme.global.current.value.dark);
const deleteDialog  = ref(false);
const deleteLoading = ref(false);

function toggleTheme() {
  theme.global.name.value = isDark.value ? "vsLight" : "vsDark";
}

async function logout() {
  const token = localStorage.getItem("vs_token") || "";
  try {
    await fetch(`${API_BASE_URL}/auth/logout`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token }),
    });
  } catch { /* ignore */ }
  ["vs_token", "vs_user_id", "vs_username"].forEach(k => localStorage.removeItem(k));
  router.push("/login");
}

async function confirmDelete() {
  deleteLoading.value = true;
  const token = localStorage.getItem("vs_token") || "";
  try {
    await fetch(`${API_BASE_URL}/auth/account`, {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token }),
    });
  } catch { /* ignore */ }
  ["vs_token", "vs_user_id", "vs_username"].forEach(k => localStorage.removeItem(k));
  deleteDialog.value  = false;
  deleteLoading.value = false;
  router.push("/login");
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
