```mermaid
classDiagram
    class FachadaDAO {
        -_instance FachadaDAO
        -_initialized bool
        +usuario UsuarioDao
        +pelicula PeliculaDAO
        +emocion EmocionDAO
        +ciclo CicloDAO
        +historial HistorialDAO
        +__new__(cls) FachadaDAO
        +obtener_instancia() FachadaDAO
    }

    class UsuarioDao {
        -bd ConexionBD
        +registrar(nombre, contrasena) Usuario
        +login(nombre, contrasena) Usuario
        +obtener_por_token(token) Usuario
        +cerrar_sesion(token) bool
        +eliminar(user_id) bool
    }

    class PeliculaDAO {
        -bd ConexionBD
        +guardar_si_no_existe(id, titulo, genero)
        +obtener_por_id(id) Pelicula
    }

    class EmocionDAO {
        -bd ConexionBD
        +añadir(user_id, texto, emocion, valencia, tiempo) Emocion
        +obtener_ultima(user_id) Emocion
        +obtener_por_usuario(user_id, limit) list
        +borrar_por_usuario(user_id) int
    }

    class CicloDAO {
        -bd ConexionBD
        +crear(user_id, emocion_pre_id, estrategia, tiempo_pre) CicloRecomendacion
        +obtener_por_id(id, user_id) CicloRecomendacion
        +cerrar_ciclo(ciclo_id, user_id, pelicula_id, emocion_post_id)
        +borrar_por_usuario(user_id) int
    }

    class HistorialDAO {
        -bd ConexionBD
        +añadir_pelicula(user_id, pelicula_id, emocion_id, valoracion, texto, tiempo) HistorialPelicula
        +obtener_vistas_por_usuario(user_id, limit) list
        +obtener_por_usuario(user_id, limit) list
        +obtener_entre_fechas(user_id, inicio, fin) list
        +borrar_por_usuario(user_id) int
    }

    FachadaDAO --> UsuarioDao : expone como .usuario
    FachadaDAO --> PeliculaDAO : expone como .pelicula
    FachadaDAO --> EmocionDAO : expone como .emocion
    FachadaDAO --> CicloDAO : expone como .ciclo
    FachadaDAO --> HistorialDAO : expone como .historial
```

## Rol del patrón

`FachadaDAO` combina **Facade** y **Singleton**:

- **Facade**: el resto del sistema accede a cualquier DAO a través de un único punto (`_dao.emocion.añadir(...)`) sin conocer su implementación concreta.
- **Singleton**: `__new__` garantiza que solo existe una instancia, compartida entre `aplicacion.py`, `pipeline.py` y `recomendacion.py`.

## Uso típico

```python
dao = FachadaDAO.obtener_instancia()
emocion = dao.emocion.añadir(user_id=uid, texto=t, emocion="alegria", valencia="positivo", tiempo=ts)
ciclo   = dao.ciclo.crear(user_id=uid, emocion_pre_id=emocion.id, estrategia="v3", tiempo_pre=ts)
```
