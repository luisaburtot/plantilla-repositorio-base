# Imagen base: la misma que usa la API.
FROM python:3.12-slim

# Python no escribe archivos .pyc y muestra los registros al instante.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Carpeta de trabajo dentro de la imagen.
WORKDIR /app

# Primero las librerías: esta capa se reutiliza mientras no cambie
# requirements.txt. Es el archivo de esta carpeta, no el de la raíz.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Después el código de la interfaz, que es un solo archivo.
COPY main.py interfaz/main.py

# Usuario sin privilegios para ejecutar la interfaz.
RUN useradd --create-home --uid 10001 app
USER app

# Puerto en el que escucha la interfaz dentro del contenedor.
EXPOSE 8000

# Docker consulta /salud cada 5 segundos para saber si el contenedor está sano.
HEALTHCHECK --interval=5s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request as u; \
u.urlopen('http://127.0.0.1:8000/salud')"

# Arranca la interfaz escuchando en todas las direcciones.
CMD ["uvicorn", "interfaz.main:app", "--host", "0.0.0.0", "--port", "8000"]
