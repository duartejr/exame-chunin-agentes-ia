"""Prepara os agentes a partir de agentes/<nome>/config.yaml e dos .md.

    uv run python configurar.py                       # todos os agentes
    uv run python configurar.py triagem               # um agente
    uv run python configurar.py triagem --novo-agente # registra uma versao nova do modelo

Para cada agente:
1. sincroniza o prompt dos .md (sincronizar.py) e, se nao houver producao, promove;
2. liga o prompt ao experimento e escreve o CONTRATO no cabecalho do prompt (para quem edita pela UI);
3. registra o agente como modelo MLflow (Agent versions + Model Registry), com o config.yaml como
   artefato e, se a saida for estruturada, a assinatura de saida gerada do JSON schema.
Por fim, cria (uma vez) o webhook do vigia.
"""

import secrets
import sys

import mlflow
from mlflow.models.signature import ModelSignature
from mlflow.types.schema import ColSpec, Schema

from config import AQUI, GLOBAL, Agente, carregar, todos
from promover import promover
from sincronizar import sincronizar

mlflow.set_tracking_uri(GLOBAL["tracking_uri"])
client = mlflow.MlflowClient()
NUCLEO = ["config.py", "contrato.py", "loader.py"]
TIPOS = {"string": "string", "integer": "long", "number": "double", "boolean": "boolean"}


def texto_contrato(ag: Agente) -> str:
    partes = [f"{papel.capitalize()}: " + " ".join("{{" + v + "}}" for v in sorted(vs)) for papel, vs in ag.contrato.items()]
    partes.append("preencher Model Config")
    if ag.response_format:
        partes.append(f"saida = schema do config.yaml ({', '.join(ag.response_format['properties'])})")
    return " | ".join(partes) + ". Fora disso a versao e bloqueada."


def assinatura(ag: Agente) -> ModelSignature | None:
    """Entrada a partir do exemplo do yaml; saida a partir do JSON schema (um campo por propriedade)."""
    if not ag.response_format:
        return None  # texto livre: a assinatura vem das anotacoes de tipo do predict
    entrada = Schema([ColSpec("string", k) for k in ag.extra["exemplo"][0]])
    saida = []
    for nome, prop in ag.response_format["properties"].items():
        tipos = prop["type"] if isinstance(prop["type"], list) else [prop["type"]]
        principal = next(t for t in tipos if t != "null")
        saida.append(ColSpec(TIPOS[principal], nome, required="null" not in tipos))
    return ModelSignature(inputs=entrada, outputs=Schema(saida))


def configurar(ag: Agente, novo_agente: bool):
    # 1. prompt a partir dos .md
    versao = sincronizar(ag)
    try:
        client.get_prompt_version_by_alias(ag.prompt, ag.producao)
    except Exception:
        if versao:
            promover(ag, versao)

    # 2. experimento + contrato visivel na UI
    exp = mlflow.set_experiment(GLOBAL["experimento"])
    atuais = [i for i in client.get_prompt(ag.prompt).tags.get("_mlflow_experiment_ids", "").split(",") if i]
    if exp.experiment_id not in atuais:  # mesmo formato que o MLflow usa: ",id1,id2,"
        client.set_prompt_tag(ag.prompt, "_mlflow_experiment_ids", "," + ",".join(atuais + [exp.experiment_id]) + ",")
    client.set_prompt_tag(ag.prompt, "CONTRATO", texto_contrato(ag))

    # 3. agente como modelo MLflow
    nome_modelo = ag.extra["modelo_registrado"]
    existe = [  # so conta registro completo: uma tentativa que falhou deixa um modelo FAILED
        m for m in mlflow.search_logged_models(
            experiment_ids=[exp.experiment_id], filter_string=f"name = '{nome_modelo}'", output_format="list"
        ) if str(m.status).endswith("READY")
    ]
    if novo_agente or not existe:
        # o MLflow importa o agente_modelo.py neste processo ao registrar: a pasta do agente precisa
        # estar no path, e o modulo `agente` de outro agente nao pode ficar em cache
        sys.path.insert(0, str(ag.pasta))
        sys.modules.pop("agente", None)
        info = mlflow.pyfunc.log_model(
            name=nome_modelo,
            python_model=str(ag.pasta / "agente_modelo.py"),
            code_paths=[str(AQUI / f) for f in NUCLEO] + [str(ag.pasta / "agente.py")],
            artifacts={"config": str(ag.pasta / "config.yaml")},
            input_example=ag.extra["exemplo"],
            signature=assinatura(ag),
            prompts=[f"prompts:/{ag.prompt}@{ag.producao}"],
            params={
                "prompt": f"prompts:/{ag.prompt}@{ag.producao} (validado pelo contrato)",
                "fallback": f"prompts:/{ag.prompt}@{ag.fallback}",
                "contrato": f"agentes/{ag.nome}/config.yaml",
                "saida": "JSON schema (strict)" if ag.response_format else "texto livre",
                "llm": f"gateway:/{ag.model_config['model_name']}",
            },
            model_type="agent",
            registered_model_name=nome_modelo,
            pip_requirements=["mlflow==3.17.2", "openai", "pydantic", "pyyaml", "jsonschema"],
        )
        sys.path.remove(str(ag.pasta))
        client.set_registered_model_alias(nome_modelo, ag.producao, info.registered_model_version)
        print(f"[{ag.nome}] agente registrado: {info.model_id} versao {info.registered_model_version}")


def webhook():
    segredo_arq = AQUI / ".vigia_secret"
    if not segredo_arq.exists():
        segredo_arq.write_text(secrets.token_urlsafe(32))
    if not any(w.name == "vigia-contrato" for w in client.list_webhooks()):
        v = GLOBAL["vigia"]
        w = client.create_webhook(
            name="vigia-contrato",
            url=f"http://{v['host']}:{v['porta']}/",
            events=["prompt_version.created", "prompt_alias.created"],
            description="Valida o contrato dos prompts dos agentes do guardiao",
            secret=segredo_arq.read_text().strip(),
        )
        print("webhook criado:", w.webhook_id)


if __name__ == "__main__":
    nomes = [a for a in sys.argv[1:] if not a.startswith("--")]
    for ag in ([carregar(n) for n in nomes] or todos()):
        configurar(ag, novo_agente="--novo-agente" in sys.argv)
    webhook()
