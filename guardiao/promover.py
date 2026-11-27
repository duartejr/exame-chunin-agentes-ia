"""O gate de promocao: o UNICO caminho previsto para mover o alias de producao.

    uv run python promover.py <agente> <versao>      # ex.: promover.py triagem 2

So promove se a versao respeitar o contrato. Ao promover, o alias de fallback acompanha:
ele e o ponto de retorno do loader e do vigia.
"""

import sys

import mlflow

from config import GLOBAL, Agente, carregar
from contrato import validar

mlflow.set_tracking_uri(GLOBAL["tracking_uri"])


def promover(ag: Agente, versao: int) -> bool:
    pv = mlflow.genai.load_prompt(ag.prompt, version=versao)
    problemas = validar(pv, ag)
    if problemas:
        print(f"RECUSADO: {ag.prompt} v{versao} quebra o contrato:")
        for p in problemas:
            print("  -", p)
        return False
    for alias in (ag.fallback, ag.producao):
        mlflow.genai.set_prompt_alias(ag.prompt, alias=alias, version=versao)
    print(f"PROMOVIDO: {ag.prompt} v{versao} -> @{ag.producao} e @{ag.fallback}")
    return True


if __name__ == "__main__":
    sys.exit(0 if promover(carregar(sys.argv[1]), int(sys.argv[2])) else 1)
