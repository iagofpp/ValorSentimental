```mermaid
sequenceDiagram
    participant Cliente as Vue (ChatView)
    participant Flask as Flask /analizar
    participant Pipeline as AnalysisService
    participant NLP as analisis_sentimientos
    participant Factory as EstrategiaFactory
    participant Reco as recomendar_peliculas
    participant Chatbot as chatbot.py
    participant Groq as Groq API
    participant DAO as FachadaDAO
    participant BD as SQLite

    Cliente->>Flask: POST /analizar {texto, user_id, estrategia}
    Flask->>Pipeline: analizar(texto, user_id, estrategia)

    Pipeline->>DAO: emocion.obtener_ultima(user_id)
    DAO->>BD: SELECT ultima emocion
    BD-->>DAO: Row | None
    DAO-->>Pipeline: emocion_previa_obj

    Pipeline->>NLP: analizar_texto(modelo, texto)
    NLP->>NLP: transformers pipeline (HF local)
    NLP-->>Pipeline: resultado[], emocion_dominante, valencia

    Pipeline->>NLP: calculo_arousal(resultado)
    NLP-->>Pipeline: arousal_actual

    Pipeline->>NLP: calcular_valencia_continua(resultado)
    NLP-->>Pipeline: valencia_continua

    Pipeline->>DAO: emocion.obtener_por_usuario(user_id, limit=200)
    DAO->>BD: SELECT historial emociones
    BD-->>DAO: rows[]
    DAO-->>Pipeline: historico_arousal[]

    Pipeline->>Pipeline: construir ContextoEmocional

    Pipeline->>Reco: recomendar_peliculas(contexto, user_id, ...)
    Reco->>DAO: historial.obtener_por_usuario(user_id)
    DAO->>BD: SELECT historial peliculas
    BD-->>DAO: rows[]
    DAO-->>Reco: entradas[]
    Reco->>Reco: construir_perfil_usuario(movies_df, entradas)
    Reco->>Factory: crear(estrategia)
    Factory-->>Reco: EstrategiaVx
    Reco->>Reco: estrategia.recomendar(candidatas, perfil, contexto)
    Reco-->>Pipeline: recomendaciones[]

    Pipeline->>DAO: emocion.añadir(user_id, texto, emocion, valencia, tiempo)
    DAO->>BD: INSERT INTO Emociones
    BD-->>DAO: id
    DAO-->>Pipeline: emocion_actual

    Pipeline->>DAO: ciclo.crear(user_id, emocion_pre_id, estrategia, tiempo)
    DAO->>BD: INSERT INTO Ciclo_Recomendacion
    BD-->>DAO: ciclo_id
    DAO-->>Pipeline: ciclo

    Pipeline->>Chatbot: generar_texto_chatbot(emocion, modo, recomendaciones, ...)
    Chatbot->>Groq: POST chat/completions (prompt)
    alt Groq responde OK
        Groq-->>Chatbot: texto generado
        Chatbot-->>Pipeline: texto, fuente="groq"
    else Groq falla / timeout
        Chatbot->>Chatbot: construir_respuesta_manual()
        Chatbot-->>Pipeline: texto, fuente="template-fallback"
    end

    Pipeline-->>Flask: ResultadoAnalisis
    Flask-->>Cliente: 200 JSON {emocion_dominante, recomendaciones, chatbot_texto, ciclo_id, ...}
```

## Puntos clave

- La emoción previa se lee **antes** de persistir la actual, para detectar transiciones emocionales.
- El ciclo de recomendación queda abierto (`emocion_post_id = NULL`) hasta que el usuario ejecute el seguimiento.
- El chatbot siempre tiene respuesta: intenta Groq primero y cae en plantilla determinista si falla.
- `EstrategiaFactory.crear(estrategia)` lanza `ValueError` si el nombre es desconocido; en ese caso `recomendar_peliculas` aplica selección aleatoria por calidad bayesiana.
