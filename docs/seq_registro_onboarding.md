```mermaid
sequenceDiagram
    participant Cliente as Vue (AuthView + PreferencesView)
    participant Flask as Flask /auth & /onboarding
    participant DAO as FachadaDAO
    participant BD as SQLite

    %% ── Fase 1: Registro ──────────────────────────────────────────
    Cliente->>Flask: POST /auth/register {username, password}
    Flask->>Flask: validar longitud (username>=3, password>=6)
    Flask->>DAO: usuario.registrar(username, password)
    DAO->>DAO: generate_password_hash(password)
    DAO->>DAO: generar UUID como id
    DAO->>BD: INSERT INTO Usuarios
    alt Username ya existe (UNIQUE constraint)
        BD-->>DAO: IntegrityError
        DAO-->>Flask: None
        Flask-->>Cliente: 409 {error: "El nombre de usuario ya existe"}
    end
    BD-->>DAO: OK
    DAO->>DAO: generar session_token UUID
    DAO->>BD: UPDATE session_token
    BD-->>DAO: OK
    DAO-->>Flask: Usuario(id, username, token)
    Flask-->>Cliente: 201 {user_id, username, token}

    %% ── Fase 2: Onboarding de historial ──────────────────────────
    Cliente->>Flask: GET /peliculas/populares?limit=20
    Flask->>Flask: ordenar movies_df por puntuación bayesiana
    Flask-->>Cliente: 200 {items: [{movie_id, titulo, genero, rating_mean},...]}

    Cliente->>Cliente: usuario selecciona películas ya vistas y puntúa

    Cliente->>Flask: POST /onboarding/historial<br/>{user_id, token, peliculas:[{movie_id, titulo, valoracion},...]}
    Flask->>DAO: usuario.obtener_por_token(token)
    DAO->>BD: SELECT Usuarios WHERE session_token
    BD-->>DAO: Row
    alt Token inválido
        DAO-->>Flask: None
        Flask-->>Cliente: 401 {error: "Token inválido"}
    end
    DAO-->>Flask: usuario

    loop Por cada película en peliculas[]
        Flask->>DAO: pelicula.guardar_si_no_existe(movie_id, titulo, genero)
        DAO->>BD: INSERT OR IGNORE INTO Peliculas
        BD-->>DAO: OK
        Flask->>DAO: historial.añadir_pelicula(user_id, movie_id, emocion_id=None, valoracion, texto=None, tiempo)
        DAO->>BD: INSERT INTO Historial_Peliculas
        BD-->>DAO: OK
    end

    Flask-->>Cliente: 201 {ok: true, guardadas: N}

    Cliente->>Cliente: redirige a ChatView
```

## Puntos clave

- El **token** generado en el registro se usa inmediatamente para autenticar el onboarding, evitando un login adicional.
- Las películas populares se calculan en memoria sobre `movies_df` (MovieLens) con suavizado bayesiano, sin consulta a BD.
- `guardar_si_no_existe` usa `INSERT OR IGNORE` para que películas ya presentes no provoquen error.
- El historial de onboarding **sin emoción** (`emocion_id=None`) sirve para construir el perfil de zona de confort del usuario desde el primer análisis emocional.
