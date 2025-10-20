# Imagen base de Python 3.11 slim para menor tamaño
FROM python:3.11-slim

# Establecer el directorio de trabajo dentro del contenedor
WORKDIR /app

# Copiar archivos de dependencias del sistema
COPY packages.txt .

# Instalar dependencias del sistema necesarias para audio y multimedia
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    portaudio19-dev \
    flac \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Copiar archivo de dependencias de Python
COPY requirements.txt .

# Instalar dependencias de Python
RUN pip install --no-cache-dir -r requirements.txt

# Copiar todo el código de la aplicación al contenedor
COPY . .

# Exponer el puerto 8501 que usa Streamlit por defecto
EXPOSE 8501

# Configurar Streamlit para modo servidor
ENV STREAMLIT_SERVER_PORT=8501
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

# Comando para ejecutar la aplicación Streamlit
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
