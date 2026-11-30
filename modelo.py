"""
Modelo do estúdio de jogos com K projetos, S etapas e a opção de PACOTE EXTERNO.

Rede: N0 -> N1 -> ... -> NS -> T_k. Em cada etapa s há dois arcos paralelos:
  - interno: custo c_int[s], capacidade u[s] COMPARTILHADA entre os projetos;
  - freelancer: custo c_fr[k][s] por projeto, capacidade ilimitada.
Além disso, cada projeto k tem um arco de PACOTE EXTERNO N0 -> T_k, de custo p[k]
por hora de projeto e capacidade ilimitada. Uma hora enviada pelo pacote não usa a
equipe interna em nenhuma etapa, o que acopla as decisões das etapas.

Regras simples comparadas à solução exata:
  - R1 (sem pacote): aloca a equipe interna etapa por etapa e ignora o pacote.
  - R2 (etapa + pacote): aplica R1 e decide, jogo a jogo, quanto enviar ao pacote
    sem realocar a equipe interna liberada.
  - R3 (com realocação): repete R2 realocando a equipe interna liberada para os
    demais projetos enquanto houver ganho.

Unidade: custos em u.m. por hora (no artigo, 1 u.m. = R$ 20).
"""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix

# ---------------------------------------------------------------- instância base
BASE = dict(
    d=np.array([20.0, 15.0]),                      # horas dos jogos A e B
    u=np.array([25.0, 20.0]),                      # capacidade interna por etapa
    c_int=np.array([2.0, 3.0]),                    # custo interno por etapa
    c_fr=np.array([[5.0, 6.0], [7.0, 8.0]]),       # custo freelancer [jogo, etapa]
    p=np.array([9.0, 13.0]),                       # preço do pacote externo por jogo
)
NOMES = ["A", "B"]


# ---------------------------------------------------------------- solução exata (LP)
def resolver_lp(d, u, c_int, c_fr, p, usar_pacote=True):
    """Programa linear nó-arco completo, resolvido com HiGHS."""
    d = np.asarray(d, dtype=float)
    u = np.asarray(u, dtype=float)
    c_int = np.asarray(c_int, dtype=float)
    c_fr = np.asarray(c_fr, dtype=float)
    p = np.asarray(p, dtype=float)

    K, S = len(d), len(u)
    bloco = 2 * S + 2                      # S internos, S freelancer, entrega, pacote
    n = K * bloco
    i_int = lambda k, s: k * bloco + s
    i_fr = lambda k, s: k * bloco + S + s
    i_ent = lambda k: k * bloco + 2 * S
    i_pac = lambda k: k * bloco + 2 * S + 1

    c = np.zeros(n)
    for k in range(K):
        for s in range(S):
            c[i_int(k, s)] = c_int[s]
            c[i_fr(k, s)] = c_fr[k, s]
        c[i_pac(k)] = p[k]

    A_eq = lil_matrix((K * (S + 2), n))
    b_eq = np.zeros(K * (S + 2))
    r = 0
    for k in range(K):
        for i in range(S + 1):                         # nós N0..NS: saída - entrada
            if i < S:
                A_eq[r, i_int(k, i)] += 1
                A_eq[r, i_fr(k, i)] += 1
            else:
                A_eq[r, i_ent(k)] += 1
            if i == 0:
                A_eq[r, i_pac(k)] += 1
            if i >= 1:
                A_eq[r, i_int(k, i - 1)] -= 1
                A_eq[r, i_fr(k, i - 1)] -= 1
            b_eq[r] = d[k] if i == 0 else 0.0
            r += 1
        A_eq[r, i_ent(k)] -= 1
        A_eq[r, i_pac(k)] -= 1                         # destino T_k
        b_eq[r] = -d[k]
        r += 1

    A_ub = lil_matrix((S, n))
    for s in range(S):
        for k in range(K):
            A_ub[s, i_int(k, s)] = 1.0

    bounds = [(0.0, None)] * n
    if not usar_pacote:
        for k in range(K):
            bounds[i_pac(k)] = (0.0, 0.0)

    res = linprog(
        c,
        A_ub=A_ub.tocsr(),
        b_ub=u,
        A_eq=A_eq.tocsr(),
        b_eq=b_eq,
        bounds=bounds,
        method="highs",
    )
    if not res.success or res.x is None:
        raise RuntimeError(
            f"Solver HiGHS não encontrou solução ótima (status={res.status}): {res.message}"
        )

    x = res.x
    fluxo = [
        dict(
            interno=[float(x[i_int(k, s)]) for s in range(S)],
            freelancer=[float(x[i_fr(k, s)]) for s in range(S)],
            pacote=float(x[i_pac(k)]),
        )
        for k in range(K)
    ]
    pacotes = [float(x[i_pac(k)]) for k in range(K)]
    duais = [float(v) for v in res.ineqlin.marginals]
    return dict(
        custo=float(res.fun),
        n_vars=int(n),
        n_restr=int(K * (S + 2) + S),
        nit=int(res.nit),
        fluxo=fluxo,
        duais=duais,
        usa_pacote=bool(max(pacotes, default=0.0) > 1e-6),
        pacote=pacotes,
    )


