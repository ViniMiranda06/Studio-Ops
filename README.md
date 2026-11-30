# Alocação de Equipe Interna, Freelancers e Pacote Externo em um Estúdio de Jogos: um Problema de Fluxo Multi-Commodity

Código do artigo **"Alocação de Equipe Interna, Freelancers e Pacote Externo em um Estúdio de Jogos: um Problema de Fluxo Multi-Commodity"**, desenvolvido na disciplina Tópicos de Otimização.

**Autores:** Vinícius de Oliveira Miranda e Igor Dias.

## O problema

Um estúdio toca vários jogos ao mesmo tempo. Todos passam pelas mesmas etapas (por exemplo, Planejamento e Pré-lançamento) e disputam a mesma equipe interna, que é barata, mas tem capacidade limitada. Para cada hora de projeto existem três opções:

1. **Equipe interna**, em cada etapa (capacidade compartilhada entre os jogos);
2. **Freelancer**, em cada etapa (mais caro, sem limite de capacidade);
3. **Pacote externo**: um estúdio terceirizado faz o jogo inteiro, em todas as etapas, a um preço próprio por hora de projeto. Essa hora não usa a equipe interna em nenhuma etapa.

O objetivo é minimizar o custo total. O problema é modelado como **fluxo multi-commodity** em uma rede em camadas: cada jogo é uma commodity e a capacidade dos arcos internos é compartilhada. A formulação matemática completa está no artigo.

Com o pacote externo, as etapas deixam de ser independentes: mandar horas ao pacote economiza nas duas etapas ao mesmo tempo, então a decisão em uma etapa altera o que compensa na outra. Por isso nenhuma regra gulosa por etapa garante o ótimo.

![Rede da instância base com pacote externo](fig_rede_pacote.png)

## Arquivos

| Arquivo | O que faz |
|---|---|
| `modelo.py` | Núcleo: programa linear nó-arco completo (solver HiGHS, incluindo contagem de iterações `nit`), regras simples (`R1`, `R2` e `R3`) e gerador de cenários aleatórios. |
| `resolucao_solver.py` | Reproduz a Seção 5.1 do artigo: instância base (com e sem pacote), fluxo ótimo, variáveis duais, comparação com `R1`/`R2`/`R3` e tabelas de sensibilidade (capacidades internas e preço do pacote A, identificando múltiplos ótimos). |
| `simulacao_exato_vs_heuristicas.py` | Reproduz a Seção 5.2: compara a solução exata com `R1`, `R2` e `R3` em 200 cenários aleatórios por tamanho (`2×2` até `100×10`), registrando iterações do solver (`nit`), gaps e tempos. Gera `resultados_simulacao.csv` e `grafico_comparacao.png`. |
| `simulacao_complementar.py` | Reproduz a Seção 5.3: compara as faixas de preço do pacote (`60–110%` vs. `80–150%` do caminho todo por freelancer) para `R1`, `R2` e `R3`, e verifica a integralidade das soluções do LP nos 1.200 cenários da Seção 5.2. |
| `figura_rede.py` | Gera as Figuras 1 e 2 do artigo (`fig_rede_pacote.png` e `fig_solucao_pacote.png`), com fundo branco. |
| `simule_agora.py` | **Painel interativo STUDIO OPS (Dash)**, usando `modelo.py` e o solver HiGHS real: 9 cenários prontos, parâmetros editáveis, fluxo ótimo, preços-sombra, comparação com `R1`/`R2`/`R3` e aba de experimentos que reproduz exatamente os resultados do artigo até `20×8` (semente 2026, NumPy). Rode e abra `http://127.0.0.1:8050`. |
| `dashboard.html` | **Painel interativo STUDIO OPS (HTML autônomo)**, que abre direto no navegador sem instalar nada. Usa um solver Simplex de duas fases próprio em JavaScript (com verificação de viabilidade e limite de iterações) e os mesmos 9 cenários prontos. Na aba Experimento, utiliza o gerador `mulberry32` no navegador (valores próximos aos do artigo, não idênticos) e está limitado a cenários de até `10×5` por usar matriz densa no navegador. |
| `test_modelo.py` | Suíte de testes automatizados (`pytest` ou `unittest`) validando custos da instância base, duais, conservação de fluxo, capacidades, exatidão de `R1` sem pacote, `gap >= 0` e caso de borda `c_fr < c_int`. |
| `resultados_simulacao.csv` e `*.png` | Saídas pré-geradas pelos scripts (`fig_rede_pacote.png`, `fig_solucao_pacote.png`, `grafico_comparacao.png` e tabela da Seção 5.2). |
| `requirements.txt` | Dependências Python. |
| `.gitignore` | Arquivos temporários e de ambiente ignorados pelo Git. |

## Como rodar

Requer Python 3.9 ou superior.

