"""O contrato de um prompt: variaveis obrigatorias por mensagem, Model Config e saida estruturada.

O contrato mora no REPOSITORIO (agentes/<nome>/config.yaml, revisado em PR). Ele nao fica numa tag
do prompt: quem edita o prompt na UI tambem edita a tag.

Uma unica funcao, `validar(pv, ag)`, e usada por todas as camadas: verificar (CI), sincronizar,
promover (gate), o loader do agente e o vigia.
"""

import json

from jsonschema import Draft202012Validator
from mlflow.entities.model_registry.prompt_version import PromptVersion
from mlflow.prompt.constants import PROMPT_TEMPLATE_VARIABLE_PATTERN  # o mesmo parser do MLflow

from config import Agente


class ContratoQuebrado(Exception):
    pass


def variaveis_por_papel(pv: PromptVersion) -> dict[str, set[str]]:
    if isinstance(pv.template, str):
        return {"texto": set(PROMPT_TEMPLATE_VARIABLE_PATTERN.findall(pv.template))}
    papeis: dict[str, set[str]] = {}
    for msg in pv.template:
        conteudo = msg.get("content") or ""
        if not isinstance(conteudo, str):  # conteudo multimodal: serializa para achar as variaveis
            conteudo = str(conteudo)
        papeis.setdefault(msg.get("role", "?"), set()).update(PROMPT_TEMPLATE_VARIABLE_PATTERN.findall(conteudo))
    return papeis


def _normalizado(schema) -> str:
    return json.dumps(schema, sort_keys=True, ensure_ascii=False)


def validar(pv: PromptVersion, ag: Agente) -> list[str]:
    """Devolve a lista de problemas; lista vazia = versao respeita o contrato.
    Mensagens curtas de proposito: elas aparecem em chips da UI do MLflow, que cortam texto longo."""
    problemas = []
    if isinstance(pv.template, str):
        problemas.append("deixou de ser chat")
    papeis = variaveis_por_papel(pv)
    for papel, obrigatorias in ag.contrato.items():
        faltando = obrigatorias - papeis.get(papel, set())
        if faltando:
            problemas.append(f"falta {' '.join('{{' + v + '}}' for v in sorted(faltando))} no {papel}")
    # O sentido inverso tambem quebra: variavel nova faz o format() levantar "Missing variables".
    desconhecidas = set().union(*papeis.values()) - set().union(*ag.contrato.values())
    if desconhecidas:
        problemas.append(f"variavel nova {' '.join('{{' + v + '}}' for v in sorted(desconhecidas))}")
    faltando_cfg = ag.model_config_obrigatoria - set((pv.model_config or {}).keys())
    if faltando_cfg:
        problemas.append("sem Model Config" if faltando_cfg == ag.model_config_obrigatoria
                         else f"Model Config sem {', '.join(sorted(faltando_cfg))}")
    # Saida estruturada: o schema da versao tem de ser IGUAL ao do yaml (trocar um enum tambem quebra).
    if ag.response_format is not None:
        if not pv.response_format:
            problemas.append("sem schema de saida")
        elif _normalizado(pv.response_format) != _normalizado(ag.response_format):
            problemas.append("schema de saida diferente do config.yaml")
    elif pv.response_format:
        problemas.append("schema de saida inesperado")
    return problemas


def checar_schema(schema: dict) -> list[str]:
    """O schema do yaml e um JSON Schema valido e cumpre as regras do modo strict da OpenAI?
    (Senao o erro so apareceria em producao, quando o Gateway recusasse a chamada.)"""
    problemas = []

    def nulls_sem_aspas(no, caminho):
        # Erro classico do YAML: `type: [string, null]` vira ["string", None]. Checado ANTES do
        # validador de JSON Schema, para a mensagem dizer a causa e nao so "schema invalido".
        if isinstance(no, dict):
            tipos = no.get("type")
            if isinstance(tipos, list) and None in tipos:
                problemas.append(f"{caminho}: tipo null sem aspas no yaml (use \"null\")")
            for k, v in no.get("properties", {}).items():
                nulls_sem_aspas(v, f"{caminho}.{k}")
            nulls_sem_aspas(no.get("items"), f"{caminho}[]")

    nulls_sem_aspas(schema, "saida")
    if problemas:
        return problemas
    try:
        Draft202012Validator.check_schema(schema)
    except Exception as e:
        return [f"JSON schema invalido: {str(e).splitlines()[0]}"]

    def andar(no, caminho):
        if not isinstance(no, dict):
            return
        tipos = no.get("type")
        tipos = tipos if isinstance(tipos, list) else [tipos]
        if "object" in tipos:
            props = no.get("properties", {})
            if no.get("additionalProperties") is not False:
                problemas.append(f"{caminho}: strict exige additionalProperties: false")
            fora = set(props) - set(no.get("required", []))
            if fora:
                problemas.append(f"{caminho}: strict exige todos os campos em required (faltam {', '.join(sorted(fora))})")
            for k, v in props.items():
                andar(v, f"{caminho}.{k}")
        if "array" in tipos:
            andar(no.get("items"), f"{caminho}[]")

    andar(schema, "saida")
    return problemas
