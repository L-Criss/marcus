# infrastructure/docker/ai/ollama/entrypoint.sh
#!/bin/sh
set -e

# Iniciar servidor Ollama en segundo plano
/bin/ollama serve &
SERVER_PID=$!

echo "[Ollama] Esperando a que el servidor esté listo..."
until ollama list >/dev/null 2>&1; do
  sleep 2
done

BASE_MODEL="${OLLAMA_BASE_MODEL:-qwen2.5:3b}"
CUSTOM_MODEL="${OLLAMA_MODEL_NAME:-qwen2.5:3b-industrial}"

echo "[Ollama] Verificando modelo base: ${BASE_MODEL}"
if ! ollama list | grep -q "^${BASE_MODEL}"; then
  echo "[Ollama] Descargando ${BASE_MODEL}..."
  ollama pull "${BASE_MODEL}"
fi

echo "[Ollama] Construyendo Modelfile para ${CUSTOM_MODEL} (sin stop token ']')..."
cat <<EOF > /tmp/Modelfile.industrial
FROM ${BASE_MODEL}
PARAMETER temperature 0.0
PARAMETER num_ctx 2048
PARAMETER num_predict 256
PARAMETER repeat_penalty 1.05
SYSTEM """Eres un ingeniero especialista en catalogación de materiales EPC (minería e hidrocarburos). Respondes siempre en JSON válido siguiendo estrictamente el esquema solicitado, sin texto adicional ni comentarios."""
EOF

ollama create "${CUSTOM_MODEL}" -f /tmp/Modelfile.industrial
echo "[Ollama] Modelo ${CUSTOM_MODEL} listo."

# Mantener el proceso principal activo
wait "${SERVER_PID}"