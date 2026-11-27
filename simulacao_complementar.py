"""
Experimentos complementares ao artigo (seções 5.3 e 5.4):
  (a) faixa de preço do pacote mais ampla (80% a 150% do caminho todo por freelancer);
  (b) regra R3: R2 repetida, realocando a equipe interna liberada pelo pacote;
  (c) integralidade das soluções do LP nos cenários aleatórios.
Uso: python simulacao_complementar.py   (semente 2026, 200 cenários por tamanho)
"""
import numpy as np
from modelo import resolver_lp, regra_antiga, regra_etapa_com_pacote, regra_realocacao as regra_r3

SEMENTE, N, TOL = 2026, 200, 1e-6
TAMANHOS = [(2, 2), (5, 3), (10, 5), (20, 8)]


def gerar(rng, K, S, faixa):
    d = rng.integers(5, 31, K).astype(float)
    u = np.ceil(rng.uniform(0.3, 0.7, S) * d.sum())
    ci = rng.integers(1, 5, S).astype(float)
    cf = ci[None, :] * rng.uniform(1.5, 3.5, (K, S))
    p = cf.sum(axis=1) * rng.uniform(*faixa, K)
    return d, u, ci, cf, p


print("faixa do pacote | K S | pacote usado | gap R0 | gap R2 | gap R3 | R3 ótima | LP inteiro")
for faixa in [(0.6, 1.1), (0.8, 1.5)]:
    rng = np.random.default_rng(SEMENTE)
    for K, S in TAMANHOS:
        g = {"R0": [], "R2": [], "R3": []}; usa = []; inteiro = []
        for _ in range(N):
            d, u, ci, cf, p = gerar(rng, K, S, faixa)
            ot = resolver_lp(d, u, ci, cf, p); z = ot["custo"]
            usa.append(ot["usa_pacote"])
            inteiro.append(all(abs(v - round(v)) < TOL for f in ot["fluxo"] for v in f["interno"] + f["freelancer"] + [f["pacote"]]))
            for n, r in (("R0", regra_antiga), ("R2", regra_etapa_com_pacote), ("R3", regra_r3)):
                gap = 100 * (r(d, u, ci, cf, p) - z) / z
                assert gap > -1e-6, (n, gap)
                g[n].append(gap)
        print(f"{int(faixa[0]*100)}-{int(faixa[1]*100)}% | {K:>2}x{S:<2} | {100*np.mean(usa):5.1f}% | {np.mean(g['R0']):5.2f} | {np.mean(g['R2']):5.2f} | {np.mean(g['R3']):5.2f} | {100*np.mean(np.array(g['R3'])<1e-4):5.1f}% | {100*np.mean(inteiro):5.1f}%")


# (c) integralidade do ótimo nos cenários da seção 5.2 (gerador original, 6 tamanhos)
from modelo import gerar_cenario
rng = np.random.default_rng(SEMENTE)
tot = ok = 0
for K, S in [(2, 2), (5, 3), (10, 5), (20, 8), (50, 10), (100, 10)]:
    for _ in range(N):
        r = resolver_lp(*gerar_cenario(rng, K, S))
        ok += all(abs(v - round(v)) < TOL for f in r["fluxo"] for v in f["interno"] + f["freelancer"] + [f["pacote"]])
        tot += 1
print(f"\nSoluções inteiras no gerador original: {ok} de {tot}")
