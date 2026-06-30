---
title: Valor Sentimental
emoji: 🎬
colorFrom: indigo
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
---

# Valor Sentimental

Aplicacion web que recomienda peliculas segun el estado emocional del usuario: analiza un texto, detecta su emocion dominante y sugiere peliculas considerando su historial, valoraciones y distintas estrategias de exploracion o zona de confort.

Stack: **Flask** (backend), **Vue 3 + Vuetify** (frontend), **SQLite** (datos) y **MovieLens** (catalogo).

## Caracteristicas

- Analisis emocional de texto en espanol con `pysentimiento/robertuito-emotion-analysis` (modelo local).
- Recomendacion segun emocion, historial y calidad global, con 3 estrategias (`v1`, `v2`, `v3`) via patron Strategy.
- Cuentas de usuario: registro, login, logout, cambio de contrasena y eliminacion.
- Historial de peliculas vistas con valoracion de 1 a 5 y onboarding inicial.
- Busqueda y populares desde MovieLens; posters opcionales via OMDb.
- Mensajes del chatbot generados con Groq, con plantilla local de respaldo.