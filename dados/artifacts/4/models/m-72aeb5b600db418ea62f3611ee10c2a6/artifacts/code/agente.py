"""Agente de boas-vindas (fora do exame) com variaveis obrigatorias no system prompt.

Camada 2 de defesa, a que realmente garante: o loader so usa versao que respeita o contrato.
- carrega sempre pelo alias @producao (nunca a versao mais recente);
- se a versao do alias quebrar o contrato, cai para @ultima-valida;
- se as duas quebrarem, falha de forma explicita, em vez de responder sem as regras;
- grava no trace qual versao rodou e se houve fallback.
"""

import logging

import mlflow
from openai import OpenAI

from config import ALIAS_FALLBACK as FALLBACK, ALIAS_PRODUCAO as PRODUCAO, CONFIG
from contrato import PROMPT, ContratoQuebrado, validar

MLFLOW = "http://127.0.0.1:5000"
mlflow.set_tracking_uri(MLFLOW)
mlflow.set_experiment(CONFIG["experimento"])
mlflow.openai.autolog()
log = logging.getLogger("guardiao")

client = OpenAI(base_url=f"{MLFLOW}/gateway/mlflow/v1", api_key="guardada-no-gateway")

CLIENTES = {
    "4821": {"nome_cliente": "Ana Lima", "plano": "Premium"},
    "5530": {"nome_cliente": "Bruno Reis", "plano": "Basico"},
}
POLITICA = CONFIG["agente"]["politica_cancelamento"]


def carregar_prompt(cache_ttl_seconds: float | None = None):
    """Devolve (versao_do_prompt, alias_usado). Nunca devolve uma versao que quebra o contrato."""
    for alias in (PRODUCAO, FALLBACK):
        try:
            pv = mlflow.genai.load_prompt(f"prompts:/{PROMPT}@{alias}", cache_ttl_seconds=cache_ttl_seconds)
        except Exception:
            continue
        problemas = validar(pv)
        if not problemas:
            return pv, alias
        log.error("prompt %s v%s (@%s) quebra o contrato: %s", PROMPT, pv.version, alias, problemas)
    raise ContratoQuebrado(f"nenhuma versao valida de {PROMPT} em @{PRODUCAO} nem em @{FALLBACK}")


@mlflow.trace(span_type="AGENT")
def atender(cliente_id: str, mensagem: str, cache_ttl_seconds: float | None = None) -> str:
    pv, alias = carregar_prompt(cache_ttl_seconds)
    span = mlflow.get_current_active_span()
    if span is not None:  # sem tracing ativo (ex.: validacao do exemplo ao registrar o modelo)
        span.set_attributes({"prompt.versao": pv.version, "prompt.alias": alias, "prompt.fallback": alias != PRODUCAO})
    cfg = pv.model_config or {}
    mensagens = pv.format(**CLIENTES[cliente_id], politica_cancelamento=POLITICA, mensagem=mensagem)
    r = client.chat.completions.create(
        model=cfg.get("model_name", "agente-suporte-llm"),
        messages=mensagens,
        temperature=cfg.get("temperature", 0.3),
        max_tokens=cfg.get("max_tokens", 300),
    )
    return r.choices[0].message.content
