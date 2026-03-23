export const EMOTIONS = {
  joy: { label: "Alegria", emoji: "😄", color: "#F59E0B" },
  sadness: { label: "Tristeza", emoji: "😢", color: "#60A5FA" },
  anger: { label: "Enojo", emoji: "😠", color: "#F87171" },
  fear: { label: "Miedo", emoji: "😨", color: "#A78BFA" },
  surprise: { label: "Sorpresa", emoji: "😮", color: "#FB923C" },
  disgust: { label: "Asco", emoji: "🤢", color: "#34D399" },
  others: { label: "Neutro", emoji: "😐", color: "#94A3B8" },
};

export function emotionInfo(label) {
  return EMOTIONS[label] || EMOTIONS.others;
}

export function dominantEmotionInfo(emotions = []) {
  const top = emotions[0] || { label: "others", score: 0 };
  const info = emotionInfo(top.label);
  return { ...info, score: top.score || 0 };
}
