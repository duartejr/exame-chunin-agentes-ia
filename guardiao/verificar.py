"""Valida os .md e o schema de saida de cada agente contra o seu config.yaml, SEM precisar do MLflow.

    uv run python guardiao/verificar.py            # todos os agentes (o que o CI roda)
    uv run python guardiao/verificar.py triagem    # um agente

Fecha o lado do git: quem apagar uma variavel do .md, ou escrever um schema que o modo strict
recusaria, quebra o build antes de a versao chegar ao MLflow.
"""

import sys

from mlflow.entities.model_registry.prompt_version import PromptVersion

from config import carregar, todos
from contrato import checar_schema, validar


def verificar(ag) -> bool:
    pv = PromptVersion(
        name=ag.prompt, version=1, template=ag.template_dos_arquivos(),
        model_config=ag.model_config, response_format=ag.response_format,
    )
    problemas = (checar_schema(ag.response_format) if ag.response_format else []) + validar(pv, ag)
    if problemas:
        print(f"[{ag.nome}] CONTRATO QUEBRADO:")
        for p in problemas:
            print("  -", p)
        return False
    saida = "saida estruturada" if ag.response_format else "texto livre"
    print(f"[{ag.nome}] ok: {', '.join(p.name for p in ag.arquivos())} + config.yaml ({saida})")
    return True


if __name__ == "__main__":
    agentes = [carregar(n) for n in sys.argv[1:]] or todos()
    resultados = [verificar(ag) for ag in agentes]
    sys.exit(0 if all(resultados) else 1)
