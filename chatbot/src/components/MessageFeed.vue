<template>
  <v-col cols="12" md="8">
    <v-card class="chat-card" rounded="xl" elevation="0">
      <v-card-text class="feed-scroll">
        <div v-if="messages.length === 0" class="empty-state">
          <v-icon size="44" color="amber-darken-1">mdi-message-text-outline</v-icon>
          <p>Escribe un texto para iniciar el analisis emocional.</p>
        </div>

        <template v-for="(msg, i) in messages" :key="i">
          <div v-if="msg.type === 'user'" class="user-row">
            <v-sheet class="user-bubble" rounded="lg">{{ msg.text }}</v-sheet>
          </div>

          <v-card
            v-else-if="msg.type === 'result'"
            class="result-card mb-4"
            rounded="lg"
            elevation="0"
            :style="{ borderColor: dominantEmotionInfo(msg.emotions).color }"
          >
            <v-card-text>
              <p class="quoted-text">"{{ msg.text }}"</p>

              <v-alert
                v-if="msg.chatbotText"
                class="mb-3"
                variant="tonal"
                color="blue-darken-1"
                density="comfortable"
                icon="mdi-robot-outline"
              >
                {{ msg.chatbotText }}
              </v-alert>

              <v-chip class="mb-3" size="small" :color="dominantEmotionInfo(msg.emotions).color" variant="flat">
                {{ dominantEmotionInfo(msg.emotions).emoji }} {{ dominantEmotionInfo(msg.emotions).label }}
                · {{ (dominantEmotionInfo(msg.emotions).score * 100).toFixed(1) }}%
                · valencia {{ msg.dominantValence }}
              </v-chip>

              <div class="meta-row mb-3">
                <v-chip size="small" color="indigo-darken-2" variant="tonal">Estrategia {{ msg.estrategia || estrategia }}</v-chip>
                <v-chip v-if="msg.valenciaContinuous !== null && msg.valenciaContinuous !== undefined" size="small" color="deep-purple-darken-2" variant="tonal">
                  V continua {{ Number(msg.valenciaContinuous).toFixed(3) }}
                </v-chip>
                <v-chip v-if="msg.arousalActual !== null && msg.arousalActual !== undefined" size="small" color="teal-darken-2" variant="tonal">
                  Arousal {{ Number(msg.arousalActual).toFixed(3) }}
                </v-chip>
                <v-chip v-if="msg.debugRecommendation?.target_confort !== undefined" size="small" color="amber-darken-2" variant="tonal">
                  Cd {{ Number(msg.debugRecommendation.target_confort).toFixed(3) }}
                </v-chip>
              </div>

              <v-alert
                v-if="msg.previousEmotion"
                class="mb-3"
                color="cyan-darken-2"
                variant="tonal"
                density="comfortable"
                icon="mdi-transit-connection-horizontal"
              >
                Transicion detectada: <strong>{{ msg.previousEmotion }}</strong> ->
                <strong>{{ msg.dominantEmotion }}</strong>
                {{ msg.transitionMovie?.title ? ` (pelicula asociada: ${msg.transitionMovie.title})` : "" }}
              </v-alert>

              <div class="bars">
                <div v-for="e in msg.emotions" :key="e.label" class="bar-row">
                  <span class="bar-label">{{ emotionInfo(e.label).emoji }} {{ emotionInfo(e.label).label }}</span>
                  <v-progress-linear
                    :model-value="e.score * 100"
                    :color="emotionInfo(e.label).color"
                    bg-color="blue-grey-darken-4"
                    rounded
                    height="8"
                    class="bar-progress"
                  />
                  <span class="bar-pct">{{ (e.score * 100).toFixed(0) }}%</span>
                </div>
              </div>

              <div class="reco-section">
                <p class="reco-title">
                  Recomendaciones para <strong>{{ msg.dominantEmotion }}</strong>
                  ({{ msg.recommendationMode }})
                </p>

                <v-alert
                  v-if="msg.recommendations.length === 0"
                  type="warning"
                  variant="tonal"
                  density="comfortable"
                >
                  No hay recomendaciones disponibles.
                </v-alert>

                <v-list v-else density="compact" bg-color="transparent" class="reco-list">
                  <v-list-item v-for="movie in msg.recommendations.slice(0, 8)" :key="movie.movieId" class="reco-item">
                    <template #title>
                      <span class="reco-movie">{{ movie.title }}</span>
                    </template>
                    <template #subtitle>
                      <span class="reco-genres">{{ movie.genres }}</span>
                    </template>
                    <template #append>
                      <v-btn
                        size="small"
                        variant="tonal"
                        color="teal-darken-1"
                        :disabled="viewedMovieIds.has(String(movie.movieId))"
                        @click="$emit('mark-viewed', movie, msg.dominantEmotion, msg.text, msg.recommendationCycleId)"
                      >
                        {{ viewedMovieIds.has(String(movie.movieId)) ? "Vista" : "Marcar vista" }}
                      </v-btn>
                    </template>
                  </v-list-item>
                </v-list>
              </div>

              <v-alert
                v-if="msg.recommendationCycleId && followupByCycle[String(msg.recommendationCycleId)]"
                class="mt-3"
                type="success"
                variant="tonal"
                density="comfortable"
              >
                Seguimiento circunflejo:
                <strong>{{ followupByCycle[String(msg.recommendationCycleId)].pre_emotion }}</strong>
                ({{ followupByCycle[String(msg.recommendationCycleId)].pre_valence }}) ->
                <strong>{{ followupByCycle[String(msg.recommendationCycleId)].post_emotion }}</strong>
                ({{ followupByCycle[String(msg.recommendationCycleId)].post_valence }})
                <br />
                Cambio emocional:
                {{ followupByCycle[String(msg.recommendationCycleId)].cambio_emocional ? "si" : "no" }}
                · Cambio valencia:
                {{ followupByCycle[String(msg.recommendationCycleId)].cambio_valencia ? "si" : "no" }}
              </v-alert>
            </v-card-text>
          </v-card>

          <v-alert v-else-if="msg.type === 'error'" type="error" variant="tonal" class="mb-3">
            {{ msg.text }}
          </v-alert>
        </template>

        <div v-if="loading" class="loading-row">
          <v-progress-circular indeterminate size="18" width="2" color="amber-darken-1" />
          <span>Analizando emociones...</span>
        </div>
      </v-card-text>
    </v-card>

    <MessageComposer
      :input="input"
      :loading="loading"
      :estrategia="estrategia"
      @update:input="$emit('update:input', $event)"
      @update:estrategia="$emit('update:estrategia', $event)"
      @analyze="$emit('analyze')"
    />
  </v-col>
