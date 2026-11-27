# Alocação de equipe em um estúdio de jogos: fluxo multi-commodity com pacote externo

Código do artigo **"Alocação de Equipe Interna e Freelancers em um Estúdio de Jogos: um Problema de Fluxo Multi-Commodity"**, desenvolvido na disciplina Tópicos de Otimização.

**Autores:** Vinícius de Oliveira Miranda e Igor Dias.

## O problema

Um estúdio toca vários jogos ao mesmo tempo. Todos passam pelas mesmas etapas (por exemplo, Planejamento e Pré-lançamento) e disputam a mesma equipe interna, que é barata, mas tem capacidade limitada. Para cada hora de projeto existem três opções:

1. **Equipe interna**, em cada etapa (capacidade compartilhada entre os jogos);
2. **Freelancer**, em cada etapa (mais caro, sem limite de capacidade);
3. **Pacote externo**: um estúdio terceirizado faz o jogo inteiro, nas duas etapas, a um preço próprio por hora. Essa hora não usa a equipe interna em nenhuma etapa.

O objetivo é minimizar o custo total. O problema é modelado como **fluxo multi-commodity** em uma rede em camadas: cada jogo é uma commodity e a capacidade dos arcos internos é compartilhada. A formulação completa está no artigo.

Com o pacote, as etapas deixam de ser independentes: mandar horas ao pacote economiza nas duas etapas ao mesmo tempo, então a decisão de uma etapa afeta o que compensa na outra. Por isso nenhuma regra por etapa é exata.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `modelo.py` | Núcleo: programa linear (HiGHS), regras simples de comparação (R0, R2 e R3) e gerador de cenários aleatórios. |
| `resolucao_solver.py` | Resolve a instância base (2 jogos, 2 etapas), com e sem o pacote. Mostra custo, fluxo, variáveis duais e o custo das regras simples. |
| `simulacao_exato_vs_heuristicas.py` | Compara a solução exata com as regras simples em cenários aleatórios. Gera `resultados_simulacao.csv` e `grafico_comparacao.png`. |
| `simulacao_complementar.py` | Experimento complementar (seção 5.3 do artigo): repete a comparação com uma faixa de preço do pacote mais ampla (80% a 150% do caminho todo por freelancer), inclui a regra R3 (com realocação) e confere a integralidade do ótimo. |
| `figura_rede.py` | Gera as figuras da rede e do fluxo ótimo (`fig_rede_pacote.png`, `fig_solucao_pacote.png`). |
| `simule_agora.py` | **Painel interativo em Dash** (tema escuro), que usa o `modelo.py` e o solver HiGHS de verdade: 9 cenários prontos, parâmetros editáveis, fluxo ótimo por etapa, preços-sombra e experimento aleatório (mesma semente do artigo). Rode e abra http://127.0.0.1:8050. |
| `dashboard.html` | Painel interativo (tema escuro): abra no navegador, sem instalar nada. Traz 9 cenários prontos (indie de escopo menor, moderado e escala AAA), permite editar os parâmetros, mostra o ótimo, o fluxo por etapa, as regras simples e roda o experimento aleatório. Usa um solver simplex próprio em JavaScript, validado contra o Python (diferença máxima de 1e-12 em 30 cenários). |
| `requirements.txt` | Dependências Python. |

## Como rodar

Requer Python 3.9 ou superior.

```bash
pip install -r requirements.txt

python resolucao_solver.py
python simulacao_exato_vs_heuristicas.py
python simulacao_complementar.py
python figura_rede.py
```

Para o painel interativo (recomendado, usa o solver real):

```bash
python simule_agora.py
```

e abra http://127.0.0.1:8050 no navegador. Alternativamente, `dashboard.html` abre direto em qualquer navegador, sem instalar nada, com um solver próprio em JavaScript.

## Saída esperada

**`resolucao_solver.py`** (instância base, 1 u.m. = R$ 20 no artigo):

