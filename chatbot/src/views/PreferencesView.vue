<template>
  <v-main class="pref-main">
    <v-container class="pref-container" style="max-width:680px">

      <!-- Topbar nav -->
      <div class="pref-topbar">
        <v-btn variant="text" size="small" prepend-icon="mdi-arrow-left" @click="router.back()">Volver</v-btn>
        <div class="pref-brand">
          <v-icon color="amber-darken-1" size="16" class="mr-1">mdi-cog-outline</v-icon>
          <span class="pref-brand-text">Preferencias</span>
        </div>
        <v-btn variant="text" size="small" append-icon="mdi-chat-outline" to="/chat">Chat</v-btn>
      </div>

      <!-- Foto de perfil -->
      <v-card class="pref-card mb-5" rounded="xl" elevation="0">
        <v-card-item>
          <template #prepend><v-icon color="primary" size="20">mdi-account-circle-outline</v-icon></template>
          <v-card-title class="pref-stitle">Foto de perfil</v-card-title>
        </v-card-item>
        <v-card-text>
          <div class="avatar-row">
            <v-avatar size="84" class="avatar-preview">
              <v-img v-if="avatar" :src="avatar" alt="Foto de perfil" cover />
              <v-icon v-else size="44" color="blue-grey">mdi-account</v-icon>
            </v-avatar>

            <div class="avatar-actions">
              <p class="avatar-hint">Sube una imagen cuadrada (JPG o PNG). Se ajustará automáticamente.</p>
              <div class="avatar-btns">
                <v-btn
                  color="primary"
                  variant="flat"
                  rounded="lg"
                  size="small"
                  prepend-icon="mdi-upload"
                  :loading="avatarLoading"
                  @click="fileInput?.click()"
                >
                  {{ avatar ? 'Cambiar' : 'Subir' }}
                </v-btn>
                <v-btn
                  v-if="avatar"
                  color="error"
                  variant="tonal"
                  rounded="lg"
                  size="small"
                  prepend-icon="mdi-delete-outline"
                  :loading="avatarLoading"
                  @click="removeAvatar"
                >
                  Eliminar
                </v-btn>
              </div>
            </div>
          </div>
          <input
            ref="fileInput"
            type="file"
            accept="image/png, image/jpeg, image/webp"
            class="d-none"
            @change="onAvatarSelected"
          />
          <v-alert v-if="avatarMsg.text" :type="avatarMsg.type" variant="tonal" density="compact" rounded="lg" class="mt-3">
            {{ avatarMsg.text }}
          </v-alert>
        </v-card-text>
      </v-card>

      <!-- Apariencia -->
      <v-card class="pref-card mb-5" rounded="xl" elevation="0">
        <v-card-item>
          <template #prepend><v-icon color="primary" size="20">mdi-palette-outline</v-icon></template>
          <v-card-title class="pref-stitle">Apariencia</v-card-title>
        </v-card-item>
        <v-card-text>
          <div class="theme-row">
            <div class="theme-info">
              <div class="theme-label">Tema {{ isDark ? 'oscuro' : 'claro' }}</div>
              <p class="theme-hint">Cambia entre el modo claro y oscuro de la aplicación.</p>
            </div>
            <v-btn
              color="primary"
              variant="tonal"
              rounded="lg"
              size="small"
              :prepend-icon="isDark ? 'mdi-weather-sunny' : 'mdi-weather-night'"
              @click="toggleTheme"
            >
              {{ isDark ? 'Modo claro' : 'Modo oscuro' }}
            </v-btn>
          </div>
        </v-card-text>
      </v-card>

      <!-- Contraseña -->
      <v-card class="pref-card mb-5" rounded="xl" elevation="0">
        <v-card-item>
          <template #prepend><v-icon color="primary" size="20">mdi-lock-outline</v-icon></template>
          <v-card-title class="pref-stitle">Contraseña</v-card-title>
        </v-card-item>
        <v-card-text>
          <div class="pwd-grid">
            <v-text-field
              v-model="oldPwd"
              label="Contraseña actual"
              :type="showOld ? 'text' : 'password'"
              variant="outlined"
              density="comfortable"
              :append-inner-icon="showOld ? 'mdi-eye-off-outline' : 'mdi-eye-outline'"
              hide-details
              @click:append-inner="showOld = !showOld"
            />
            <v-text-field
              v-model="newPwd"
              label="Nueva contraseña"
              :type="showNew ? 'text' : 'password'"
              variant="outlined"
              density="comfortable"
              :append-inner-icon="showNew ? 'mdi-eye-off-outline' : 'mdi-eye-outline'"
              hide-details
              @click:append-inner="showNew = !showNew"
            />
          </div>
          <v-alert v-if="pwdMsg.text" :type="pwdMsg.type" variant="tonal" density="compact" rounded="lg" class="mt-3">
            {{ pwdMsg.text }}
          </v-alert>
          <v-btn
            color="primary"
            variant="flat"
            rounded="lg"
            class="mt-3"
            :loading="pwdLoading"
            :disabled="!oldPwd || !newPwd"
            @click="changePassword"
          >
            Actualizar contraseña
          </v-btn>
        </v-card-text>
      </v-card>

      <!-- Eliminar cuenta -->
      <v-card class="pref-card pref-danger mt-5" rounded="xl" elevation="0">
        <v-card-item>
          <template #prepend><v-icon color="error" size="20">mdi-account-remove-outline</v-icon></template>
          <v-card-title class="pref-stitle">Eliminar cuenta</v-card-title>
        </v-card-item>
        <v-card-text>
          <p class="avatar-hint">
            Se eliminarán tu cuenta y todos tus datos permanentemente. Esta acción no se puede deshacer.
          </p>
          <v-btn
            color="error"
            variant="tonal"
            rounded="lg"
            class="mt-1"
            prepend-icon="mdi-account-remove-outline"
            @click="deleteDialog = true"
          >
            Eliminar cuenta
          </v-btn>
        </v-card-text>
      </v-card>

    </v-container>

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
  </v-main>
