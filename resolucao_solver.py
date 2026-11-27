"""
Instância base do artigo: dois jogos (A e B), duas etapas, com opção de pacote externo.

Mostra o custo ótimo (solver HiGHS), o fluxo por jogo, as variáveis duais das
capacidades internas e o custo das regras simples para comparação.

Uso:  python resolucao_solver.py
"""
from modelo import BASE, NOMES, REGRAS, resolver_lp

sem = resolver_lp(**BASE, usar_pacote=False)
com = resolver_lp(**BASE)

print(f"Sem pacote externo : Z = {sem['custo']:.1f}")
print(f"Com pacote externo : Z = {com['custo']:.1f}   (economia de {sem['custo'] - com['custo']:.1f})\n")

print("Fluxo ótimo com pacote (horas):")
for k, f in enumerate(com["fluxo"]):
    print(f"  Jogo {NOMES[k]}: interno por etapa = {[round(v, 1) for v in f['interno']]}, "
          f"freelancer por etapa = {[round(v, 1) for v in f['freelancer']]}, pacote = {f['pacote']:.1f}")

print("\nVariáveis duais das capacidades internas (u.m. por hora extra; sinal de minimização):")
for s, m in enumerate(com["duais"], start=1):
    print(f"  etapa {s}: {m:.2f}")

print("\nRegras simples na mesma instância:")
for nome, regra in REGRAS.items():
    z = regra(BASE["d"], BASE["u"], BASE["c_int"], BASE["c_fr"], BASE["p"])
    print(f"  {nome:<20}: {z:.1f}  (+{100 * (z - com['custo']) / com['custo']:.1f}% sobre o ótimo)")
