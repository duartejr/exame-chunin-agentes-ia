"""O agente empacotado como modelo MLflow ("models from code").

Logado por exame/versionar.py com um model_config por versao:
    {"versao": "v3", "prompt": "prompts:/agente-suporte/3"}
A assinatura (entrada e saida) vem das anotacoes de tipo do predict.
"""

import mlflow
from mlflow.pyfunc import PythonModel
from pydantic import BaseModel

from agente import criar_agente


class Pedido(BaseModel):
    pedido: str


class AgenteSuporte(PythonModel):
    def load_context(self, context):
        cfg = context.model_config
        self.agente = criar_agente(cfg["versao"], prompt_uri=cfg["prompt"])

    def predict(self, model_input: list[Pedido], params=None) -> list[str]:
        return [self.agente(p.pedido) for p in model_input]


mlflow.models.set_model(AgenteSuporte())
