"""Agente de boas-vindas: resposta em texto livre, com variaveis obrigatorias no system prompt."""

import os

import mlflow
from openai import OpenAI

from config import GLOBAL, Agente
from loader import carregar_prompt

TRACKING = os.environ.get("MLFLOW_TRACKING_URI") or GLOBAL.get("tracking_uri", "http://127.0.0.1:5000")
mlflow.set_tracking_uri(TRACKING)
mlflow.openai.autolog()

CLIENTES = {
    "4821": {"nome_cliente": "Ana Lima", "plano": "Premium"},
    "5530": {"nome_cliente": "Bruno Reis", "plano": "Basico"},
}


class AgenteBoasVindas:
    def __init__(self, ag: Agente):
        self.ag = ag
        # o LLM e chamado pelo AI Gateway do MLflow: a chave fica guardada no servidor
        self.llm = OpenAI(base_url=f"{TRACKING}/gateway/mlflow/v1", api_key="guardada-no-gateway")

    @mlflow.trace(name="agente_boas_vindas", span_type="AGENT")
    def atender(self, cliente_id: str, mensagem: str, cache_ttl_seconds: float | None = None) -> str:
        pv, _ = carregar_prompt(self.ag, cache_ttl_seconds)
        cfg = pv.model_config or {}
        mensagens = pv.format(
            **CLIENTES[cliente_id],
            politica_cancelamento=self.ag.extra["politica_cancelamento"],
            mensagem=mensagem,
        )
        r = self.llm.chat.completions.create(
            model=cfg["model_name"], messages=mensagens,
            temperature=cfg["temperature"], max_tokens=cfg.get("max_tokens", 300),
        )
        return r.choices[0].message.content
