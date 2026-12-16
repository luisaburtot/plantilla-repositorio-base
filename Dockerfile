# Imagen base: Python 3.12 en su variante reducida, la misma versión que el
# entorno local.
FROM python:3.12-slim

# Python no escribe archivos .pyc y muestra los registros al instante.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Carpeta de trabajo dentro de la imagen.
WORKDIR /app

# Primero las librerías: esta capa se reutiliza mientras no cambie
# requirements.txt.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Después los datos que lee el servicio y, al final, su código, que es lo
# que más cambia.
COPY datos/ datos/
COPY servicio/ servicio/

# Usuario sin privilegios para ejecutar el servicio, y la carpeta donde
# escribe el registro de decisiones.
RUN useradd --create-home --uid 10001 app \
    && mkdir registros \
    && chown app registros
USER app

# Puerto en el que escucha el servicio.
EXPOSE 8000

# Docker consulta /salud cada 5 segundos para saber si el contenedor está sano.
HEALTHCHECK --interval=5s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request as u; \
u.urlopen('http://127.0.0.1:8000/salud')"

# Arranca el servicio escuchando en todas las direcciones.
CMD ["uvicorn", "servicio.main:app", "--host", "0.0.0.0", "--port", "8000"]
