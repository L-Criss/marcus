#infrastructure/docker/frontend/Dockerfile
FROM node:22.16.0-alpine3.22

WORKDIR /app

COPY frontend/package*.json ./

RUN npm ci

COPY frontend .

EXPOSE 3000

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]