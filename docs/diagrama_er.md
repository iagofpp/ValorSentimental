# Diagrama Entidad-Relación — ValorSentimental

Esquema normalizado en **BCNF (Boyce-Codd Normal Form)**.

```mermaid
erDiagram
    Usuarios {
        TEXT id PK
        TEXT username UK "NOT NULL"
        TEXT email
        TEXT password_hash "NOT NULL"
        TEXT session_token
        TEXT created_at "NOT NULL"
    }

    Peliculas {
        TEXT id PK "IMDb/OMDB id"
        TEXT titulo "NOT NULL"
        TEXT anio
        TEXT genero
        TEXT poster_url
    }

    Emociones {
        INTEGER id PK
        TEXT user_id FK
        TEXT texto_analizado
        TEXT emocion "NOT NULL"
        TEXT valencia "NOT NULL"
        TEXT analizado_en "NOT NULL"
    }

    Historial_Peliculas {
        INTEGER id PK
        TEXT user_id FK
        TEXT pelicula_id FK
        INTEGER emocion_id FK "nullable"
        REAL valoracion
        TEXT texto_sesion
        TEXT visto_en "NOT NULL"
    }

    Ciclo_Recomendacion {
        INTEGER id PK
        TEXT user_id FK
        INTEGER emocion_pre_id FK "NOT NULL"
        INTEGER estrategia "NOT NULL"
        TEXT creado_en "NOT NULL"
        TEXT pelicula_id FK "nullable"
        INTEGER emocion_post_id FK "nullable"
    }

    Usuarios ||--o{ Emociones            : "registra"
    Usuarios ||--o{ Historial_Peliculas  : "visualiza"
    Usuarios ||--o{ Ciclo_Recomendacion  : "inicia"
    Peliculas ||--o{ Historial_Peliculas : "aparece en"
    Peliculas ||--o{ Ciclo_Recomendacion : "recomendada en"
    Emociones ||--o{ Historial_Peliculas : "emocion_id (al ver)"
    Emociones ||--o{ Ciclo_Recomendacion : "emocion_pre_id"
    Emociones ||--o{ Ciclo_Recomendacion : "emocion_post_id"
```

## Justificación BCNF

| Tabla | Dependencias funcionales | Cumple BCNF |
|---|---|---|
| **Usuarios** | `id → username, email, password_hash, session_token, created_at` | ✅ Solo la PK determina atributos |
| **Peliculas** | `id → titulo, anio, genero, poster_url` | ✅ Separada de historial para evitar anomalías de actualización si cambia el título |
| **Emociones** | `id → user_id, texto_analizado, emocion, valencia, analizado_en` | ✅ Entidad propia; evita repetir `(emocion, valencia)` en otras tablas |
| **Historial_Peliculas** | `id → user_id, pelicula_id, emocion_id, valoracion, texto_sesion, visto_en` | ✅ Ningún atributo no-clave determina a otro |
| **Ciclo_Recomendacion** | `id → user_id, emocion_pre_id, estrategia, creado_en, pelicula_id, emocion_post_id` | ✅ FK a Emociones elimina dependencia transitiva de `(emocion, valencia)` |

## Reglas de integridad referencial

| FK | ON DELETE |
|---|---|
| `Emociones.user_id → Usuarios.id` | CASCADE |
| `Historial_Peliculas.user_id → Usuarios.id` | CASCADE |
| `Historial_Peliculas.pelicula_id → Peliculas.id` | RESTRICT |
| `Historial_Peliculas.emocion_id → Emociones.id` | SET NULL |
| `Ciclo_Recomendacion.user_id → Usuarios.id` | CASCADE |
| `Ciclo_Recomendacion.emocion_pre_id → Emociones.id` | RESTRICT |
| `Ciclo_Recomendacion.emocion_post_id → Emociones.id` | SET NULL |
| `Ciclo_Recomendacion.pelicula_id → Peliculas.id` | SET NULL |