# ---------------------------------------------------------------- regras simples
def _interno_por_etapa(jogos, d, u, c_int, c_fr):
    """Em cada etapa, dá a equipe interna primeiro a quem tem o maior prêmio de freelancer.

    Só aloca equipe interna quando o freelancer é estritamente mais caro (c_fr > c_int),
    evitando prejuízo em casos de borda editados manualmente.
    """
    K, S = len(d), len(u)
    x = np.zeros((K, S), dtype=float)
    for s in range(S):
        resto = float(u[s])
        ordenados = sorted(jogos, key=lambda k: c_fr[k][s] - c_int[s], reverse=True)
        for k in ordenados:
            if c_fr[k][s] <= c_int[s] or resto <= 0.0:
                break
            aloc = min(resto, float(d[k]))
            x[k, s] = aloc
            resto -= aloc
    return x


def regra_sem_pacote(d, u, c_int, c_fr, p=None):
    """R1: regra por etapa que ignora o pacote (o excedente vai todo para freelancer)."""
    d = np.asarray(d, dtype=float)
    u = np.asarray(u, dtype=float)
    c_int = np.asarray(c_int, dtype=float)
    c_fr = np.asarray(c_fr, dtype=float)
    x = _interno_por_etapa(range(len(d)), d, u, c_int, c_fr)
    return float((x * c_int).sum() + ((d[:, None] - x) * c_fr).sum())


def regra_etapa_com_pacote(d, u, c_int, c_fr, p):
    """R2: aplica R1 e, depois, decide jogo a jogo quantas horas mandar ao pacote.

    Mandar m horas ao pacote tira m horas do caminho em TODAS as etapas: em cada etapa
    economiza o freelancer enquanto houver excedente e, passado isso, o custo interno.
    O ganho é uma função linear por partes de m (côncava quando c_fr >= c_int), logo
    seu máximo ocorre em um dos pontos de quebra {0, d_k, sobra_{k,s}}.
    A equipe interna liberada não é realocada a outros jogos.
    """
    d = np.asarray(d, dtype=float)
    u = np.asarray(u, dtype=float)
    c_int = np.asarray(c_int, dtype=float)
    c_fr = np.asarray(c_fr, dtype=float)
    p = np.asarray(p, dtype=float)

    K, S = len(d), len(u)
    x = _interno_por_etapa(range(K), d, u, c_int, c_fr)
    sobra = d[:, None] - x
    custo = float((x * c_int).sum() + (sobra * c_fr).sum())
    for k in range(K):
        melhor = 0.0
        for m in {0.0, float(d[k]), *(float(v) for v in sobra[k])}:
            ganho = (
                sum(
                    c_fr[k, s] * min(sobra[k, s], m) + c_int[s] * max(0.0, m - sobra[k, s])
                    for s in range(S)
                )
                - p[k] * m
            )
            if ganho > melhor:
                melhor = float(ganho)
        custo -= melhor
    return float(custo)


def regra_realocacao(d, u, c_int, c_fr, p, rodadas=20):
    """R3: R2 com realocação iterativa da equipe interna liberada.

    Decide as horas m enviadas ao pacote e, a cada rodada, recalcula a alocação da
    equipe interna sobre as horas restantes (d - m), acrescentando horas ao pacote
    enquanto houver ganho (no máximo `rodadas`). Assim, a equipe liberada passa a ser
    usada pelos outros jogos. Continua sendo uma heurística por etapa: não garante o ótimo.
    """
    d = np.asarray(d, dtype=float)
    u = np.asarray(u, dtype=float)
    c_int = np.asarray(c_int, dtype=float)
    c_fr = np.asarray(c_fr, dtype=float)
    p = np.asarray(p, dtype=float)

    K, S = len(d), len(u)
    m = np.zeros(K, dtype=float)
    for _ in range(rodadas):
        dr = d - m
        x = _interno_por_etapa(range(K), dr, u, c_int, c_fr)
        sobra = dr[:, None] - x
        novo = m.copy()
        for k in range(K):
            dk = float(dr[k])
            melhor, mk = 0.0, 0.0
            for h in {0.0, dk, *(float(v) for v in sobra[k])}:
                ganho = (
                    sum(
                        c_fr[k, s] * min(sobra[k, s], h) + c_int[s] * max(0.0, h - sobra[k, s])
                        for s in range(S)
                    )
                    - p[k] * h
                )
                if ganho > melhor + 1e-12:
                    melhor, mk = float(ganho), h
            novo[k] = m[k] + mk
        if np.allclose(novo, m):
            break
        m = novo
    dr = d - m
    x = _interno_por_etapa(range(K), dr, u, c_int, c_fr)
    return float((x * c_int).sum() + ((dr[:, None] - x) * c_fr).sum() + (p * m).sum())


REGRAS = {
    "R1 (sem pacote)": regra_sem_pacote,
    "R2 (etapa + pacote)": regra_etapa_com_pacote,
    "R3 (com realocação)": regra_realocacao,
}


# ---------------------------------------------------------------- cenários aleatórios
def gerar_cenario(rng, K, S, faixa=(0.6, 1.1)):
    """Gera uma instância aleatória com K projetos, S etapas e pacote na faixa dada."""
    d = rng.integers(5, 31, K).astype(float)                    # 5 a 30 h por projeto
    u = np.ceil(rng.uniform(0.3, 0.7, S) * d.sum())             # 30% a 70% da demanda total
    c_int = rng.integers(1, 5, S).astype(float)                 # 1 a 4 u.m./h
    c_fr = c_int[None, :] * rng.uniform(1.5, 3.5, (K, S))       # freelancer: 1,5x a 3,5x o interno
    p = c_fr.sum(axis=1) * rng.uniform(*faixa, K)               # pacote: fração do caminho todo freelancer
    return d, u, c_int, c_fr, p
