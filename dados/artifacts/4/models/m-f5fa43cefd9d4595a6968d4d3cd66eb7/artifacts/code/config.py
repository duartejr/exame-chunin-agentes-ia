"""Configuracao do guardiao: uma pasta por agente em agentes/<nome>/ com config.yaml e prompts/*.md.

    from config import carregar, todos, GLOBAL
    ag = carregar("triagem")
"""

from dataclasses import dataclass, field
from pathlib import Path

import yaml

AQUI = Path(__file__).resolve().parent
AGENTES = AQUI / "agentes"
GLOBAL = yaml.safe_load((AQUI / "guardiao.yaml").read_text(encoding="utf-8")) if (AQUI / "guardiao.yaml").exists() else {}


@dataclass
class Agente:
    nome: str
    pasta: Path
    dados: dict = field(repr=False)

    @property
    def prompt(self) -> str:
        return self.dados["prompt"]["nome"]

    @property
    def contrato(self) -> dict[str, set[str]]:
        return {papel: set(v) for papel, v in self.dados["prompt"]["contrato"].items()}

    @property
    def model_config(self) -> dict:
        return self.dados["prompt"]["model_config"]

    @property
    def model_config_obrigatoria(self) -> set[str]:
        return set(self.dados["prompt"].get("model_config_obrigatoria", []))

    @property
    def response_format(self) -> dict | None:
        """JSON schema da saida estruturada; None para agente de texto livre."""
        return self.dados["prompt"].get("response_format")

    @property
    def producao(self) -> str:
        return self.dados["aliases"]["producao"]

    @property
    def fallback(self) -> str:
        return self.dados["aliases"]["fallback"]

    @property
    def extra(self) -> dict:
        """Bloco `agente:` do yaml (modelo registrado, exemplo e valores do proprio agente)."""
        return self.dados["agente"]

    def arquivos(self) -> list[Path]:
        return [self.pasta / c for c in self.dados["prompt"]["arquivos"].values()]

    def template_dos_arquivos(self) -> list[dict[str, str]]:
        """Uma mensagem por .md, na ordem do yaml (system, depois user)."""
        return [
            {"role": papel, "content": (self.pasta / caminho).read_text(encoding="utf-8").strip()}
            for papel, caminho in self.dados["prompt"]["arquivos"].items()
        ]


def de_arquivo(caminho: str | Path) -> Agente:
    caminho = Path(caminho).resolve()
    return Agente(nome=caminho.parent.name, pasta=caminho.parent, dados=yaml.safe_load(caminho.read_text(encoding="utf-8")))


def carregar(nome: str) -> Agente:
    return de_arquivo(AGENTES / nome / "config.yaml")


def todos() -> list[Agente]:
    return [de_arquivo(p / "config.yaml") for p in sorted(AGENTES.iterdir()) if (p / "config.yaml").exists()]


def por_prompt() -> dict[str, Agente]:
    return {ag.prompt: ag for ag in todos()}
