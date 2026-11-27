"""O agente de boas-vindas empacotado como modelo MLflow ("models from code").

O config.yaml vai como artefato do modelo; o prompt e carregado em tempo de execucao pelo alias
de producao, sempre pelo loader seguro (contrato validado, fallback no alias de fallback).
"""

import mlflow
from mlflow.pyfunc import PythonModel
from pydantic import BaseModel

from agente import AgenteBoasVindas
from config import de_arquivo


class Atendimento(BaseModel):
    cliente_id: str
    mensagem: str


class ModeloBoasVindas(PythonModel):
    def load_context(self, context):
        self.agente = AgenteBoasVindas(de_arquivo(context.artifacts["config"]))

    def predict(self, model_input: list[Atendimento], params=None) -> list[str]:
        return [self.agente.atender(a.cliente_id, a.mensagem) for a in model_input]


mlflow.models.set_model(ModeloBoasVindas())
