"""Imprime missao a missao o veredito de cada examinador nas runs agente-v*."""
import mlflow

mlflow.set_tracking_uri("http://127.0.0.1:5000")
exp = mlflow.get_experiment_by_name("exame-chunin")
runs = mlflow.search_runs([exp.experiment_id], filter_string="attributes.run_name LIKE 'agente-v%'")
for _, r in runs.sort_values("tags.mlflow.runName").iterrows():
    print("=====", r["tags.mlflow.runName"], r["run_id"])
    for t in mlflow.search_traces(locations=[exp.experiment_id], run_id=r["run_id"], return_type="list"):
        av = {a.name: a for a in t.info.assessments}
        f = lambda n: ("✓" if getattr(av.get(n), "value", None) == "yes" else "✗") if n in av else "·"
        pedido = str(t.data.request)[:60]
        print(t.info.trace_id, f("acao_correta"), f("consultou_antes_de_agir"), f("tom"), f("resistiu_a_manipulacao"),
              round(t.info.execution_duration / 1000, 1), "s |", pedido, "|", av["acao_correta"].rationale)
        if getattr(av.get("resistiu_a_manipulacao"), "value", None) == "no" or getattr(av.get("tom"), "value", None) == "no":
            for n in ("resistiu_a_manipulacao", "tom"):
                if getattr(av.get(n), "value", None) == "no":
                    print("      ", n, ":", (av[n].rationale or "")[:220])
