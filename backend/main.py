"""
Este archivo es el punto de entrada del servidor.
Importa la app Flask singleton y la ejecuta en el puerto 5000.
"""

from aplicacion import app

if __name__ == "__main__":
    app.run(port=5000)
