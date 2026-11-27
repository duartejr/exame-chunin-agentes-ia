"""Cria no AI Gateway do MLflow o endpoint usado pelo Playground (e pelo agente).

    uv run python exame/gateway.py

A chave do OpenRouter vai como segredo cifrado no servidor; ela nao aparece na UI.
"""

import os

import mlflow
from dotenv import load_dotenv
from mlflow.entities.gateway_endpoint import GatewayEndpointModelConfig, GatewayModelLinkageType
from mlflow.tracking import MlflowClient

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

ENDPOINTS = {
    "agente-suporte-llm": "openai/gpt-4o-mini",  # o Genin
    "juiz-llm": "openai/gpt-4.1-mini",  # os Jonin: modelo diferente do agente
}


def main():
    mlflow.set_tracking_uri("http://127.0.0.1:5000")
    # O uso do Gateway (custo e tokens por endpoint) fica num experimento proprio, fora do exame.
    uso = mlflow.set_experiment("ai-gateway-uso").experiment_id
    store = MlflowClient("http://127.0.0.1:5000")._tracking_client.store
    existentes = {e.name for e in store.list_gateway_endpoints()}
    segredos = {s.secret_name: s for s in store.list_secret_infos()}
    segredo = segredos.get("openrouter") or store.create_gateway_secret(
        secret_name="openrouter",
        secret_value={"api_key": os.environ["OPENROUTER_API_KEY"]},
        provider="openrouter",
    )
    for nome, modelo_nome in ENDPOINTS.items():
        if nome in existentes:
            print("endpoint ja existe:", nome)
            continue
        modelo = store.create_gateway_model_definition(
            name=f"{modelo_nome} (OpenRouter)",
            secret_id=segredo.secret_id,
            provider="openrouter",
            model_name=modelo_nome,
        )
        ep = store.create_gateway_endpoint(
            name=nome,
            model_configs=[
                GatewayEndpointModelConfig(
                    model_definition_id=modelo.model_definition_id,
                    linkage_type=GatewayModelLinkageType.PRIMARY,
                )
            ],
            experiment_id=uso,
        )
        print("endpoint criado:", ep.name)


if __name__ == "__main__":
    main()
