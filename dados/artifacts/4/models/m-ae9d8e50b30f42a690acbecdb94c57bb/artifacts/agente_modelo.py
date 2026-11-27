"""O agente de triagem empacotado como modelo MLflow ("models from code").

A assinatura (entrada `mensagem`, saida com um campo por propriedade do JSON schema) e gerada pelo
configurar.py a partir do config.yaml, que tambem vai como artefato do modelo.
"""

import mlflow
import pandas as pd
from mlflow.pyfunc import PythonModel

from agente import AgenteTriagem
from config import de_arquivo


class ModeloTriagem(PythonModel):
    def load_context(self, context):
        self.agente = AgenteTriagem(de_arquivo(context.artifacts["config"]))

    def predict(self, context, model_input, params=None):
        linhas = model_input.to_dict("records") if isinstance(model_input, pd.DataFrame) else model_input
        return pd.DataFrame([self.agente.triar(linha["mensagem"]) for linha in linhas])


mlflow.models.set_model(ModeloTriagem())
