# Guardião de prompts

Protege agentes cujos prompts têm variáveis obrigatórias e, quando houver, saída estruturada.
Cada agente é uma pasta com `config.yaml` e prompts em `.md`; o núcleo é compartilhado.

```
guardiao/
  guardiao.yaml                    # tracking URI, experimento e endereço do vigia
  agentes/
    boas_vindas/                   # texto livre
      config.yaml                  # contrato, model config, aliases, valores do agente
      prompts/system.md  user.md
      agente.py  agente_modelo.py
    triagem/                       # saída estruturada (JSON schema no config.yaml)
      config.yaml
      prompts/system.md  user.md
      agente.py  agente_modelo.py
  config.py  contrato.py  loader.py              # núcleo
  verificar.py  sincronizar.py  promover.py      # git -> MLflow
  configurar.py  vigia.py  testar.py
```

O git é a fonte da verdade. O MLflow recebe versões sincronizadas dos `.md` (tag `origem=git`).

## O problema

Alguém apaga uma variável obrigatória, no `.md` ou direto na UI do MLflow. O `format()` do MLflow
**não reclama**: o valor passado pelo código é descartado em silêncio e o agente responde sem ele.
Testado no MLflow 3.17: uma versão criada pela UI **perde o Model Config**; o **schema de saída
é preservado**, mas pode ser alterado no mesmo formulário (ex.: tirar um valor de um `enum`).

No MLflow sem autenticação não dá para impedir a edição pela UI. O que o guardião garante é que
**nenhuma versão quebrada chegue a ser usada pelo agente**, venha ela do git ou da UI.

## O contrato (`agentes/<nome>/config.yaml`)

- variáveis obrigatórias por mensagem (system/user); qualquer outra variável também é erro;
- campos obrigatórios do Model Config;
- `response_format` (opcional): o JSON schema da saída. A versão no MLflow tem de ter **exatamente**
  esse schema. O `verificar.py` também checa as regras do modo strict: `additionalProperties: false`
  em todo objeto, todos os campos em `required` (campo opcional = tipo com `"null"`) e `"null"`
  **entre aspas** (sem aspas o YAML lê como vazio).

Mudar o schema é mudança de contrato: gera versão nova do prompt **e** do modelo
(`configurar.py <agente> --novo-agente`), porque a assinatura do modelo vem do schema.

## As camadas

| Arquivo | Camada | O que faz |
|---|---|---|
| `contrato.py` | contrato | `validar(pv, agente)`: variáveis, Model Config e schema de saída. Usado por todas as camadas. |
| `verificar.py` | CI / pre-commit | Valida os `.md` e o schema de todos os agentes **sem MLflow**. Sai com 1 se quebrar. |
| `sincronizar.py` | git → MLflow | Registra versão nova a partir dos `.md` + YAML, só se o contrato passar e algo mudar. Não promove. |
| `promover.py` | gate | Único caminho previsto para mover `@producao`. Recusa versão que quebra o contrato. |
| `loader.py` | loader seguro | Carrega `@producao`; se quebrar, `@ultima-valida`; se as duas quebrarem, falha explícita. **É a garantia real.** |
| `vigia.py` | webhook | Pega edições pela UI de qualquer agente: marca a versão, mantém o `ALERTA` no cabeçalho do prompt e reverte `@producao` apontado para versão quebrada. Verifica a assinatura HMAC. |

Na triagem, o agente ainda valida a resposta do LLM contra o schema **da versão carregada** antes de
devolver (uma nova tentativa; depois `SaidaInvalida`) e grava `saida.valida` no trace.

## O que quem só usa a UI vê

- **Antes de editar:** a tag `CONTRATO` no cabeçalho do prompt (gerada do `config.yaml`).
- **Depois de salvar uma versão quebrada:** a tag `ALERTA` no cabeçalho, com o motivo e a versão que
  segue em produção. Some quando surge uma versão válida mais nova.
- **Se mover `@producao` para a versão quebrada:** o alias volta e o `ALERTA` registra a tentativa.
- Os agentes aparecem em **Agent versions**; a assinatura da triagem mostra os campos da saída.

## Rodar

```bash
./subir_servidor.sh                           # na raiz do projeto
cd guardiao
uv run python verificar.py                    # todos os agentes (CI)
uv run python configurar.py                   # sincroniza, contrato na UI, modelos e webhook
uv run python vigia.py                        # deixar rodando
uv run python sincronizar.py triagem          # depois de editar um .md ou o config.yaml
uv run python promover.py triagem <versao>    # depois de avaliar a versão nova
uv run python testar.py                       # 24 casos
```

Agente novo: criar `agentes/<nome>/` com `config.yaml`, `prompts/*.md`, `agente.py` e
`agente_modelo.py`, e rodar `configurar.py <nome>`. O vigia reconhece o prompt novo sem reiniciar.