</template>

<script setup>
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import { useTheme } from "vuetify";
import API_BASE_URL from "../config.js";

const router = useRouter();

// ── Tema (claro/oscuro) ─────────────────────────────────────────────
const theme  = useTheme();
const isDark = computed(() => theme.global.current.value.dark);

function toggleTheme() {
  const next = isDark.value ? "vsLight" : "vsDark";
  theme.global.name.value = next;
  localStorage.setItem("vs_theme", next);
}

// ── Eliminar cuenta ─────────────────────────────────────────────────
const deleteDialog  = ref(false);
const deleteLoading = ref(false);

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
  ["vs_token", "vs_user_id", "vs_username", "vs_avatar"].forEach(k => localStorage.removeItem(k));
  deleteDialog.value  = false;
  deleteLoading.value = false;
  router.push("/login");
}

// ── Foto de perfil ──────────────────────────────────────────────────
const avatar       = ref(localStorage.getItem("vs_avatar") || "");
const fileInput    = ref(null);
const avatarLoading = ref(false);
const avatarMsg    = ref({ text: "", type: "success" });

// Redimensiona la imagen seleccionada a 256x256 (recorte centrado) y la
// devuelve como data URL JPEG para mantener el payload pequeño.
function resizeImage(file, size = 256) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => {
        const canvas = document.createElement("canvas");
        canvas.width = canvas.height = size;
        const ctx = canvas.getContext("2d");
        const min = Math.min(img.width, img.height);
        const sx = (img.width - min) / 2;
        const sy = (img.height - min) / 2;
        ctx.drawImage(img, sx, sy, min, min, 0, 0, size, size);
        resolve(canvas.toDataURL("image/jpeg", 0.85));
      };
      img.onerror = () => reject(new Error("No se pudo procesar la imagen"));
      img.src = reader.result;
    };
    reader.onerror = () => reject(new Error("No se pudo leer el archivo"));
    reader.readAsDataURL(file);
  });
}