```bash
git clone [https://github.com/ViniMiranda06/Studio-Ops.git](https://github.com/ViniMiranda06/Studio-Ops.git)
cd Studio-Ops
pip install -r requirements.txt

python resolucao_solver.py
python simulacao_exato_vs_heuristicas.py
python simulacao_complementar.py
python figura_rede.py
```

Para rodar os testes automatizados:

```bash
pytest
# ou, sem instalar pytest:
python -m unittest test_modelo.py
```

Para abrir o painel interativo **STUDIO OPS** com o solver HiGHS real (recomendado para reproduzir exatamente os cenários do artigo):

```bash
python simule_agora.py
```

Em seguida, acesse `http://127.0.0.1:8050` no navegador. Alternativamente, abra `dashboard.html` diretamente em qualquer navegador para demonstração sem dependências locais.

## Saída esperada

**`resolucao_solver.py`** (instância base, `1 u.m. = R$ 20` no artigo):

- Sem pacote externo: `Z = 250,0` (1 iteração). Com pacote externo: **`Z = 230,0`** (economia de 20,0; 6 iterações no HiGHS).
- Fluxo ótimo: o Jogo B fica inteiro na equipe interna (`15 h` em cada etapa). O Jogo A usa `10 h` internas na etapa 1, `5 h` internas e `5 h` de freelancer na etapa 2, e envia `10 h` ao pacote externo.
- Variáveis duais das capacidades internas: `-1,00 u.m./h` na etapa 1 e `-3,00 u.m./h` na etapa 2 (sinal negativo por minimização).
- Regras simples: `R1 = 250,0` (`+8,7%`), `R2 = 230,0` (`+0,0%`) e `R3 = 230,0` (`+0,0%`).
- Sensibilidade às capacidades e ao preço do pacote A, destacando múltiplos ótimos em `p_A = 5` (`15 a 20 h`) e `p_A = 11` (`0 a 10 h`).

**`simulacao_exato_vs_heuristicas.py`:** imprime as versões do ambiente, a instância base e a tabela completa de 200 cenários por tamanho (`2×2` até `100×10`), incluindo iterações médias/máximas do HiGHS (`6,1/9` em `2×2` até `1.310,8/1.396` em `100×10`), percentual de uso do pacote, gaps médio/máximo de `R1`, `R2` e `R3`, taxa de acerto ótimo de `R2` e `R3` e tempo médio do LP.

![Comparação entre solução exata e regras simples](grafico_comparacao.png)

**`simulacao_complementar.py`:** compara as faixas `60–110%` e `80–150%` para tamanhos de `2×2` a `20×8` (200 cenários por tamanho) e verifica a integralidade dos 1.200 cenários da Seção 5.2 (`1.199` de `1.200` soluções inteiras; único caso fracionário: cenário `#173` de `50×10`).

A semente do sorteio é fixa (`2026`), garantindo reprodutibilidade dos gaps e iterações com as mesmas versões das bibliotecas (resultados de referência gerados em Python 3.10, NumPy 1.26 e SciPy 1.12). Os tempos de execução dependem do hardware.

## Os métodos comparados

- **Exato (LP):** programa linear nó-arco completo, resolvido com HiGHS (`scipy.optimize.linprog`).
- **R1 (sem pacote):** em cada etapa, aloca a equipe interna primeiro ao projeto cujo freelancer é mais caro em relação ao custo interno (desde que `c_fr > c_int`); o excedente vai para freelancer. Ignora o pacote externo.
- **R2 (etapa + pacote):** aplica `R1` e, depois, decide jogo a jogo quantas horas enviar ao pacote externo pelo maior ganho, sem realocar a equipe interna liberada a outros jogos.
- **R3 (com realocação):** após decidir as horas enviadas ao pacote, recalcula a alocação interna sobre as horas restantes de cada projeto e repete a decisão do pacote enquanto houver ganho (até 20 rodadas). Assim, a equipe liberada passa a ser aproveitada pelos demais jogos, mas a regra continua sendo heurística por etapa e não garante o ótimo.

Uma regra adicional que enviava integralmente ao pacote qualquer jogo cujo pacote fosse mais barato que o freelancer foi descartada por ignorar a equipe interna (na instância base, enviava ambos os jogos ao pacote a um custo de 375 u.m.).

## Gerador de cenários

Demandas inteiras entre `5` e `30 h` por projeto; capacidade interna por etapa entre `30%` e `70%` da demanda total; custo interno entre `1` e `4 u.m./h`; custo de freelancer entre `1,5×` e `3,5×` o custo interno, independente por projeto e etapa; preço do pacote entre `60%` e `110%` do custo do caminho todo por freelancer (com faixa alternativa de `80%` a `150%` na Seção 5.3 e nos painéis).

## Observações

- Os custos estão em unidades monetárias por hora (`u.m./h`). A calibração com dados de mercado brasileiros e as premissas do grupo estão detalhadas na Seção 4 do artigo; o preço do pacote externo (`9` e `13 u.m./h`) é premissa do grupo, sem fonte primária.
- Os scripts não exigem arquivos externos de entrada.
