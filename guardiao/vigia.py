"""O vigia: recebe os webhooks do MLflow e reage a edicoes feitas por qualquer caminho (UI, API,
outro script), para TODOS os agentes de agentes/<nome>/config.yaml.

    uv run python vigia.py        # escuta no host/porta do guardiao.yaml

- prompt_version.created: valida a versao nova, grava as tags `contrato` (ok/quebrado) e
  `contrato_problemas` nela e atualiza o ALERTA no cabecalho do prompt.
- prompt_alias.created no alias de producao: se ele foi apontado para uma versao quebrada,
  volta para o alias de fallback (ou remove o alias, se nao houver versao valida).

Webhooks avisam DEPOIS do fato: nao impedem a edicao. Por isso o loader do agente valida de novo
antes de usar. Prompts que nao pertencem a nenhum agente sao ignorados.
"""

import base64
import hashlib
import hmac
import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import mlflow

from config import GLOBAL, Agente, por_prompt
from contrato import validar

mlflow.set_tracking_uri(GLOBAL["tracking_uri"])
SEGREDO = (Path(__file__).parent / ".vigia_secret").read_text().strip()
JANELA_S = 300  # rejeita entregas com timestamp velho (replay)
client = mlflow.MlflowClient()


def assinatura_valida(cabecalhos, corpo: str) -> bool:
    entrega, ts, assinatura = (cabecalhos.get(h, "") for h in (
        "X-MLflow-Delivery-Id", "X-MLflow-Timestamp", "X-MLflow-Signature"))
    if not (entrega and ts and assinatura) or abs(time.time() - int(ts)) > JANELA_S:
        return False
    esperado = hmac.new(SEGREDO.encode(), f"{entrega}.{ts}.{corpo}".encode(), hashlib.sha256).digest()
    return hmac.compare_digest(assinatura, "v1," + base64.b64encode(esperado).decode())


def registrar(msg: str):
    linha = f"{time.strftime('%H:%M:%S')}  {msg}"
    print(linha, flush=True)
    with open(Path(__file__).parent / "vigia.log", "a") as f:
        f.write(linha + "\n")


def atualizar_alerta(ag: Agente, nota: str = ""):
    """Mantem a tag ALERTA no CABECALHO do prompt: e o que quem so usa a UI ve ao abrir o prompt.
    Aparece enquanto existir versao quebrada mais nova que a ultima versao valida; some depois."""
    try:
        producao = client.get_prompt_version_by_alias(ag.prompt, ag.producao).version
    except Exception:
        producao = None
    versoes = list(client.search_prompt_versions(ag.prompt))
    ultima_boa = max((int(v.version) for v in versoes if not validar(v, ag)), default=0)
    pendentes = sorted(
        ((int(v.version), validar(v, ag)) for v in versoes if int(v.version) > ultima_boa and validar(v, ag)),
        reverse=True,
    )
    if pendentes:
        versao, problemas = pendentes[0]
        destino = f"producao segue na v{producao}" if producao else "SEM versao em producao"
        client.set_prompt_tag(ag.prompt, "ALERTA", f"v{versao} bloqueada: {'; '.join(problemas)} ({destino}).{nota}")
    elif "ALERTA" in client.get_prompt(ag.prompt).tags:
        client.delete_prompt_tag(ag.prompt, "ALERTA")


def checar_versao(ag: Agente, versao: str):
    pv = client.get_prompt_version(ag.prompt, versao)  # recarrega pela API: nao confia no payload
    problemas = validar(pv, ag)
    client.set_prompt_version_tag(ag.prompt, versao, "contrato", "quebrado" if problemas else "ok")
    client.set_prompt_version_tag(ag.prompt, versao, "contrato_problemas", "; ".join(problemas) or "-")
    registrar(f"[{ag.nome}] v{versao} criada -> contrato {'QUEBRADO: ' + '; '.join(problemas) if problemas else 'ok'}")
    atualizar_alerta(ag)


def checar_producao(ag: Agente, versao: str):
    if not validar(client.get_prompt_version(ag.prompt, versao), ag):
        registrar(f"[{ag.nome}] @{ag.producao} -> v{versao}: ok")
        atualizar_alerta(ag)  # producao voltou a uma versao valida: o alerta tem de refletir isso
        return
    try:
        boa = client.get_prompt_version_by_alias(ag.prompt, ag.fallback)
    except Exception:
        boa = None
    hora = time.strftime("%H:%M")
    if boa is not None and not validar(boa, ag):
        client.set_prompt_alias(ag.prompt, ag.producao, boa.version)  # gera novo evento, que cai no ramo ok
        registrar(f"[{ag.nome}] @{ag.producao} -> v{versao} QUEBRADA: revertido para v{boa.version} (@{ag.fallback})")
        atualizar_alerta(ag, f" Tentativa de mover @{ag.producao} para v{versao} revertida as {hora}.")
    else:
        client.delete_prompt_alias(ag.prompt, ag.producao)
        registrar(f"[{ag.nome}] @{ag.producao} -> v{versao} QUEBRADA e sem @{ag.fallback}: alias removido")
        atualizar_alerta(ag, f" @{ag.producao} removido as {hora}: nenhuma versao valida.")


class Vigia(BaseHTTPRequestHandler):
    def do_POST(self):
        corpo = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        if not assinatura_valida(self.headers, corpo):
            self.send_response(401)
            self.end_headers()
            registrar("entrega recusada: assinatura invalida ou expirada")
            return
        evento = json.loads(corpo)
        dados = evento.get("data", {})
        ag = por_prompt().get(dados.get("name"))  # relido a cada evento: agente novo nao exige restart
        if ag is not None:
            tipo = (evento.get("entity"), evento.get("action"))
            if tipo == ("prompt_version", "created"):
                checar_versao(ag, str(dados["version"]))
            elif tipo == ("prompt_alias", "created") and dados.get("alias") == ag.producao:
                checar_producao(ag, str(dados["version"]))
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    for ag in por_prompt().values():  # recalcula os alertas ao subir (pode ter havido edicao com o vigia fora)
        try:
            atualizar_alerta(ag)
        except Exception:
            pass  # prompt ainda nao registrado
    host, porta = GLOBAL["vigia"]["host"], GLOBAL["vigia"]["porta"]
    registrar(f"vigia escutando em http://{host}:{porta}/ ({', '.join(a.nome for a in por_prompt().values())})")
    HTTPServer((host, porta), Vigia).serve_forever()
