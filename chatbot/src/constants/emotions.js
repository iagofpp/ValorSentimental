export const EMOTIONS = {
  joy:      { label: "Alegría",  emoji: "😄", color: "#F59E0B" },
  sadness:  { label: "Tristeza", emoji: "😢", color: "#60A5FA" },
  anger:    { label: "Enojo",    emoji: "😠", color: "#F87171" },
  fear:     { label: "Miedo",    emoji: "😨", color: "#A78BFA" },
  surprise: { label: "Sorpresa", emoji: "😮", color: "#FB923C" },
  disgust:  { label: "Asco",     emoji: "🤢", color: "#34D399" },
  others:   { label: "Neutro",   emoji: "😐", color: "#94A3B8" },
};

const SPANISH_TO_KEY = {
  alegria:  "joy",
  alegría:  "joy",
  tristeza: "sadness",
  ira:      "anger",
  enojo:    "anger",
  miedo:    "fear",
  sorpresa: "surprise",
  asco:     "disgust",
  neutral:  "others",
  neutro:   "others",
};

export function emotionInfo(label) {
  return EMOTIONS[label] || EMOTIONS.others;
}

export function emotionInfoBySpanish(spanishLabel) {
  const key = SPANISH_TO_KEY[spanishLabel?.toLowerCase()] || "others";
  return EMOTIONS[key];
}

export function dominantEmotionInfo(emotions = []) {
  const top = emotions[0] || { label: "others", score: 0 };
  const info = emotionInfo(top.label);
  return { ...info, score: top.score || 0 };
}
