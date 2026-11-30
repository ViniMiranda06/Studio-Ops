"""
Experimentos complementares ao artigo (Seção 5.3):
  (a) comparação entre faixa de preço do pacote original (60% a 110%) e mais ampla
      (80% a 150% do caminho todo por freelancer), avaliando R1, R2 e R3;
  (b) verificação de integralidade das soluções ótimas do LP nos 1.200 cenários da Seção 5.2.

Uso:  python simulacao_complementar.py   (semente 2026, 200 cenários por tamanho)
"""
import numpy as np
from modelo import REGRAS, gerar_cenario, resolver_lp

SEMENTE = 2026
N_CENARIOS = 200
TOL = 1e-6
TOL_GAP_PCT = 1e-4
TAMANHOS_FAIXA = [(2, 2), (5, 3), (10, 5), (20, 8)]
TAMANHOS_INTEGRALIDADE = [(2, 2), (5, 3), (10, 5), (20, 8), (50, 10), (100, 10)]


def solucao_inteira(fluxo, tol=TOL):
    return all(
        abs(v - round(v)) < tol
        for f in fluxo
        for v in f["interno"] + f["freelancer"] + [f["pacote"]]
    )


print(
    f"{'Faixa':<9} | {'K×S':<5} | {'Pacote':>7} | {'Gap R1':>6} | {'Gap R2':>6} | "
    f"{'Gap R3':>6} | {'R3 ót.':>6} | {'nit med':>7} | {'LP int.':>7}"
)
for faixa in [(0.6, 1.1), (0.8, 1.5)]:
    rng = np.random.default_rng(SEMENTE)
    rot_faixa = f"{int(faixa[0] * 100)}–{int(faixa[1] * 100)}%"
    for K, S in TAMANHOS_FAIXA:
        g = {n[:2]: [] for n in REGRAS}
        usa, inteiro, nits = [], [], []
        for _ in range(N_CENARIOS):
            d, u, ci, cf, p = gerar_cenario(rng, K, S, faixa=faixa)
            ot = resolver_lp(d, u, ci, cf, p)
            z = ot["custo"]
            usa.append(ot["usa_pacote"])
            nits.append(ot["nit"])
            inteiro.append(solucao_inteira(ot["fluxo"]))
            for nome, regra in REGRAS.items():
                gap = 100.0 * (regra(d, u, ci, cf, p) - z) / z
                assert gap > -1e-6, (nome, gap)
                g[nome[:2]].append(gap)
        r3_ok = 100.0 * np.mean(np.array(g["R3"]) <= TOL_GAP_PCT)
        print(
            f"{rot_faixa:<9} | {f'{K}×{S}':<5} | {100 * np.mean(usa):>6.1f}% | "
            f"{np.mean(g['R1']):>6.2f} | {np.mean(g['R2']):>6.2f} | {np.mean(g['R3']):>6.2f} | "
            f"{r3_ok:>5.1f}% | {np.mean(nits):>7.1f} | {100 * np.mean(inteiro):>6.1f}%"
        )

# (b) integralidade do ótimo nos 1.200 cenários da Seção 5.2 (gerador original, 6 tamanhos)
rng = np.random.default_rng(SEMENTE)
tot = ok = 0
fracionarios = []
for K, S in TAMANHOS_INTEGRALIDADE:
    for idx in range(N_CENARIOS):
        r = resolver_lp(*gerar_cenario(rng, K, S))
        if solucao_inteira(r["fluxo"]):
            ok += 1
        else:
            fracionarios.append((K, S, idx))
        tot += 1

print(f"\nSoluções inteiras no gerador original (Seção 5.2): {ok} de {tot}")
if fracionarios:
    det = ", ".join(f"{K}×{S} (cenário #{idx + 1})" for K, S, idx in fracionarios)
    print(f"Casos com horas fracionárias: {det}")
