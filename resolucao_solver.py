"""
Instância base do artigo: dois jogos (A e B), duas etapas, com opção de pacote externo.

Reproduz a Seção 5.1 do artigo:
  - custo ótimo (solver HiGHS), número de iterações, fluxo por jogo e variáveis duais;
  - comparação com as regras simples (R1, R2 e R3);
  - análise de sensibilidade às capacidades internas;
  - análise de sensibilidade ao preço do pacote externo do Jogo A (incluindo múltiplos ótimos).

Uso:  python resolucao_solver.py
"""
import numpy as np
from modelo import BASE, NOMES, REGRAS, resolver_lp


def intervalo_otimo_pacote_a(p_a):
    """Retorna (min_h, max_h) ótimos para o pacote do Jogo A no preço p_a."""
    eps = 1e-5
    p_menos = np.array([p_a - eps, BASE["p"][1]])
    p_mais = np.array([p_a + eps, BASE["p"][1]])
    r_max = resolver_lp(BASE["d"], BASE["u"], BASE["c_int"], BASE["c_fr"], p_menos)
    r_min = resolver_lp(BASE["d"], BASE["u"], BASE["c_int"], BASE["c_fr"], p_mais)
    return round(r_min["pacote"][0], 2), round(r_max["pacote"][0], 2)


def main():
    sem = resolver_lp(**BASE, usar_pacote=False)
    com = resolver_lp(**BASE)

    print(f"Sem pacote externo : Z = {sem['custo']:.1f}  (iterações = {sem['nit']})")
    print(
        f"Com pacote externo : Z = {com['custo']:.1f}  (economia = {sem['custo'] - com['custo']:.1f}, "
        f"iterações = {com['nit']})\n"
    )

    print("Fluxo ótimo com pacote (horas):")
    for k, f in enumerate(com["fluxo"]):
        interno = [round(v, 1) for v in f["interno"]]
        freelancer = [round(v, 1) for v in f["freelancer"]]
        print(
            f"  Jogo {NOMES[k]}: interno por etapa = {interno}, "
            f"freelancer por etapa = {freelancer}, pacote = {f['pacote']:.1f}"
        )

    print("\nVariáveis duais das capacidades internas (u.m. por hora extra; sinal de minimização):")
    for s, m in enumerate(com["duais"], start=1):
        print(f"  etapa {s}: {m:.2f}")

    print("\nRegras simples na instância base:")
    for nome, regra in REGRAS.items():
        z = regra(BASE["d"], BASE["u"], BASE["c_int"], BASE["c_fr"], BASE["p"])
        gap = 100.0 * (z - com["custo"]) / com["custo"]
        print(f"  {nome:<22}: {z:.1f}  (+{gap:.1f}% sobre o ótimo)")

    print("\nSensibilidade às capacidades internas (u1, u2):")
    print(f"  {'Cap. O->Pl':>10} | {'Cap. Pl->D':>10} | {'Custo Z':>8} | {'Variação':>10}")
    for u1, u2 in [(25, 20), (26, 20), (25, 21), (25, 25), (35, 20), (35, 35)]:
        r = resolver_lp(BASE["d"], np.array([u1, u2], float), BASE["c_int"], BASE["c_fr"], BASE["p"])
        delta = r["custo"] - com["custo"]
        var_txt = "—" if abs(delta) < 1e-6 else f"{delta:+.1f}"
        print(f"  {u1:>8} h | {u2:>8} h | {r['custo']:>8.1f} | {var_txt:>10}")

    print("\nSensibilidade ao preço do pacote do Jogo A (p_B = 13 fixo):")
    print(f"  {'p_A (u.m./h)':>12} | {'Custo Z':>8} | {'Horas A no pacote'}")
    for p_a in [5, 7, 9, 11, 12]:
        p = np.array([float(p_a), BASE["p"][1]])
        r = resolver_lp(BASE["d"], BASE["u"], BASE["c_int"], BASE["c_fr"], p)
        h_min, h_max = intervalo_otimo_pacote_a(float(p_a))
        if abs(h_max - h_min) > 1e-3:
            pac_txt = f"{h_min:.0f} a {h_max:.0f} h (múltiplos ótimos)"
        else:
            pac_txt = f"{r['pacote'][0]:.0f} h"
        print(f"  {p_a:>12} | {r['custo']:>8.1f} | {pac_txt}")


if __name__ == "__main__":
    main()
