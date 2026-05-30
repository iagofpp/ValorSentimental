```mermaid
classDiagram
    class EstrategiaRecomendacion {
        <<abstract>>
        +recomendar(peliculas_candidatas, perfil, media_global_ratings, limit, contexto, debug_context) list
    }

    class EstrategiaV1 {
        +recomendar(...) list
    }

    class EstrategiaV2 {
        +recomendar(...) list
    }

    class EstrategiaV3 {
        +recomendar(...) list
    }

    class EstrategiaFactory {
        -_registro dict
        +crear(nombre) EstrategiaRecomendacion
        +registrar(nombre, clase)
        +estrategias_disponibles() list
    }

    class AnalysisService {
        -_modelo
        -_movies_df list
        -_media_global_ratings float
        -_dao FachadaDAO
        +analizar(texto, user_id, estrategia) ResultadoAnalisis
    }

    EstrategiaRecomendacion <|-- EstrategiaV1 : hereda
    EstrategiaRecomendacion <|-- EstrategiaV2 : hereda
    EstrategiaRecomendacion <|-- EstrategiaV3 : hereda
    EstrategiaFactory --> EstrategiaRecomendacion : crea instancia
    AnalysisService --> EstrategiaFactory : solicita estrategia
```

## Estrategias

| Estrategia | Algoritmo |
|---|---|
| **V1** | Clasificador binario: emoción positiva → fuera de zona de confort, negativa → dentro |
| **V2** | Grado de confort continuo ponderado por calidad bayesiana |
| **V3** | Target de confort `Cd = 0.5 + A × (0.5 − V)`, donde A es el arousal percentilado e histórico |

## Registro dinámico

`EstrategiaFactory` mantiene un diccionario `_registro` que permite añadir nuevas estrategias sin modificar la clase:
```python
EstrategiaFactory.registrar("v4", MiNuevaEstrategia)
```
