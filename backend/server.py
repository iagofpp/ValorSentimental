"""
Este archivo es el punto de entrada del servidor
Crea la aplicacion Flask y la ejecuta en el puerto 5000. 
"""

from app_factory import create_app

app = create_app()

if __name__ == "__main__":
    app.run(port=5000)
