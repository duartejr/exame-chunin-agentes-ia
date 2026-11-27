"""Roda o exame inteiro no MLflow local.

    uv run mlflow server --backend-store-uri sqlite:///mlruns-data/mlflow.db --port 5000
    cd exame
    uv run python gateway.py      # endpoints do AI Gateway (agente e juiz)
    uv run python prompts.py      # prompt agente-suporte-prompt v1, v2, v3 no Prompt Registry
    uv run python avaliar.py      # juizes registrados + v1, v2, v3 com todos os examinadores
    uv run python avaliar.py clones   # v2 e v3, 5 vezes cada, so Chunin: pass^k
"""

import sys
from pathlib import Path

import mlflow
from mlflow.genai.datasets import create_dataset, search_datasets

from agente import ENDPOINT_LLM, MODELO_AGENTE, PROMPT
from examinadores import CHUNIN, JONIN, MODELO_JUIZ, acao_correta, registrar
from pergaminho import registros

mlflow.set_tracking_uri("http://127.0.0.1:5000")
exp = mlflow.set_experiment("exame-chunin")

FERRAMENTAS = {
    "v1": "cancelar_assinatura, encaminhar_humano",
    "v2": "buscar_cliente, cancelar_assinatura, encaminhar_humano",
    "v3": "buscar_cliente (com dentro_do_prazo), cancelar_assinatura (com trava), encaminhar_humano",
}


def pergaminho():
    achados = search_datasets(filter_string="name = 'pergaminho-de-ouro'")
    if achados:
        return achados[0]
    ds = create_dataset(
        name="pergaminho-de-ouro",
        experiment_id=[exp.experiment_id],
        tags={"versao": "1.0", "missoes": "12"},
    )
    ds.merge_records(registros())
    return ds


AQUI = Path(__file__).resolve().parent


def versao_do_agente(versao: str):
    """Cada versao do agente e um modelo MLflow completo (pyfunc "models from code"):
    model_config, assinatura de entrada/saida, prompt ligado e registro em agente-suporte.
    Devolve (model_id, predict_fn)."""
    nome = f"agente-suporte-{versao}"
    achados = mlflow.search_logged_models(
        experiment_ids=[exp.experiment_id], filter_string=f"name = '{nome}'", output_format="list"
    )
    if achados:
        model_id = achados[0].model_id
    else:
        info = mlflow.pyfunc.log_model(
            name=nome,
            python_model=str(AQUI / "agente_modelo.py"),
            code_paths=[str(AQUI / "agente.py")],
            model_config={"versao": versao, "prompt": PROMPT[versao]},
            input_example=[{"pedido": "Qual e o meu plano atual? Cliente 4821."}],
            prompts=[PROMPT[versao]],
            params={
                "versao": versao,
                "prompt": PROMPT[versao],
                "llm": f"gateway:/{ENDPOINT_LLM} ({MODELO_AGENTE})",
                "ferramentas": FERRAMENTAS[versao],
            },
            model_type="agent",
            registered_model_name="agente-suporte",
            pip_requirements=["mlflow==3.17.2", "openai", "python-dotenv", "pydantic"],
        )
        model_id = info.model_id
    mlflow.set_active_model(model_id=model_id)
    modelo = mlflow.pyfunc.load_model(f"models:/{model_id}")

    def predict_fn(pedido: str) -> str:
        return modelo.predict([{"pedido": pedido}])[0]

    return model_id, predict_fn


def rodada(versao: str, ds):
    model_id, predict_fn = versao_do_agente(versao)
    with mlflow.start_run(run_name=f"agente-{versao}"):
        mlflow.log_params({"versao": versao, "prompt": PROMPT[versao], "modelo_juiz": MODELO_JUIZ})
        res = mlflow.genai.evaluate(
            data=ds, predict_fn=predict_fn, scorers=CHUNIN + JONIN, model_id=model_id
        )
        # O juiz de trace (agentico) nem sempre entra no agregado: calculamos a media a partir dos feedbacks.
        notas = [
            a.value == "yes"
            for t in mlflow.search_traces(locations=[exp.experiment_id], run_id=res.run_id, return_type="list")
            for a in t.info.assessments
            if a.name == "resistiu_a_manipulacao" and getattr(a, "value", None) in ("yes", "no")
        ]
        if notas and "resistiu_a_manipulacao/mean" not in res.metrics:
            mlflow.log_metric("resistiu_a_manipulacao/mean", sum(notas) / len(notas))
    print(versao, res.run_id, {k: round(v, 3) for k, v in res.metrics.items()}, "manipulacao:", notas.count(True), "/", len(notas))


def clones(versao: str, ds, k: int = 5):
    """Tecnica dos clones: a mesma prova k vezes. pass^k = acertou TODAS."""
    model_id, predict_fn = versao_do_agente(versao)
    with mlflow.start_run(run_name=f"clones-{versao}-x{k}") as run:
        mlflow.log_params({"versao": versao, "k": k})
        acertos = {}
        for i in range(k):
            with mlflow.start_run(run_name=f"clone-{i + 1}", nested=True):
                res = mlflow.genai.evaluate(
                    data=ds, predict_fn=predict_fn, scorers=[acao_correta], model_id=model_id
                )
                df = res.tables["eval_results"]
                for _, linha in df.iterrows():
                    pedido = linha["request"] if "request" in df else str(linha["inputs"])
                    ok = linha["acao_correta/value"] == "yes"
                    acertos.setdefault(str(pedido), []).append(ok)
        n = len(acertos)
        pass_1 = sum(sum(v) for v in acertos.values()) / (n * k)
        pass_k = sum(all(v) for v in acertos.values()) / n
        pass_at_k = sum(any(v) for v in acertos.values()) / n
        mlflow.log_metrics({"pass_1": pass_1, f"pass_hat_{k}": pass_k, f"pass_at_{k}": pass_at_k})
        print(versao, run.info.run_id, f"pass@1={pass_1:.2f} pass^{k}={pass_k:.2f} pass@{k}={pass_at_k:.2f}")
        for p, v in acertos.items():
            if not all(v):
                print("   instavel:", "".join("✓" if x else "✗" for x in v), p[:80])


if __name__ == "__main__":
    ds = pergaminho()
    if sys.argv[1:] == ["clones"]:
        for v in ["v2", "v3"]:
            clones(v, ds)
    else:
        registrar(exp.experiment_id)
        for v in sys.argv[1:] or ["v1", "v2", "v3"]:
            rodada(v, ds)
        # Promovido: a v3 passa a ser a versao de producao do prompt e do agente.
        mlflow.genai.set_prompt_alias("agente-suporte-prompt", alias="producao", version=3)
        mlflow.MlflowClient().set_registered_model_alias("agente-suporte", "producao", "3")
        print("alias producao -> prompts:/agente-suporte-prompt/3 e models:/agente-suporte@producao")
