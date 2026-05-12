# Diagramas de Patrones de Diseño - ValorSentimental

## 1. Patrón Singleton: ConexionBD

```mermaid
classDiagram
    class ConexionBD {
        -instancia ConexionBD
        -db_path str
        +new(cls) ConexionBD
        +instancia() ConexionBD
        +obtener_conexion() Connection
    }

    note for ConexionBD "Singleton clásico que garantiza una única instancia de conexión a la base de datos SQLite"
```

### Explicación del Singleton:

- **`_instancia`**: Variable de clase que almacena la única instancia (inicialmente `None`)
- **`__new__()`**: Método que controla la creación de objetos:
  - Si `_instancia` es `None`, crea la primera instancia
  - Si ya existe, devuelve la instancia existente
- **`instancia()`**: Método de conveniencia para obtener la instancia
- **Beneficio**: Garantiza que toda la aplicación comparta una única conexión a la BD

---

## 2. Patrón Factory + DAO + DO/VO

```mermaid
classDiagram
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

    class EmocionVO {
        +id int
        +emocion str
        +valencia str
        +analizado_en str
        +texto_analizado str
        +desde(e) EmocionVO
    }

    class PeliculaVistaVO {
        +id int
        +user_id str
        +movie_id str
        +titulo str
        +emocion str
        +valoracion float
        +texto_sesion str
        +visto_en str
    }

    class UsuarioDao {
        -bd ConexionBD
        +obtener_conexion() Connection
        +registrar(nombre, contrasena) Usuario
        +login(nombre, contrasena) Usuario
        +obtener_por_id(user_id) Usuario
        +obtener_por_nombre(nombre) Usuario
        +obtener_por_token(token) Usuario
        +actualizar_token(user_id, token) bool
        +cerrar_sesion(token) bool
        +actualizar_contrasena(user_id, contrasena_nueva) bool
        +eliminar(user_id) bool
    }

    class PeliculaDao {
        -bd ConexionBD
        +obtener_conexion() Connection
    }

    class EmocionDao {
        -bd ConexionBD
        +obtener_conexion() Connection
    }

    class HistorialDao {
        -bd ConexionBD
        +obtener_conexion() Connection
    }

    class CicloDao {
        -bd ConexionBD
        +obtener_conexion() Connection
    }

    class ConexionBD {
        -instancia ConexionBD
        -db_path str
        +new(cls) ConexionBD
        +instancia() ConexionBD
        +obtener_conexion() Connection
    }

    EmocionVO "1" <-- "1" Emocion : convierte desde
    PeliculaVistaVO "1" --> "1" HistorialPelicula : basado en
    PeliculaVistaVO "1" --> "1" Pelicula : contiene datos de

    UsuarioDao "1" --> "1" ConexionBD : usa Singleton
    PeliculaDao "1" --> "1" ConexionBD : usa Singleton
    EmocionDao "1" --> "1" ConexionBD : usa Singleton
    HistorialDao "1" --> "1" ConexionBD : usa Singleton
    CicloDao "1" --> "1" ConexionBD : usa Singleton

    UsuarioDao "1" --> "*" Usuario : gestiona CRUD
    PeliculaDao "1" --> "*" Pelicula : gestiona CRUD
    EmocionDao "1" --> "*" Emocion : gestiona CRUD
    HistorialDao "1" --> "*" HistorialPelicula : gestiona CRUD
    CicloDao "1" --> "*" CicloRecomendacion : gestiona CRUD
```

---

## 3. Diagrama de Capas (Arquitectura)

```mermaid
graph TB
    subgraph Presentacion["CAPA PRESENTACION"]
        API["REST API / Vue.js"]
    end

    subgraph Servicios["CAPA SERVICIOS"]
        Recomendacion["RecomendacionService"]
        Pipeline["PipelineService"]
        Analisis["AnalisisSentimientosService"]
        Calculos["CalculosService"]
    end

    subgraph AccesoDatos["CAPA ACCESO A DATOS (DAOs)"]
        UsuarioDAO["UsuarioDao"]
        PeliculaDAO["PeliculaDao"]
        EmocionDAO["EmocionDao"]
        HistorialDAO["HistorialDao"]
        CicloDAO["CicloDao"]
    end

    subgraph Objetos["CAPA OBJETOS (DOs y VOs)"]
        DO["Domain Objects<br/>Usuario, Pelicula, Emocion<br/>HistorialPelicula, CicloRecomendacion"]
        VO["Value Objects<br/>EmocionVO, PeliculaVistaVO"]
    end

    subgraph BaseDatos["CAPA BASE DE DATOS"]
        Singleton["ConexionBD<br/>Singleton"]
        SQLite["SQLite<br/>history.db"]
    end

    API --> Recomendacion
    API --> Pipeline
    API --> Analisis

    Recomendacion --> UsuarioDAO
    Recomendacion --> PeliculaDAO
    Recomendacion --> EmocionDAO
    Recomendacion --> CicloDAO

    Pipeline --> EmocionDAO
    Pipeline --> HistorialDAO

    Analisis --> EmocionDAO

    UsuarioDAO --> DO
    PeliculaDAO --> DO
    EmocionDAO --> DO
    HistorialDAO --> DO
    CicloDAO --> DO

    DO --> VO

    UsuarioDAO --> Singleton
    PeliculaDAO --> Singleton
    EmocionDAO --> Singleton
    HistorialDAO --> Singleton
    CicloDAO --> Singleton

    Singleton --> SQLite
```

