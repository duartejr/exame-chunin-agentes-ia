#!/usr/bin/env bash
# Prepara os dados (so na primeira vez) e sobe o MLflow com os resultados do exame.
#   ./abrir.sh              -> MLflow em http://127.0.0.1:5000
# Em outro terminal: abra o deck local com `./abrir.sh deck` (ou deck/local/index.html no navegador).
cd "$(dirname "$0")"
if [ "$1" = "deck" ]; then
  uv run python deck/montar_local.py && echo "Abra deck/local/index.html no navegador (setas navegam, N mostra as notas, F tela cheia)."
  exit 0
fi
uv run python preparar.py
export MLFLOW_SERVER_ENABLE_CUSTOM_SCORERS=true   # lista os scorers de codigo na pagina Judges
export MLFLOW_DISABLE_AGENT_HINT=1
exec uv run mlflow server \
  --backend-store-uri "sqlite:///$PWD/mlruns-data/mlflow.db" \
  --default-artifact-root "$PWD/mlruns-data/artifacts" \
  --host 127.0.0.1 --port 5000
