# Exame Chunin para agentes de IA

Material da apresentação **"Como saber se seu agente está pronto para produção"**: um agente de suporte
real, três versões e uma avaliação completa no MLflow (traces, juízes, datasets, prompts e agentes
versionados, clones pass@k/pass^k e fila de review).

Este repositório traz **os resultados já gerados** (banco do MLflow + artefatos) e o **deck**, para você
abrir tudo em outra máquina sem rodar nada contra um LLM.

## Abrir os resultados (sem chave de API)

Requisitos: [uv](https://docs.astral.sh/uv/) e Python 3.12.

```bash
git clone <url-deste-repo> && cd <pasta>
./abrir.sh            # prepara os dados na 1ª vez e sobe o MLflow em http://127.0.0.1:5000
```

Em outro terminal, o deck local (slides + notas do apresentador):

```bash
./abrir.sh deck       # regenera deck/local/index.html; abra-o no navegador
```

No deck: setas/espaço/clique avançam, **N** mostra as notas, **F** tela cheia, **R** reinicia a animação
do slide atual. As animações rodam aqui no visualizador local: nos slides marcados como automáticos
(12, 13, 14, 17) os elementos entram sozinhos; nos demais (por exemplo 10 e 11) cada clique revela um
passo; no slide final as shurikens são lançadas ao entrar. O modo Present do Google/Claude Slides não as
executa, então use este visualizador para apresentar. Os links dos slides abrem
runs, traces, prompts, modelos e a fila de review no MLflow local (`127.0.0.1:5000`), por isso mantenha
o servidor rodando.

O que há no MLflow (experimento `exame-chunin`): prompts `agente-suporte-prompt` v1–v3 e os dos agentes do
guardião, agentes registrados (`agente-suporte` v1–v3, `agente-triagem`, `agente-boas-vindas`), dataset
`pergaminho-de-ouro`, juízes (scorers de código e LLM-as-a-judge), runs de avaliação, runs de clones
(`clones-v2-x5`, `clones-v3-x5`) e a fila `calibracao-jonin` na aba Review.

## O que NÃO está aqui

- **AI Gateway e chaves**: endpoints, segredos e webhooks foram removidos do banco publicado. Os traces
  e resultados continuam navegáveis, mas o **Playground e as chamadas ao LLM não funcionam** neste clone.
- Para **reexecutar** o exame, crie um endpoint próprio: `cp .env.example .env`, preencha
  `OPENROUTER_API_KEY` e rode `uv run python exame/gateway.py`. Novas execuções gravam novos traces; os
  IDs usados nos links do deck são os dos dados publicados.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `dados/` | Banco SQLite e artefatos do MLflow (caminhos trocados por `@@RAIZ@@`; `preparar.py` os ajusta) |
| `deck/` | Slides (`project/`), visualizador local (`montar_local.py`, `local/`) e embeds animados (`embeds/`) |
| `exame/` | Agente, prompts, pergaminho (dataset), examinadores, avaliação, clones e revisão |
| `guardiao/` | Proteção de prompts com variáveis obrigatórias e saída estruturada (YAML + `.md`) |
| `imagens/` | Prints do MLflow e imagens usadas no deck |

## Créditos e direitos

Imagens e personagens de **Naruto** pertencem a Masashi Kishimoto / Shueisha / TV Tokyo, usados aqui
apenas de forma ilustrativa em contexto de aula. A fonte *Ninja Naruto* é uma fonte de fã distribuída em
dafont.com; confira a licença dela antes de reutilizar. As demais imagens (fundo de casca, shurikens,
QR code) são geradas por código neste repositório.
