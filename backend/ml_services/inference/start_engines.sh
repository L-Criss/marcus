#!/bin/bash
# ml_services/inference/start_engines.sh

set -e

echo "Iniciando Runtimes de Inteligencia Artificial..."

# 1. Levantar Ollama en segundo plano
ollama serve &
OLLAMA_PID=$!

# 2. Esperar a que Ollama esté realmente disponible
echo "Esperando a que Ollama esté disponible..."

until ollama list >/dev/null 2>&1; do
    sleep 2
done

echo "Ollama disponible."

# 3. Crear/actualizar el modelo personalizado
echo "Verificando modelo qwen2.5:3b-industrial..."

ollama create qwen2.5:3b-industrial -f ./QwenModelfile

echo "Modelo qwen2.5:3b-industrial listo."

# 4. Mostrar modelos disponibles
ollama list

echo "Todos los motores de IA están listos y escuchando peticiones."

# 5. Mantener vivo el proceso principal del contenedor
wait "$OLLAMA_PID"