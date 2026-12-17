#infrastructure/docker/frontend/Dockerfile
FROM node:22-alpine
WORKDIR /app
# Copiamos únicamente package.json y package-lock.json
COPY frontend/package*.json ./
# Instalamos dependencias
RUN npm install
COPY frontend .
EXPOSE 3000
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
#CMD ["sh", "-c", "npm install && npm run dev -- --host","80"]