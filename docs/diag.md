```mermaid
graph TD

  subgraph FE["Frontend · Vue / Vuetify"]
    V1["Vista gráficas"]
    V2["Vista tabla de relojes"]
    V3["Vista áreas seguridad"]
    V4["Vista alta"]
    V5["Vista configuración"]
  end

  subgraph SVC["Capa de servicios"]
    CS["ClockService"]
    DTO["clocks.ts (interfaces)"]
  end

  subgraph BE["Backend · Spring Boot"]
    API["REST API endpoints"]
    PROC["Procesado de datos"]
    MODEL["Modelo de datos"]
  end

  subgraph EXT["API externa del Smartwatch"]
    BIO["Métricas biométricas"]
    GPS["Localización GPS"]
    CNT["Contactos"]
  end

  GMAPS["Google Maps API"]

  V1 --> GMAPS
  V3 --> GMAPS
  FE --> SVC
  SVC --> BE
  EXT --> BE
  EXT ~~~ GMAPS
```