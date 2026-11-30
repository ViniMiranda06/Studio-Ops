"""
Experimento principal: solução exata (LP) versus regras simples (R1, R2 e R3),
em cenários aleatórios de tamanho crescente, para a rede do estúdio com pacote externo.

Reproduz a Seção 5.2 do artigo: tabela de escalabilidade, iterações do solver,
gaps das regras simples e gráfico comparativo.

Uso:  python simulacao_exato_vs_heuristicas.py
Saídas: resultados_simulacao.csv e grafico_comparacao.png
"""
import csv
import platform
import time
import numpy as np
import scipy
from modelo import BASE, REGRAS, gerar_cenario, resolver_lp

SEMENTE = 2026
N_CENARIOS = 200
TAMANHOS = [(2, 2), (5, 3), (10, 5), (20, 8), (50, 10), (100, 10)]   # (K projetos, S etapas)
TOL = 1e-6                  # tolerância numérica absoluta (horas / custo)
TOL_GAP_PCT = 1e-4          # tolerância de gap percentual (0,0001%) para considerar regra ótima

print(
    f"Ambiente: Python {platform.python_version()} | "
    f"NumPy {np.__version__} | SciPy {scipy.__version__}\n"
)

# 1) instância base do artigo
ref = resolver_lp(**BASE)
print(
    f"Instância base: Z = {ref['custo']:.1f} | variáveis = {ref['n_vars']} | "
    f"restrições = {ref['n_restr']} | iterações HiGHS = {ref['nit']}"
)
for nome, regra in REGRAS.items():
    z_r = regra(BASE["d"], BASE["u"], BASE["c_int"], BASE["c_fr"], BASE["p"])
    print(f"  {nome:<22}: {z_r:.1f}")
print()

# 2) cenários aleatórios (faixa base do pacote: 60% a 110%)
rng = np.random.default_rng(SEMENTE)
linhas = []
cab = (
    f"{'K':>4}{'S':>4}{'vars':>7}{'restr':>7} | {'nit med/max':>12} | {'pacote':>7} | "
    + " | ".join(f"{n[:2]} gap med/max %".rjust(17) for n in REGRAS)
    + f" | {'R2 ót.':>7} | {'R3 ót.':>7} | {'LP ms':>6}"
)
print(cab)

for K, S in TAMANHOS:
    gaps = {n: [] for n in REGRAS}
    usa, misto, tempos, nits = [], [], [], []
    for _ in range(N_CENARIOS):
        d, u, c_int, c_fr, p = gerar_cenario(rng, K, S)
        t0 = time.perf_counter()
        ot = resolver_lp(d, u, c_int, c_fr, p)
        tempos.append((time.perf_counter() - t0) * 1000.0)
        nits.append(ot["nit"])
        usa.append(ot["usa_pacote"])
        usados = [v > TOL for v in ot["pacote"]]
        misto.append(any(usados) and not all(usados))
        for n, regra in REGRAS.items():
            gap_pct = 100.0 * (regra(d, u, c_int, c_fr, p) - ot["custo"]) / ot["custo"]
            assert gap_pct > -1e-6, f"regra {n} abaixo do ótimo ({gap_pct}): há erro no modelo"
            gaps[n].append(gap_pct)

    g2 = np.array(gaps["R2 (etapa + pacote)"])
    g3 = np.array(gaps["R3 (com realocação)"])
    linha = dict(
        K=K,
        S=S,
        variaveis=ot["n_vars"],
        restricoes=ot["n_restr"],
        nit_medio=float(np.mean(nits)),
        nit_max=int(np.max(nits)),
        pct_pacote=float(100.0 * np.mean(usa)),
        pct_misto=float(100.0 * np.mean(misto)),
        pct_R2_otima=float(100.0 * np.mean(g2 <= TOL_GAP_PCT)),
        pct_R3_otima=float(100.0 * np.mean(g3 <= TOL_GAP_PCT)),
        tempo_lp_ms=float(np.mean(tempos)),
    )
    for n in REGRAS:
        cod = n[:2]
        linha[f"gap_medio_{cod}"] = float(np.mean(gaps[n]))
        linha[f"gap_max_{cod}"] = float(np.max(gaps[n]))
    linhas.append(linha)

    print(
        f"{K:>4}{S:>4}{ot['n_vars']:>7}{ot['n_restr']:>7} | "
        f"{linha['nit_medio']:>6.1f}/{linha['nit_max']:<5} | {linha['pct_pacote']:>6.1f}% | "
        + " | ".join(
            f"{linha['gap_medio_' + n[:2]]:>7.2f} /{linha['gap_max_' + n[:2]]:>7.2f}"
            for n in REGRAS
        )
        + f" | {linha['pct_R2_otima']:>6.1f}% | {linha['pct_R3_otima']:>6.1f}% | {linha['tempo_lp_ms']:>6.1f}"
    )

with open("resultados_simulacao.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(linhas[0]))
    w.writeheader()
    w.writerows(linhas)
print("\nResultados salvos em resultados_simulacao.csv")

# 3) gráfico (fundo claro adequado para o artigo)
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rot = [f"{l['K']}×{l['S']}" for l in linhas]
    x = np.arange(len(rot))
    larg = 0.26
    cores = ["#1F4E79", "#D97706", "#2E7D32"]

    fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.2), facecolor="white")
    for i, (n, cor) in enumerate(zip(REGRAS.keys(), cores)):
        cod = n[:2]
        ax[0].bar(
            x + (i - 1) * larg,
            [l[f"gap_medio_{cod}"] for l in linhas],
            larg,
            label=n,
            color=cor,
            edgecolor="white",
            linewidth=0.6,
        )
    ax[0].set_xticks(x)
    ax[0].set_xticklabels(rot)
    ax[0].set_xlabel("Tamanho do cenário (projetos × etapas)")
    ax[0].set_ylabel("Gap médio sobre o ótimo (%)")
    ax[0].set_title("Quanto cada regra simples perde")
    ax[0].grid(axis="y", linestyle=":", alpha=0.5)
    ax[0].set_axisbelow(True)
    ax[0].set_ylim(0, 16)  # espaço acima das barras para a legenda não cobri-las
    ax[0].legend(fontsize=8.5, frameon=True, facecolor="white")

    ax[1].plot(rot, [l["pct_pacote"] for l in linhas], "o-", color="#1F4E79", lw=2, label="Ótimo usa o pacote")
    ax[1].plot(rot, [l["pct_R2_otima"] for l in linhas], "s--", color="#D97706", lw=2, label="R2 acerta o ótimo")
    ax[1].plot(rot, [l["pct_R3_otima"] for l in linhas], "^:", color="#2E7D32", lw=2, label="R3 acerta o ótimo")
    ax[1].set_ylim(-2, 106)
    ax[1].set_xlabel("Tamanho do cenário (projetos × etapas)")
    ax[1].set_ylabel("% dos cenários")
    ax[1].set_title("Uso do pacote e acerto das regras")
    ax[1].grid(axis="y", linestyle=":", alpha=0.5)
    ax[1].set_axisbelow(True)
    ax[1].legend(fontsize=8.5, frameon=True, facecolor="white", loc="center right")  # não cobre os pontos perto de 0%

    fig.tight_layout()
    fig.savefig("grafico_comparacao.png", dpi=200, facecolor="white")
    plt.close(fig)
    print("Gráfico salvo em grafico_comparacao.png")
except ImportError:
    print("(matplotlib não instalado: gráfico não gerado)")
