#infrastructure/docker/frontend/Dockerfile
FROM node:22.16.0-alpine3.22

WORKDIR /app

# Copiar archivos de dependencias
COPY frontend/package*.json ./

# Instalar dependencias con reintentos ante problemas de red
RUN npm ci \
    --fetch-retries=5 \
    --fetch-timeout=600000 \
    --fetch-retry-mintimeout=20000 \
    --fetch-retry-maxtimeout=120000

# Copiar código fuente
COPY frontend/ .

EXPOSE 3000

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]