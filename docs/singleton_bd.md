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