```mermaid
classDiagram
    %% ── Dominio (DO) ──────────────────────────────────────────────
    class Usuario {
        +id str
        +username str
        +token str
    }
    class Pelicula {
        +id str
        +titulo str
        +genero str
    }
    class Emocion {
        +id int
        +user_id str
        +texto_analizado str
        +emocion str
        +valencia str
        +analizado_en str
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
    class CicloRecomendacion {
        +id int
        +user_id str
        +emocion_pre_id int
        +estrategia int
        +creado_en str
        +pelicula_id str
        +emocion_post_id int
    }

    %% ── Value Objects ─────────────────────────────────────────────
    class EmocionVO {
        <<frozen>>
        +id int
        +emocion str
        +valencia str
        +analizado_en str
        +desde(e) EmocionVO
    }
    class PeliculaVistaVO {
        <<frozen>>
        +id int
        +user_id str
        +movie_id str
        +titulo str
        +emocion str
        +valoracion float
        +visto_en str
    }

    %% ── Modelos de servicio ────────────────────────────────────────
    class ContextoEmocional {
        +emocion_es str
        +arousal_actual float
        +valencia_actual float
        +historico_arousal list
    }
    class PerfilUsuario {
        +peliculas_vistas set
        +probabilidades_generos dict
        +zona_confort set
        +tiene_historial bool
    }
    class ResultadoAnalisis {
        +emocion_dominante str
        +valencia_dominante str
        +recomendaciones list
        +chatbot_texto str
        +ciclo_recomendacion_id int
    }

    %% ── Infraestructura BD ────────────────────────────────────────
    class ConexionBD {
        <<Singleton>>
        -_instancia ConexionBD
        -_db_path str
        +instancia() ConexionBD
        +obtener_conexion() Connection
    }

    %% ── DAOs ──────────────────────────────────────────────────────
    class FachadaDAO {
        <<Singleton·Facade>>
        -_instance FachadaDAO
        +usuario UsuarioDao
        +pelicula PeliculaDAO
        +emocion EmocionDAO
        +ciclo CicloDAO
        +historial HistorialDAO
        +obtener_instancia() FachadaDAO
    }
    class UsuarioDao {
        +registrar(nombre, pw) Usuario
        +login(nombre, pw) Usuario
        +obtener_por_token(token) Usuario
        +cerrar_sesion(token) bool
        +eliminar(user_id) bool
    }
    class PeliculaDAO {
        +guardar_si_no_existe(id, titulo, genero)
        +obtener_por_id(id) Pelicula
    }
    class EmocionDAO {
        +añadir(...) Emocion
        +obtener_ultima(user_id) Emocion
        +obtener_por_usuario(user_id, limit) list
    }
    class CicloDAO {
        +crear(...) CicloRecomendacion
        +obtener_por_id(id, user_id) CicloRecomendacion
        +cerrar_ciclo(...) void
    }
    class HistorialDAO {
        +añadir_pelicula(...) HistorialPelicula
        +obtener_vistas_por_usuario(user_id, limit) list
        +obtener_entre_fechas(user_id, inicio, fin) list
    }

    %% ── Estrategias ───────────────────────────────────────────────
    class EstrategiaRecomendacion {
        <<abstract>>
        +recomendar(...) list
    }
    class EstrategiaV1 { +recomendar(...) list }
    class EstrategiaV2 { +recomendar(...) list }
    class EstrategiaV3 { +recomendar(...) list }
    class EstrategiaFactory {
        -_registro dict
        +crear(nombre) EstrategiaRecomendacion
        +registrar(nombre, clase) void
    }

    %% ── Servicios ─────────────────────────────────────────────────
    class AnalysisService {
        -_modelo
        -_movies_df list
        -_dao FachadaDAO
        +analizar(texto, user_id, estrategia) ResultadoAnalisis
    }

    %% ── Relaciones ────────────────────────────────────────────────
    Emocion --> EmocionVO : convierte
    HistorialPelicula --> PeliculaVistaVO : base

    FachadaDAO --> UsuarioDao
    FachadaDAO --> PeliculaDAO
    FachadaDAO --> EmocionDAO
    FachadaDAO --> CicloDAO
    FachadaDAO --> HistorialDAO

    UsuarioDao --> ConexionBD : usa
    PeliculaDAO --> ConexionBD : usa
    EmocionDAO --> ConexionBD : usa
    CicloDAO --> ConexionBD : usa
    HistorialDAO --> ConexionBD : usa

    UsuarioDao ..> Usuario : devuelve
    PeliculaDAO ..> Pelicula : devuelve
    EmocionDAO ..> Emocion : devuelve
    HistorialDAO ..> HistorialPelicula : devuelve
    CicloDAO ..> CicloRecomendacion : devuelve

    EstrategiaRecomendacion <|-- EstrategiaV1
    EstrategiaRecomendacion <|-- EstrategiaV2
    EstrategiaRecomendacion <|-- EstrategiaV3
    EstrategiaFactory --> EstrategiaRecomendacion : instancia

    AnalysisService --> FachadaDAO : consulta/persiste
    AnalysisService --> EstrategiaFactory : selecciona estrategia
    AnalysisService --> ContextoEmocional : construye
    AnalysisService --> ResultadoAnalisis : devuelve
    EstrategiaFactory ..> PerfilUsuario : consume
    EstrategiaFactory ..> ContextoEmocional : consume
```
