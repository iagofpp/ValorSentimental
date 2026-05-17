"""
Este archivo es el punto de entrada del servidor.
Importa la app Flask singleton y la ejecuta en el puerto indicado (por defecto 5000).
"""

import os
from aplicacion import app

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    host = os.getenv("HOST", "0.0.0.0")
    debug = os.getenv("FLASK_ENV", "production") == "development"
    app.run(host=host, port=port, debug=debug)
