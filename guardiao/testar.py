"""Prova das camadas de defesa, por agente. Precisa do servidor (./subir_servidor.sh) e do vigia.

    cd guardiao && uv run python testar.py              # todos os agentes
    cd guardiao && uv run python testar.py triagem      # um agente
"""

import sys
import time

import mlflow
from mlflow.entities.model_registry.prompt_version import PromptVersion

from config import GLOBAL, Agente, carregar, todos
from contrato import ContratoQuebrado, checar_schema, validar
from loader import carregar_prompt
from promover import promover

mlflow.set_tracking_uri(GLOBAL["tracking_uri"])
client = mlflow.MlflowClient()


def caso(nome, cond):
    print(("PASSOU  " if cond else "FALHOU  ") + nome)
    return cond


def versao_de(ag: Agente, template=None, cfg="padrao", schema="padrao") -> PromptVersion:
    return PromptVersion(
        name="t", version=1,
        template=template if template is not None else ag.template_dos_arquivos(),
        model_config=ag.model_config if cfg == "padrao" else cfg,
        response_format=ag.response_format if schema == "padrao" else schema,
    )


def sem(ag: Agente, papel: str, variavel: str):
    """Template dos .md com uma variavel apagada de uma mensagem."""
    t = ag.template_dos_arquivos()
    return [{**m, "content": m["content"].replace("{{ " + variavel + " }}", "")} if m["role"] == papel else m for m in t]


def testes_de_contrato(ag: Agente) -> list[bool]:
    r = []
    papel, variavel = next((p, sorted(vs)[0]) for p, vs in ag.contrato.items() if p == "system")
    quebrada = versao_de(ag, template=sem(ag, papel, variavel))
    valores = {v: f"<{v}>" for vs in ag.contrato.values() for v in vs}
    r.append(caso(f"1. format() sem {{{{{variavel}}}}} nao reclama e o valor some",
                  f"<{variavel}>" not in str(quebrada.format(**valores))))
    r.append(caso("2a. contrato recusa variavel removida", bool(validar(quebrada, ag))))
    movida = [{**m, "content": m["content"] + " {{ " + variavel + " }}"} if m["role"] == "user" else m for m in sem(ag, papel, variavel)]
    r.append(caso("2b. contrato recusa variavel movida do system para o user", bool(validar(versao_de(ag, template=movida), ag))))
    r.append(caso("2c. contrato recusa versao sem Model Config", bool(validar(versao_de(ag, cfg=None), ag))))
    r.append(caso("2d. contrato aceita os .md do repositorio", not validar(versao_de(ag), ag)))
    nova = [{**m, "content": m["content"] + " {{ cupom }}"} if m["role"] == "system" else m for m in ag.template_dos_arquivos()]
    r.append(caso("3. contrato recusa variavel que o agente nao preenche", bool(validar(versao_de(ag, template=nova), ag))))
    if ag.response_format:
        r.append(caso("3s. contrato recusa versao sem schema de saida", bool(validar(versao_de(ag, schema=None), ag))))
        alterado = {**ag.response_format, "properties": {**ag.response_format["properties"]}}
        campo = next(k for k, v in alterado["properties"].items() if "enum" in v)
        alterado["properties"][campo] = {**alterado["properties"][campo], "enum": alterado["properties"][campo]["enum"][:-1]}
        r.append(caso(f"3t. contrato recusa schema com enum de '{campo}' alterado", bool(validar(versao_de(ag, schema=alterado), ag))))
        com_null = {**ag.response_format, "properties": {**ag.response_format["properties"], "x": {"type": ["string", None]}}}
        r.append(caso("3u. verificar recusa tipo null sem aspas no yaml", any("null" in p for p in checar_schema(com_null))))
        sem_req = {**ag.response_format, "required": ag.response_format["required"][:-1]}
        r.append(caso("3v. verificar recusa campo fora de required (modo strict)", bool(checar_schema(sem_req))))
    return r


def testes_no_servidor(ag: Agente) -> list[bool]:
    r = []
    quebradas = [int(v.version) for v in client.search_prompt_versions(ag.prompt) if validar(v, ag)]
    if not quebradas:
        print(f"(sem versao quebrada de {ag.prompt} no servidor: gate e vigia nao testados)")
        return r
    quebrada = max(quebradas)
    boa = int(client.get_prompt_version_by_alias(ag.prompt, ag.producao).version)
    r.append(caso(f"4. gate recusa promover v{quebrada}", promover(ag, quebrada) is False))
    client.set_prompt_alias(ag.prompt, ag.producao, quebrada)
    time.sleep(4)
    atual = client.get_prompt_version_by_alias(ag.prompt, ag.producao).version
    r.append(caso(f"5. vigia reverteu @{ag.producao} de v{quebrada} para v{atual}", str(atual) != str(quebrada)))
    client.set_prompt_alias(ag.prompt, ag.fallback, quebrada)  # sabotagem total das duas
    client.set_prompt_alias(ag.prompt, ag.producao, quebrada)
    try:
        carregar_prompt(ag, cache_ttl_seconds=0)
        r.append(caso("6. loader recusa quando nenhuma versao valida existe", False))
    except ContratoQuebrado:
        r.append(caso("6. loader recusa quando nenhuma versao valida existe (falha explicita)", True))
    finally:
        promover(ag, boa)  # restaura o cenario
    time.sleep(2)
    pv, alias = carregar_prompt(ag, cache_ttl_seconds=0)
    r.append(caso(f"7. loader em operacao normal usa v{pv.version} via @{alias}", alias == ag.producao and not validar(pv, ag)))
    return r


if __name__ == "__main__":
    total = []
    for ag in ([carregar(n) for n in sys.argv[1:]] or todos()):
        print(f"\n=== {ag.nome} ({ag.prompt})")
        total += testes_de_contrato(ag) + testes_no_servidor(ag)
    print(f"\n{sum(total)}/{len(total)} casos passaram")
