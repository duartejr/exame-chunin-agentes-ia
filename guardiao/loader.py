"""Loader seguro, compartilhado por todos os agentes: a camada que realmente garante.

- carrega sempre pelo alias de producao (nunca a versao mais recente);
- se a versao quebrar o contrato, cai para o alias de fallback;
- se as duas quebrarem, falha de forma explicita, em vez de responder sem as regras;
- grava no span atual qual versao rodou e se houve fallback.
"""

import logging

import mlflow

from config import Agente
from contrato import ContratoQuebrado, validar

log = logging.getLogger("guardiao")


def carregar_prompt(ag: Agente, cache_ttl_seconds: float | None = None):
    """Devolve (versao_do_prompt, alias_usado). Nunca devolve uma versao que quebra o contrato."""
    for alias in (ag.producao, ag.fallback):
        try:
            pv = mlflow.genai.load_prompt(f"prompts:/{ag.prompt}@{alias}", cache_ttl_seconds=cache_ttl_seconds)
        except Exception:
            continue
        problemas = validar(pv, ag)
        if not problemas:
            span = mlflow.get_current_active_span()
            if span is not None:  # sem tracing ativo (ex.: validacao do exemplo ao registrar o modelo)
                span.set_attributes({"prompt.versao": pv.version, "prompt.alias": alias, "prompt.fallback": alias != ag.producao})
            return pv, alias
        log.error("prompt %s v%s (@%s) quebra o contrato: %s", ag.prompt, pv.version, alias, problemas)
    raise ContratoQuebrado(f"nenhuma versao valida de {ag.prompt} em @{ag.producao} nem em @{ag.fallback}")