- Sem pacote: Z = 250. Com pacote: **Z = 230**.
- No ótimo, o Jogo B fica inteiro na equipe interna (15 h em cada etapa). O Jogo A usa 10 h internas na etapa 1, 5 h internas e 5 h de freelancer na etapa 2, e manda 10 h ao pacote.
- Variáveis duais das capacidades internas: 1 u.m./h na etapa 1 e 3 u.m./h na etapa 2 (o solver mostra o sinal negativo por ser minimização).
- Regras simples: R0 = 250, R2 = 230 e R3 = 230.

**`simulacao_exato_vs_heuristicas.py`:** imprime a instância base e uma tabela com 200 cenários aleatórios por tamanho (K projetos × S etapas, de 2×2 até 100×10): variáveis e restrições do LP, percentual de cenários em que o pacote é usado, gap médio e máximo de cada regra sobre o ótimo, percentual de cenários em que a R2 acerta o ótimo e tempo do LP.

**`simulacao_complementar.py`:** imprime, para 200 cenários por tamanho (2×2 até 20×8) e duas faixas de preço do pacote (60% a 110% e 80% a 150%), o percentual de cenários em que o pacote é usado, o gap médio de R0, R2 e R3 sobre o ótimo e o percentual em que a R3 acerta o ótimo. No fim, informa em quantos cenários do gerador original o ótimo veio com horas inteiras (1.199 de 1.200). Resultados principais: na faixa original, R0 perde 10% a 12%, R2 de 3% a 8% e R3 de 2% a 5%; na faixa ampla, o pacote é usado em 38% a 97% dos cenários e as três regras ficam a menos de 2% do ótimo em média.

A semente do sorteio é fixa (2026), então os gaps se repetem com as mesmas versões das bibliotecas. Os tempos dependem da máquina.

## Os métodos comparados

- **Exato:** programa linear nó-arco completo, resolvido com HiGHS (`scipy.optimize.linprog`).
- **R0 (regra antiga):** em cada etapa, dá a equipe interna primeiro ao jogo cujo freelancer é mais caro em relação ao custo interno. O excedente vai para freelancer. Ignora o pacote.
- **R2 (regra por etapa com pacote):** aplica a R0 e depois decide, jogo a jogo, quantas horas mandar ao pacote pelo maior ganho. Não realoca a equipe interna liberada a outros jogos.

- **R3 (R2 com realocação):** depois de decidir as horas enviadas ao pacote, recalcula a equipe interna sobre as horas restantes de cada jogo e repete a decisão do pacote, acrescentando horas enquanto houver ganho (até 20 rodadas). A equipe liberada passa a ser usada pelos outros jogos. Continua sendo uma regra por etapa e não garante o ótimo. Fica fora do dicionário `REGRAS` (para não alterar a tabela do artigo) e está em `REGRAS_ESTENDIDAS`.

Uma terceira regra, que mandava para o pacote todo jogo cujo pacote fosse mais barato que o freelancer, foi descartada por ignorar a equipe interna: na instância base ela mandava os dois jogos ao pacote (custo 375) e não seria uma comparação justa.

## Gerador de cenários

Demandas entre 5 e 30 h por projeto; capacidade interna de cada etapa entre 30% e 70% da demanda total; custo interno de 1 a 4 u.m./h; custo de freelancer entre 1,5 e 3,5 vezes o interno, por projeto e etapa; preço do pacote entre 60% e 110% do custo do caminho todo por freelancer (o `simulacao_complementar.py` também usa 80% a 150%). Esses intervalos são premissas do grupo, e a faixa do preço do pacote favorece o pacote: o ganho do solver sobre as regras simples depende de quão atrativo ele é.

## Observações

- Os custos estão em unidades monetárias por hora (u.m./h). A calibração com dados de mercado e as premissas estão na Seção 4 do artigo; o preço do pacote externo (9 e 13 u.m./h) é premissa do grupo, sem fonte.
- Os scripts não precisam de arquivos de entrada.
