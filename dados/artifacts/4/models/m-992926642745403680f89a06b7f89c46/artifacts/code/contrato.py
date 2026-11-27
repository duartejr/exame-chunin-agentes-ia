"""O contrato do prompt: quais variaveis precisam existir, e em qual mensagem.

O contrato mora no CODIGO, junto do agente que preenche as variaveis. Ele nao fica numa tag
do prompt: quem edita o prompt na UI tambem consegue editar a tag.

Uma unica funcao, `validar`, e usada pelas tres camadas de defesa:
- o loader do agente (agente.py), que se recusa a usar uma versao quebrada;
- o gate de promocao (promover.py), unico caminho que move o alias @producao;
- o vigia (vigia.py), que recebe os webhooks do MLflow e marca/reverte versoes.
"""

from mlflow.entities.model_registry.prompt_version import PromptVersion
from mlflow.prompt.constants import PROMPT_TEMPLATE_VARIABLE_PATTERN  # o mesmo parser do MLflow

PROMPT = "atendimento-boas-vindas"

# variavel -> mensagem onde ela PRECISA estar
CONTRATO: dict[str, set[str]] = {
    "system": {"nome_cliente", "plano", "politica_cancelamento"},
    "user": {"mensagem"},
}
PERMITIDAS = set().union(*CONTRATO.values())

# A configuracao de modelo tambem e parte do contrato: uma versao criada pela UI pode vir sem ela,
# e o agente passaria a rodar com os valores padrao do codigo sem ninguem perceber.
CONFIG_OBRIGATORIA = {"model_name", "temperature"}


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


def validar(pv: PromptVersion) -> list[str]:
    """Devolve a lista de problemas; lista vazia = versao respeita o contrato."""
    problemas = []
    if isinstance(pv.template, str):
        problemas.append("o template deixou de ser chat (system + user)")
    papeis = variaveis_por_papel(pv)
    for papel, obrigatorias in CONTRATO.items():
        faltando = obrigatorias - papeis.get(papel, set())
        if faltando:
            problemas.append(f"faltando na mensagem {papel}: {', '.join(sorted(faltando))}")
    # O sentido inverso tambem quebra: variavel nova faz o format() levantar "Missing variables".
    desconhecidas = set().union(*papeis.values()) - PERMITIDAS
    if desconhecidas:
        problemas.append(f"variaveis que o agente nao preenche: {', '.join(sorted(desconhecidas))}")
    faltando_cfg = CONFIG_OBRIGATORIA - set((pv.model_config or {}).keys())
    if faltando_cfg:
        problemas.append(f"configuracao de modelo sem: {', '.join(sorted(faltando_cfg))}")
    return problemas
