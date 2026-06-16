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

  </header>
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

defineEmits(["show-history", "add-viewed"]);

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
