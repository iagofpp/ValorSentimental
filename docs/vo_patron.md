```mermaid
classDiagram
    class Emocion {
        +id int
        +user_id str
        +texto_analizado str
        +emocion str
        +valencia str
        +analizado_en str
    }

    class EmocionVO {
        <<frozen dataclass>>
        +id int
        +emocion str
        +valencia str
        +analizado_en str
        +texto_analizado str
        +desde(e Emocion) EmocionVO
    }

    class HistorialPelicula {
        +id int
        +user_id str
        +pelicula_id str
        +emocion_id int
        +valoracion float
        +texto_sesion str
        +visto_en str
    }

    class Pelicula {
        +id str
        +titulo str
        +genero str
    }

    class PeliculaVistaVO {
        <<frozen dataclass>>
        +id int
        +user_id str
        +movie_id str
        +titulo str
        +emocion str
        +valoracion float
        +texto_sesion str
        +visto_en str
    }

    Emocion --> EmocionVO : convierte via desde()
    HistorialPelicula --> PeliculaVistaVO : datos base
    Pelicula --> PeliculaVistaVO : titulo y movie_id
```

## Propósito

Los **Value Objects** son representaciones inmutables (`frozen=True`) de entidades del dominio. Se usan para:

| Uso | DO (mutable) | VO (inmutable) |
|---|---|---|
| Persistencia en BD | `Emocion`, `HistorialPelicula` | — |
| Paso entre capas de servicio | — | `EmocionVO` |
| Respuesta JSON a cliente | — | `PeliculaVistaVO` |

`EmocionVO` se crea en `pipeline.py` para leer la emoción previa del usuario sin riesgo de modificarla accidentalmente. `PeliculaVistaVO` se serializa directamente con `dataclasses.asdict()` para la respuesta HTTP.
