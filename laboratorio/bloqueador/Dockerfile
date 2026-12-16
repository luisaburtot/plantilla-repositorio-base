# Imagen base: la misma del atacante, con la versión fija.
FROM alpine:3.20

# nftables aplica las reglas de red y Python ejecuta el bloqueador.
RUN apk add --no-cache nftables python3

# El bloqueador es un solo archivo.
COPY bloqueador.py /bloqueador.py

# Arranca el bloqueador; con -u sus mensajes se muestran al instante.
CMD ["python3", "-u", "/bloqueador.py"]
