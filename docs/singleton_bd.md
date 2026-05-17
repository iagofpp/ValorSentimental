```mermaid
classDiagram
    class ConexionBD {
        -instancia ConexionBD
        -db_path str
        +new(cls) ConexionBD
        +instancia() ConexionBD
        +obtener_conexion() Connection
    }
``` 