"""Registra no MLflow uma versao nova do prompt de um agente, a partir dos .md e do config.yaml.

    uv run python sincronizar.py <agente>       # ou sem argumento: todos os agentes

- valida o contrato (e o schema de saida) antes; se quebrar, nao registra nada;
- so registra se o template, o model_config ou o response_format mudaram;
- marca a versao com origem=git e o commit message com o hash do conteudo;
- NAO promove: promover e um passo separado (promover.py), depois da avaliacao.
"""

import hashlib
import json
import sys

import mlflow
from mlflow.entities.model_registry.prompt_version import PromptModelConfig, PromptVersion

from config import GLOBAL, Agente, carregar, todos
from contrato import checar_schema, validar

mlflow.set_tracking_uri(GLOBAL["tracking_uri"])


def sincronizar(ag: Agente) -> int | None:
    template, cfg, schema = ag.template_dos_arquivos(), ag.model_config, ag.response_format
    problemas = (checar_schema(schema) if schema else []) + validar(
        PromptVersion(name=ag.prompt, version=1, template=template, model_config=cfg, response_format=schema), ag
    )
    if problemas:
        print(f"[{ag.nome}] NAO SINCRONIZADO, contrato quebrado:", "; ".join(problemas))
        return None

    client = mlflow.MlflowClient()
    versoes = sorted(client.search_prompt_versions(ag.prompt), key=lambda v: int(v.version)) if _existe(client, ag) else []
    if versoes:
        ultima = versoes[-1]
        if ultima.template == template and (ultima.model_config or {}) == cfg and (ultima.response_format or None) == schema:
            print(f"[{ag.nome}] sem mudanca: v{ultima.version} ja tem este conteudo")
            return int(ultima.version)

    mlflow.set_experiment(GLOBAL["experimento"])  # liga o prompt ao experimento
    conteudo = json.dumps([template, cfg, schema], sort_keys=True)
    arquivos = ", ".join(str(p.relative_to(ag.pasta)) for p in ag.arquivos())
    pv = mlflow.genai.register_prompt(
        name=ag.prompt,
        template=template,
        model_config=PromptModelConfig(**cfg),
        response_format=schema,
        commit_message=f"sincronizado do git ({arquivos}) #{hashlib.sha256(conteudo.encode()).hexdigest()[:8]}",
        tags={"origem": "git"},
    )
    print(f"[{ag.nome}] registrado {ag.prompt} v{pv.version} (origem=git). Para promover: promover.py {ag.nome} {pv.version}")
    return int(pv.version)


def _existe(client, ag) -> bool:
    try:
        return client.get_prompt(ag.prompt) is not None
    except Exception:
        return False


if __name__ == "__main__":
    agentes = [carregar(n) for n in sys.argv[1:]] or todos()
    sys.exit(0 if all(sincronizar(ag) is not None for ag in agentes) else 1)
