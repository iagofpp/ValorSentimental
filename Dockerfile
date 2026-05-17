# Backend - Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el código del backend
COPY backend/ ./backend/
COPY data/ ./data/

# Crear directorio para la base de datos
RUN mkdir -p /app/backend

WORKDIR /app/backend

# Exponer puerto
EXPOSE 5000

# Variables de entorno por defecto
ENV FLASK_APP=aplicacion.py
ENV PYTHONUNBUFFERED=1

# Comando para iniciar la app
CMD ["python", "main.py"]
