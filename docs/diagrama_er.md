```mermaid
erDiagram
    Usuarios {
        TEXT id PK
        TEXT username UK "NOT NULL"
        TEXT password_hash "NOT NULL"
        TEXT session_token
        TEXT created_at "NOT NULL"
    }

    Peliculas {
        TEXT id PK "IMDb/OMDB id"
        TEXT titulo "NOT NULL"
        TEXT genero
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

    Usuarios ||--o{ Emociones : "registra"
    Usuarios ||--o{ Historial_Peliculas : "visualiza"
    
    Peliculas ||--o{ Historial_Peliculas : "aparece en"
    
    Emociones ||--o{ Historial_Peliculas : "asociada a visionado"
```

## Justificación BCNF

| Tabla | Dependencias funcionales | Cumple BCNF |
|---|---|---|
| **Usuarios** | `id → username, email, password_hash, session_token, created_at` | ✅ Solo la PK determina atributos |
| **Peliculas** | `id → titulo, anio, genero, poster_url` | ✅ Separada de historial para evitar anomalías de actualización si cambia el título |
| **Emociones** | `id → user_id, texto_analizado, emocion, valencia, analizado_en` | ✅ Entidad propia; evita repetir `(emocion, valencia)` en otras tablas |
| **Historial_Peliculas** | `id → user_id, pelicula_id, emocion_id, valoracion, texto_sesion, visto_en` | ✅ Ningún atributo no-clave determina a otro |

## Reglas de integridad referencial

| FK | ON DELETE |
|---|---|
| `Emociones.user_id → Usuarios.id` | CASCADE |
| `Historial_Peliculas.user_id → Usuarios.id` | CASCADE |
| `Historial_Peliculas.pelicula_id → Peliculas.id` | RESTRICT |
| `Historial_Peliculas.emocion_id → Emociones.id` | SET NULL |