async function onAvatarSelected(event) {
  const file = event.target.files?.[0];
  event.target.value = ""; // permite volver a seleccionar el mismo archivo
  if (!file) return;
  avatarMsg.value = { text: "", type: "success" };
  if (file.size > 8 * 1024 * 1024) {
    avatarMsg.value = { text: "La imagen no puede superar los 8 MB.", type: "error" };
    return;
  }
  try {
    const dataUrl = await resizeImage(file);
    await saveAvatar(dataUrl);
  } catch {
    avatarMsg.value = { text: "No se pudo procesar la imagen.", type: "error" };
  }
}

async function saveAvatar(dataUrl) {
  avatarLoading.value = true;
  try {
    const res = await fetch(`${API_BASE_URL}/auth/avatar`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: localStorage.getItem("vs_token") || "", avatar: dataUrl }),
    });
    const data = await res.json();
    if (!res.ok) { avatarMsg.value = { text: data.error || "Error al guardar la imagen.", type: "error" }; return; }
    avatar.value = data.avatar || "";
    if (data.avatar) localStorage.setItem("vs_avatar", data.avatar);
    else localStorage.removeItem("vs_avatar");
    avatarMsg.value = { text: data.avatar ? "Foto de perfil actualizada." : "Foto de perfil eliminada.", type: "success" };
  } catch {
    avatarMsg.value = { text: "Error de conexión.", type: "error" };
  } finally {
    avatarLoading.value = false;
  }
}

function removeAvatar() {
  saveAvatar(null);
}

const oldPwd     = ref("");
const newPwd     = ref("");
const showOld    = ref(false);
const showNew    = ref(false);
const pwdLoading = ref(false);
const pwdMsg     = ref({ text: "", type: "success" });

async function changePassword() {
  pwdMsg.value = { text: "", type: "success" };
  if (newPwd.value.length < 6) {
    pwdMsg.value = { text: "La nueva contraseña debe tener al menos 6 caracteres.", type: "error" };
    return;
  }
  pwdLoading.value = true;
  try {
    const res  = await fetch(`${API_BASE_URL}/auth/password`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        token:        localStorage.getItem("vs_token") || "",
        old_password: oldPwd.value,
        new_password: newPwd.value,
      }),
    });
    const data = await res.json();
    if (!res.ok) { pwdMsg.value = { text: data.error || "Error al actualizar.", type: "error" }; return; }
    pwdMsg.value = { text: "Contraseña actualizada correctamente.", type: "success" };
    oldPwd.value = newPwd.value = "";
  } catch {
    pwdMsg.value = { text: "Error de conexión.", type: "error" };
  } finally {
    pwdLoading.value = false;
  }
}
</script>

<style scoped>
.pref-main      { min-height: 100vh; }
.pref-container { padding: 24px 20px 48px; }

.pref-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 28px;
}

.pref-brand      { display: flex; align-items: center; }
.pref-brand-text { font-family: "Fraunces", serif; font-size: 1rem; font-weight: 700; color: var(--vs-text); }

.pref-card {
  border: 1.5px solid var(--vs-border) !important;
  background: var(--vs-panel) !important;
  backdrop-filter: blur(12px);
}

.pref-stitle { font-size: 0.9rem !important; font-weight: 700 !important; color: var(--vs-text) !important; }

.pwd-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }

/* Apariencia */
.theme-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.theme-info { min-width: 0; }

.theme-label {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--vs-text);
}

.theme-hint {
  margin: 4px 0 0;
  font-size: 0.82rem;
  color: var(--vs-muted);
  line-height: 1.45;
}

/* Zona de peligro */
.pref-danger { border-color: rgba(239, 83, 80, 0.45) !important; }

/* Foto de perfil */
.avatar-row { display: flex; align-items: center; gap: 18px; }

.avatar-preview {
  border: 2px solid var(--vs-border);
  background: var(--vs-movie-bg);
  flex-shrink: 0;
}

.avatar-actions { min-width: 0; }

.avatar-hint {
  margin: 0 0 10px;
  font-size: 0.82rem;
  color: var(--vs-muted);
  line-height: 1.45;
}

.avatar-btns { display: flex; gap: 8px; flex-wrap: wrap; }

@media (max-width: 540px) {
  .pwd-grid { grid-template-columns: 1fr; }
  .avatar-row { flex-direction: column; align-items: flex-start; }
  .theme-row { flex-direction: column; align-items: flex-start; }
}
</style>
