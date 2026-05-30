```mermaid
graph TB
    subgraph Cliente["Cliente (Navegador)"]
        VUE["Vue.js SPA<br/>chatbot/src/"]
        subgraph Views["Vistas"]
            V1[LandingPage]
            V2[AuthView]
            V3[ChatView]
            V4[PreferencesView]
        end
        subgraph Comps["Componentes"]
            C1[AppHero]
            C2[MessageFeed]
            C3[MessageComposer]
            C4[SidePanel]
        end
    end

    subgraph Backend["Backend (Flask · Python)"]
        subgraph Rutas["Capa de Rutas (aplicacion.py)"]
            R1["/auth/*"]
            R2["/analizar"]
            R3["/recomendacion/seguimiento"]
            R4["/historial/*"]
            R5["/peliculas/*"]
        end
        subgraph Servicios["Capa de Servicios"]
            SVC1["AnalysisService<br/>(pipeline.py)"]
            SVC2["analisis_sentimientos.py"]
            SVC3["recomendacion.py"]
            SVC4["chatbot.py"]
            SVC5["movielens_service.py"]
        end
        subgraph Estrategias["Estrategias (Strategy)"]
            EST["EstrategiaFactory"]
            EV1["EstrategiaV1"]
            EV2["EstrategiaV2"]
            EV3["EstrategiaV3"]
        end
        subgraph DAOLayer["Capa DAO (Facade + Singleton)"]
            FDAO["FachadaDAO"]
            D1["UsuarioDao"]
            D2["PeliculaDAO"]
            D3["EmocionDAO"]
            D4["CicloDAO"]
            D5["HistorialDAO"]
        end
        CBD["ConexionBD<br/>(Singleton)"]
    end

    subgraph Datos["Almacenamiento"]
        DB[("SQLite<br/>history.db")]
        CSV[("MovieLens CSV<br/>movies + ratings")]
    end

    subgraph Externos["Servicios Externos"]
        GROQ["Groq API<br/>(LLM texto chatbot)"]
        HF["HuggingFace<br/>transformers<br/>(modelo emociones local)"]
        OMDB["OMDB API<br/>(pósters)"]
    end

    VUE -->|"HTTP REST"| Rutas
    Views --> VUE
    Comps --> VUE

    Rutas --> SVC1
    Rutas --> FDAO
    SVC1 --> SVC2
    SVC1 --> SVC3
    SVC1 --> SVC4
    SVC3 --> EST
    EST --> EV1
    EST --> EV2
    EST --> EV3

    Rutas --> FDAO
    SVC1 --> FDAO
    SVC3 --> FDAO
    FDAO --> D1
    FDAO --> D2
    FDAO --> D3
    FDAO --> D4
    FDAO --> D5
    D1 --> CBD
    D2 --> CBD
    D3 --> CBD
    D4 --> CBD
    D5 --> CBD
    CBD --> DB

    SVC5 --> CSV
    SVC2 --> HF
    SVC4 -->|"con fallback a template"| GROQ
    Rutas -->|"/poster/:id"| OMDB
```

## Descripción de capas

| Capa | Responsabilidad |
|---|---|
| **Vue SPA** | Interfaz de usuario; vistas de auth, chat y preferencias |
| **Rutas Flask** | Punto de entrada HTTP; validación básica de parámetros |
| **Servicios** | Lógica de negocio: análisis emocional, recomendación, chatbot |
| **Estrategias** | Algoritmos intercambiables de recomendación (V1/V2/V3) |
| **FachadaDAO** | Acceso centralizado a todos los DAOs (Facade + Singleton) |
| **DAOs** | Queries SQL sobre SQLite mediante ConexionBD |
| **Externos** | Groq LLM (con fallback a plantilla), HF transformers (local), OMDB |
