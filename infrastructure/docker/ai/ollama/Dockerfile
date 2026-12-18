# infrastructure/docker/ai/ollama/Dockerfile
FROM ollama/ollama:latest

WORKDIR /app/inference

COPY infrastructure/docker/ai/ollama/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

EXPOSE 11434

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]