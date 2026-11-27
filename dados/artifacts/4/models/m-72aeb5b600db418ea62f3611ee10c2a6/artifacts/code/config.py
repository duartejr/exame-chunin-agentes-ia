"""Le o config.yaml e monta o template de chat a partir dos .md."""

from pathlib import Path

import yaml

AQUI = Path(__file__).resolve().parent
CONFIG = yaml.safe_load((AQUI / "config.yaml").read_text(encoding="utf-8"))

PROMPT = CONFIG["prompt"]["nome"]
ALIAS_PRODUCAO = CONFIG["aliases"]["producao"]
ALIAS_FALLBACK = CONFIG["aliases"]["fallback"]


def template_dos_arquivos() -> list[dict[str, str]]:
    """Uma mensagem por .md, na ordem do config (system, depois user)."""
    return [
        {"role": papel, "content": (AQUI / caminho).read_text(encoding="utf-8").strip()}
        for papel, caminho in CONFIG["prompt"]["arquivos"].items()
    ]
