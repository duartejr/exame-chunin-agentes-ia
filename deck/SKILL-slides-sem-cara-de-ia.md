---
name: slides-sem-cara-de-ia
description: Regras de design e de texto para slides que não parecem feitos por IA. Use ao criar, revisar ou redesenhar qualquer slide ou deck (Slides artifact, HTML, pptx, Google Slides), principalmente quando o usuário reclamar de "cara de Claude/IA", caixas com borda, cards, frases de impacto, ou pedir algo "mais criativo" ou "mais didático".
---

# Slides sem cara de IA

O "visual de IA" é o que sobra quando o modelo preenche com o padrão dele tudo o que ninguém
decidiu. A correção é decidir de propósito: o conteúdo escolhe a forma, não o contrário.

## Sinais de IA a evitar (checar antes de publicar)

- **Caixas e cards por padrão**: grade de 2 ou 3 caixas arredondadas, cada uma com rótulo em
  caixa-alta espaçada + texto. É a impressão digital mais forte.
- **Barra colorida decorativa**: faixa no topo do slide ou borda lateral em cada bloco de texto.
- **Fundo creme liso** com destaque laranja/terracota sem motivo temático.
- **Mesma estrutura em todo slide** (título + linha de cards + frase final em destaque).
- **Frase de impacto** no título ou no rodapé ("X não é Y, é Z", "O placar diz quem errou. O trace
  diz por quê."). Título deve dizer o que o slide mostra, em termos técnicos, e ligar com o
  slide anterior.
- **Ícones sem significado**, sombras em tudo, foto de banco genérica.
- **Decoração que muda de slide para slide** (estilo de ícone, tom de imagem, fundos).
- **Texto meta** no slide ("print real", "local", "pelo endpoint X"): detalhe de bastidor vai para
  as notas do apresentador.

## O que fazer no lugar

1. **Perguntar o que o conteúdo tem de único** e desenhar isso. Ex.: "o que o agente disse ×
   o que o trace registra" virou uma prova corrigida; uma sequência vira quadros de mangá;
   uma ausência vira um ponto tracejado vazio numa linha do tempo.
2. **Metáfora do tema no próprio suporte**, não como enfeite: folha pautada com margem vermelha,
   pergaminho, painel de mangá, carimbo, monitor, quadro de avisos.
3. **Anotação em vez de caixa**: sublinhado ondulado, círculo à mão, seta, nota na margem em fonte
   manuscrita (Caveat), nota/carimbo rotacionado alguns graus. Explicação colada à evidência.
4. **Tipografia como estrutura**: número gigante sangrando a borda, contraste de tamanho,
   fonte de máquina de escrever (Special Elite) para "o que foi dito", manuscrita para "a correção".
5. **Uma linha divide melhor que uma caixa**: colunas separadas por um fio, espaço em branco,
   alinhamento em grid invisível.
6. **Imagem/print como protagonista**: recorte que mostra a evidência (ex.: árvore de spans +
   inputs/outputs da ferramenta), não a tela inteira encolhida.
7. **Variar a composição** ao longo do deck: full-bleed, coluna lateral, Z/F, assimetria. Manter
   consistentes só paleta, fontes e tratamento de imagem.
8. **Combinar layout e conteúdo**: comparação → colunas ou antes/depois; métrica → número grande;
   processo → sequência; narrativa → evitar grids que quebram o fluxo.

## Exemplos que funcionaram (deck Exame Chunin)

- **Prova corrigida**: resposta do agente em máquina de escrever + correção à caneta vermelha.
- **Página de mangá**: passos de uso como quadros com gutters diagonais, legenda numerada em
  caixa de narração colorida (cor de destaque, não branca), um quadro de close-up com retícula e
  um quadro grande com o resultado. Revelar um quadro por clique quando há muitos elementos.
- **No artefato Slides (claude.ai)**: `clip-path`, `filter: drop-shadow`, `max-width` em img e
  radial-gradient com tamanho são descartados. Quadros com corte = `<svg>` com `<polygon>`
  (fill branco + stroke preto; retícula = `<pattern>`), imagem pinada com width/height e
  `object-fit:contain`. Clique = `data-build-in="fade order N"` (sem `auto`) em filhos
  `position:absolute`. Conferir a versão web, não só a local.
- Ao regenerar um slide reaproveitando as notas, cortar só até `</aside>`: um `</section>`
  duplicado deixa o slide ilegível no editor ("This slide can't be shown"). Depois de publicar,
  abrir o slide na web.
- Muitos gráficos pequenos num slide = informação demais; preferir uma tabela bem desenhada.
- **Fundo temático pouco desfocado** (blur leve + véu escuro): o tema aparece sem competir.
- Não "achatar" em sequência de quadros iguais: tamanho de quadro conta a história
  (close-up pequeno → resultado grande).

## Anotações sobre prints

- Texto da anotação **colado ao ponto** do print que ele explica (seta curta "←" + frase), de
  preferência no espaço em branco do próprio print. Nada de coluna de notas separada.
- **Uma marca por ponto**: não repetir numeração (número no print + número na nota). Se a seta e o
  texto já ligam nota e evidência, dispensar números.
- Fonte manuscrita só para frases curtas em fundo claro (estilo prova corrigida); anotação de
  evidência técnica usa fonte legível (Public Sans bold na cor de destaque).
- Animação mínima: no máximo um build por slide, e nunca fazendo marca e texto aparecerem em
  momentos diferentes. Na dúvida, sem animação.
- Menos camadas: marca-texto **ou** círculo **ou** seta por ponto, não os três.

## Texto

- Pouco texto, didático: o que é, o número, onde errou, a causa. Sem slogan.
- Nomes técnicos reais (`acao_correta`, `@scorer`, `buscar_cliente`) em vez de apelidos.
- Storytelling com começo, meio e fim; cada título continua o anterior, sem repetir conteúdo
  para caber numa estrutura fixa.
- **Não antecipar** o que um slide seguinte vai revelar (ex.: não escrever "corrigido na v3" no
  slide da v2).
- **Afirmação precisa de evidência na tela**: se o slide diz o que o agente fez ou deixou de
  fazer, mostrar o print (trace, span, output) que prova isso, ao lado da afirmação.
- **Notas e anotações descrevem o fato**, não generalizam em frase de efeito ("o scorer lê o
  trace, não a resposta" é slogan; "o trace não tem encaminhar_humano" é fato).
- **Listas de mudanças rotulam o tipo** de cada item (tool, prompt, variável, modelo, código);
  nunca uma palavra vaga como "novidades".

## Processo

1. Ler o slide e listar os sinais acima que ele tem.
2. Propor 3–4 conceitos visuais diferentes (com um esboço curto de cada) e recomendar um.
3. Montar, renderizar e conferir em screenshot 1920×1080: nada cortado, nada sobreposto,
   texto legível.
