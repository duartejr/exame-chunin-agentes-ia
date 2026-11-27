"""Agente de triagem: devolve um JSON estruturado a partir da mensagem do cliente.

- o schema de saida vem DA VERSAO DO PROMPT carregada (pv.response_format), nao do yaml: assim o
  par prompt + formato e sempre coerente com o que esta em producao;
- pede saida estruturada ao LLM no modo strict;
- mesmo em strict, valida a resposta contra o schema antes de devolver; se falhar, tenta mais uma
  vez e, persistindo, levanta SaidaInvalida. O resultado da validacao vai para o trace.
"""

import json
import os

import mlflow
from jsonschema import Draft202012Validator
from openai import OpenAI

from config import GLOBAL, Agente
from loader import carregar_prompt

TRACKING = os.environ.get("MLFLOW_TRACKING_URI") or GLOBAL.get("tracking_uri", "http://127.0.0.1:5000")
mlflow.set_tracking_uri(TRACKING)
mlflow.openai.autolog()


class SaidaInvalida(Exception):
    pass


class AgenteTriagem:
    def __init__(self, ag: Agente):
        self.ag = ag
        self.llm = OpenAI(base_url=f"{TRACKING}/gateway/mlflow/v1", api_key="guardada-no-gateway")

    @mlflow.trace(name="agente_triagem", span_type="AGENT")
    def triar(self, mensagem: str, cache_ttl_seconds: float | None = None) -> dict:
        pv, _ = carregar_prompt(self.ag, cache_ttl_seconds)
        cfg, schema = pv.model_config, pv.response_format
        mensagens = pv.format(
            produtos=self.ag.extra["produtos"], canais_humanos=self.ag.extra["canais_humanos"], mensagem=mensagem
        )
        validador = Draft202012Validator(schema)
        span = mlflow.get_current_active_span()
        erros = []
        for tentativa in (1, 2):
            r = self.llm.chat.completions.create(
                model=cfg["model_name"], messages=mensagens,
                temperature=cfg["temperature"], max_tokens=cfg.get("max_tokens", 300),
                response_format={"type": "json_schema", "json_schema": {"name": "triagem", "strict": True, "schema": schema}},
            )
            try:
                saida = json.loads(r.choices[0].message.content)
                erros = [e.message for e in validador.iter_errors(saida)]
            except json.JSONDecodeError as e:
                saida, erros = None, [f"JSON invalido: {e}"]
            if not erros:
                if span is not None:
                    span.set_attributes({"saida.valida": True, "saida.tentativas": tentativa})
                return saida
        if span is not None:
            span.set_attributes({"saida.valida": False, "saida.erros": "; ".join(erros)[:500]})
        raise SaidaInvalida("; ".join(erros))
