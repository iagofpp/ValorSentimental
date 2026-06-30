// URL del backend: variable de entorno en prod, localhost en desarrollo.
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? (import.meta.env.PROD ? "" : "http://localhost:5000");

export default API_BASE_URL;
