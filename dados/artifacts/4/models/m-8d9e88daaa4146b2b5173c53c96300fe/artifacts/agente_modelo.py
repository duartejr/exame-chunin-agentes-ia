"""O agente de boas-vindas empacotado como modelo MLflow ("models from code").

O modelo NAO congela uma versao do prompt: ele carrega prompts:/atendimento-boas-vindas@producao
em tempo de execucao, sempre pelo loader seguro (contrato validado, fallback em @ultima-valida).
"""

import mlflow
from mlflow.pyfunc import PythonModel
from pydantic import BaseModel

from agente import atender


class Atendimento(BaseModel):
    cliente_id: str
    mensagem: str


class AgenteBoasVindas(PythonModel):
    def predict(self, model_input: list[Atendimento], params=None) -> list[str]:
        return [atender(a.cliente_id, a.mensagem) for a in model_input]


mlflow.models.set_model(AgenteBoasVindas())
