"""
Experimento: solução exata (LP) versus regras simples, em cenários aleatórios,
para a rede do estúdio com pacote externo. Reproduz as tabelas e o gráfico do artigo.

Uso:  python simulacao_exato_vs_heuristicas.py
Saídas: resultados_simulacao.csv e grafico_comparacao.png
"""
import csv
import time
import numpy as np
from modelo import BASE, REGRAS, gerar_cenario, resolver_lp

SEMENTE = 2026
N_CENARIOS = 200
TAMANHOS = [(2, 2), (5, 3), (10, 5), (20, 8), (50, 10), (100, 10)]   # (K projetos, S etapas)
TOL = 1e-6

# 1) instância base do artigo
ref = resolver_lp(**BASE)
print(f"Instância base: Z = {ref['custo']:.1f} | variáveis = {ref['n_vars']} | restrições = {ref['n_restr']}")
for nome, regra in REGRAS.items():
    print(f"  {nome:<20}: {regra(BASE['d'], BASE['u'], BASE['c_int'], BASE['c_fr'], BASE['p']):.1f}")
print()

# 2) cenários aleatórios
rng = np.random.default_rng(SEMENTE)
linhas = []
cab = (f"{'K':>4}{'S':>4}{'vars':>7}{'restr':>7} | {'pacote usado':>12} | {'só alguns':>9} | "
       + " | ".join(f"{n[:2]} gap med/max %" .rjust(17) for n in REGRAS) + f" | {'R2 ótima':>8} | {'LP ms':>6}")
print(cab)
for K, S in TAMANHOS:
    gaps = {n: [] for n in REGRAS}
    usa, misto, tempos = [], [], []
    for _ in range(N_CENARIOS):
        d, u, c_int, c_fr, p = gerar_cenario(rng, K, S)
        t0 = time.perf_counter()
        ot = resolver_lp(d, u, c_int, c_fr, p)
        tempos.append((time.perf_counter() - t0) * 1000)
        usa.append(ot["usa_pacote"])
        usados = [v > TOL for v in ot["pacote"]]
        misto.append(any(usados) and not all(usados))   # só alguns jogos usam o pacote
        for n, regra in REGRAS.items():
            gaps[n].append(100 * (regra(d, u, c_int, c_fr, p) - ot["custo"]) / ot["custo"])
            assert gaps[n][-1] > -1e-6, "regra abaixo do ótimo: há erro no modelo"
    g2 = np.array(gaps["R2 etapa + pacote"])
    linha = dict(K=K, S=S, variaveis=ot["n_vars"], restricoes=ot["n_restr"],
                 pct_pacote=100 * np.mean(usa), pct_misto=100 * np.mean(misto), pct_R2_otima=100 * np.mean(g2 <= TOL * 100),
                 tempo_lp_ms=np.mean(tempos))
    for n in REGRAS:
        linha[f"gap_medio_{n[:2]}"] = np.mean(gaps[n]); linha[f"gap_max_{n[:2]}"] = np.max(gaps[n])
    linhas.append(linha)
    print(f"{K:>4}{S:>4}{ot['n_vars']:>7}{ot['n_restr']:>7} | {linha['pct_pacote']:>11.1f}% | {linha['pct_misto']:>8.1f}% | "
          + " | ".join(f"{linha['gap_medio_' + n[:2]]:>7.2f} /{linha['gap_max_' + n[:2]]:>7.2f}" for n in REGRAS)
          + f" | {linha['pct_R2_otima']:>7.1f}% | {linha['tempo_lp_ms']:>6.1f}")

with open("resultados_simulacao.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(linhas[0])); w.writeheader(); w.writerows(linhas)

# 3) gráfico
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rot = [f"{l['K']}×{l['S']}" for l in linhas]
    larg = 0.35
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for i, n in enumerate(REGRAS):
        ax[0].bar(np.arange(len(rot)) + (i - 0.5) * larg, [l[f"gap_medio_{n[:2]}"] for l in linhas], larg, label=n)
    ax[0].set_xticks(range(len(rot))); ax[0].set_xticklabels(rot)
    ax[0].set_xlabel("Tamanho do cenário (projetos × etapas)"); ax[0].set_ylabel("Gap médio sobre o ótimo (%)")
    ax[0].set_title("Quanto cada regra simples perde"); ax[0].legend(fontsize=8)
    ax[1].plot(rot, [l["pct_pacote"] for l in linhas], "o-", label="Ótimo usa o pacote")
    ax[1].plot(rot, [l["pct_R2_otima"] for l in linhas], "s--", label="R2 acerta o ótimo")
    ax[1].set_ylim(0, 105); ax[1].set_xlabel("Tamanho do cenário (projetos × etapas)")
    ax[1].set_ylabel("% dos cenários"); ax[1].set_title("Uso do pacote e acerto da R2"); ax[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig("grafico_comparacao.png", dpi=200)
    print("\nGráfico salvo em grafico_comparacao.png")
except ImportError:
    print("\n(matplotlib não instalado: gráfico não gerado)")