</template>

<script setup>
import { dominantEmotionInfo, emotionInfo } from "../constants/emotions";
import MessageComposer from "./MessageComposer.vue";

defineProps({
  messages: {
    type: Array,
    default: () => [],
  },
  loading: {
    type: Boolean,
    default: false,
  },
  input: {
    type: String,
    default: "",
  },
  estrategia: {
    type: String,
    default: "v1",
  },
  viewedMovieIds: {
    type: Object,
    required: true,
  },
  followupByCycle: {
    type: Object,
    required: true,
  },
});

defineEmits(["mark-viewed", "update:input", "update:estrategia", "analyze"]);
</script>

<style scoped>
.chat-card {
  border: 1.5px solid var(--vs-border);
  background: var(--vs-panel);
  backdrop-filter: blur(20px) saturate(120%);
  -webkit-backdrop-filter: blur(20px) saturate(120%);
  box-shadow: 0 8px 32px rgba(212, 175, 55, 0.1), inset 0 0 30px rgba(212, 175, 55, 0.03);
}

.feed-scroll {
  max-height: 63vh;
  overflow-y: auto;
  padding-right: 6px;
}

.feed-scroll::-webkit-scrollbar {
  width: 8px;
}

.feed-scroll::-webkit-scrollbar-thumb {
  background: #5f7da0;
  border-radius: 999px;
}

.empty-state {
  min-height: 220px;
  display: grid;
  place-items: center;
  gap: 10px;
  text-align: center;
  color: var(--vs-muted);
}

.user-row {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 10px;
}

.user-bubble {
  max-width: 78%;
  padding: 12px 16px;
  background: linear-gradient(135deg, #f59e0b, #f97316);
  color: #1f1100;
  font-weight: 600;
  box-shadow: 0 8px 20px rgba(245, 158, 11, 0.4);
  border-radius: 18px;
}

.result-card {
  border: 1.5px solid;
  border-left: 4px solid;
  background: rgba(15, 33, 53, 0.5);
  backdrop-filter: blur(15px) saturate(120%);
  -webkit-backdrop-filter: blur(15px) saturate(120%);
  box-shadow: 0 8px 32px rgba(212, 175, 55, 0.08), inset 0 0 25px rgba(212, 175, 55, 0.02);
}

.quoted-text {
  margin: 0 0 12px;
  font-style: italic;
  color: #d8e8fb;
}

.bars {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.meta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.bar-row {
  display: grid;
  grid-template-columns: 120px 1fr 44px;
  align-items: center;
  gap: 10px;
}

.bar-label {
  color: var(--vs-muted);
  font-size: 0.8rem;
}

.bar-pct {
  text-align: right;
  color: #bfd1e6;
  font-size: 0.78rem;
}

.reco-section {
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid #ffffff1a;
}

.reco-title {
  margin: 0 0 8px;
  color: #ebf4ff;
}

.reco-list {
  border-radius: 12px;
  padding: 8px;
  background: rgba(255, 255, 255, 0.05);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border: 1px solid rgba(212, 175, 55, 0.1);
}

.reco-item {
  border-radius: 10px;
  margin-bottom: 3px;
  background: #ffffff05;
}

.reco-movie {
  color: #f0f6ff;
  font-weight: 600;
}

.reco-genres {
  color: var(--vs-muted);
}

.loading-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 8px;
  color: #d9e7f5;
}

@media (max-width: 960px) {
  .feed-scroll {
    max-height: none;
  }

  .bar-row {
    grid-template-columns: 1fr;
    gap: 6px;
  }

  .bar-pct {
    text-align: left;
  }
}
</style>