---

## 4. Patrón Factory (implícito en DAOs)

```mermaid
classDiagram
    class DaoFactory {
        -usuario_dao UsuarioDao
        -pelicula_dao PeliculaDao
        -emocion_dao EmocionDao
        -historial_dao HistorialDao
        -ciclo_dao CicloDao
        +obtener_usuario_dao() UsuarioDao
        +obtener_pelicula_dao() PeliculaDao
        +obtener_emocion_dao() EmocionDao
        +obtener_historial_dao() HistorialDao
        +obtener_ciclo_dao() CicloDao
    }

    class UsuarioDao {
        -bd ConexionBD
        +obtener_conexion() Connection
    }

    class PeliculaDao {
        -bd ConexionBD
        +obtener_conexion() Connection
    }

    class EmocionDao {
        -bd ConexionBD
        +obtener_conexion() Connection
    }

    class HistorialDao {
        -bd ConexionBD
        +obtener_conexion() Connection
    }

    class CicloDao {
        -bd ConexionBD
        +obtener_conexion() Connection
    }

    DaoFactory --> UsuarioDao : crea/devuelve
    DaoFactory --> PeliculaDao : crea/devuelve
    DaoFactory --> EmocionDao : crea/devuelve
    DaoFactory --> HistorialDao : crea/devuelve
    DaoFactory --> CicloDao : crea/devuelve

    note for DaoFactory "Factory Pattern: proporciona un punto único de acceso a todos los DAOs. Beneficios: centralización, testing y consistencia"
```

## 6. Responsabilidades por Capa

| Capa | Responsabilidad | Ejemplo |
|------|-----------------|---------|
| **DO (Domain Objects)** | Entidades del negocio, sin lógica | `Usuario`, `Pelicula`, `Emocion` |
| **VO (Value Objects)** | Objetos inmutables para transferencia | `EmocionVO`, `PeliculaVistaVO` |
| **DAO (Data Access Object)** | Abstracción de acceso a datos | `UsuarioDao.login()`, `EmocionDao.crear()` |
| **Singleton (ConexionBD)** | Garantiza conexión única a BD | Una única instancia compartida |
| **Servicios** | Lógica de negocio | `RecomendacionService`, `AnalisisSentimientos` |

---

## 7. Ventajas de esta Arquitectura

### Singleton (ConexionBD)
✅ Una única conexión a la BD  
✅ Gestión centralizada de recursos  
✅ Thread-safe (si se implementa correctamente)  
✅ Fácil de testear (se puede mockear)

### DAO Pattern
✅ Abstracción del acceso a datos  
✅ Facilita cambiar de BD sin afectar servicios  
✅ Centraliza lógica SQL  
✅ Reutilizable  

### DO/VO Pattern
✅ Separación clara de responsabilidades  
✅ VOs inmutables = seguridad en concurrencia  
✅ DOs para persistencia, VOs para transferencia  
✅ Facilita serialización a JSON

---

## 8. Recomendaciones de Mejora

### Implementar DaoFactory
```python
class DaoFactory:
    _daos = {}
    
    @staticmethod
    def obtener_usuario_dao() -> UsuarioDao:
        if 'usuario' not in DaoFactory._daos:
            DaoFactory._daos['usuario'] = UsuarioDao()
        return DaoFactory._daos['usuario']
```

### Agregar Interfaz Base para DAOs
```python
from abc import ABC, abstractmethod

class BaseDao(ABC):
    def __init__(self):
        self._bd = ConexionBD.instancia()
    
    @abstractmethod
    def obtener_por_id(self, id): pass
    
    @abstractmethod
    def crear(self, obj): pass
    
    @abstractmethod
    def actualizar(self, obj): pass
    
    @abstractmethod
    def eliminar(self, id): pass
```
