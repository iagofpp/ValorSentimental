```mermaid
sequenceDiagram
    participant Cliente as Vue (ChatView)
    participant Flask as Flask /recomendacion/seguimiento
    participant NLP as analisis_sentimientos
    participant DAO as FachadaDAO
    participant BD as SQLite

    Cliente->>Flask: POST /recomendacion/seguimiento<br/>{user_id, ciclo_recomendacion_id, texto_post, id_pelicula, title}

    Flask->>DAO: ciclo.obtener_por_id(cycle_id, user_id)
    DAO->>BD: SELECT Ciclo_Recomendacion WHERE id AND user_id
    BD-->>DAO: Row | None
    alt Ciclo no encontrado
        DAO-->>Flask: None
        Flask-->>Cliente: 404 {error: "ciclo no encontrado"}
    end
    DAO-->>Flask: ciclo

    Flask->>DAO: emocion.obtener_por_id(ciclo.emocion_pre_id)
    DAO->>BD: SELECT Emociones WHERE id
    BD-->>DAO: Row
    DAO-->>Flask: emocion_pre

    Flask->>NLP: analizar_texto(modelo, texto_post)
    NLP->>NLP: transformers pipeline (HF local)
    NLP-->>Flask: resultado_post[], emocion_posterior, valencia_posterior

    Flask->>DAO: emocion.añadir(user_id, texto_post, emocion_posterior, valencia_posterior, tiempo)
    DAO->>BD: INSERT INTO Emociones
    BD-->>DAO: id
    DAO-->>Flask: emocion_post_obj

    opt id_pelicula informado
        Flask->>DAO: pelicula.guardar_si_no_existe(id_pelicula, titulo, genero)
        DAO->>BD: INSERT OR IGNORE INTO Peliculas
        BD-->>DAO: OK
    end

    Flask->>DAO: ciclo.cerrar_ciclo(ciclo_id, user_id, pelicula_id, emocion_post_id)
    DAO->>BD: UPDATE Ciclo_Recomendacion SET pelicula_id, emocion_post_id
    BD-->>DAO: OK

    Flask-->>Cliente: 200 JSON<br/>{pre_emotion, pre_valence, post_emotion, post_valence,<br/>cambio_emocional, cambio_valencia, emociones_post[]}
```

## Puntos clave

- El ciclo queda cerrado al enlazar `emocion_post_id` y `pelicula_id` en `Ciclo_Recomendacion`.
- `cambio_emocional` y `cambio_valencia` permiten al sistema medir el impacto real de la película recomendada sobre el estado afectivo del usuario.
- La película se persiste con `guardar_si_no_existe` para no duplicar registros si ya estaba en el catálogo.
- El análisis post-visionado reutiliza el mismo `analizar_texto` del CU principal, garantizando coherencia de escala entre emociones pre y post.
