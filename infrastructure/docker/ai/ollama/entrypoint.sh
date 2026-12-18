#!/bin/bash
# infrastructure/docker/ai/ollama/entrypoint.sh
set -e

BASE_MODEL="${OLLAMA_BASE_MODEL:-qwen2.5:3b}"
TARGET_MODEL="${OLLAMA_MODEL_NAME:-qwen2.5:3b-industrial}"

echo "Iniciando servidor Ollama..."
ollama serve &
OLLAMA_PID=$!

echo "Esperando disponibilidad de Ollama..."
until ollama list >/dev/null 2>&1; do
    sleep 2
done

echo "Generando Modelfile dinámico para BASE=${BASE_MODEL} -> TARGET=${TARGET_MODEL}..."
cat <<EOF > /tmp/Modelfile.dynamic
FROM ${BASE_MODEL}
PARAMETER temperature 0.0
PARAMETER stop "[/INST]"
PARAMETER stop "]"
SYSTEM "Eres un ingeniero experto en catalogación industrial y gestión de datos maestros (MDM). Tu tarea es analizar descripciones caóticas, normalizarlas y extraer atributos estrictos en formato JSONSchema sin inventar información."
EOF

ollama create "${TARGET_MODEL}" -f /tmp/Modelfile.dynamic

echo "Modelos disponibles:"
ollama list

wait "$OLLAMA_PID"