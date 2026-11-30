"""
Testes automatizados para o modelo de fluxo multi-commodity (Studio Ops).

Compatível com pytest (`pytest`) e com a biblioteca padrão (`python -m unittest`).
"""
import unittest
import numpy as np
from modelo import (
    BASE,
    REGRAS,
    gerar_cenario,
    regra_etapa_com_pacote,
    regra_realocacao,
    regra_sem_pacote,
    resolver_lp,
)


class TestModeloStudioOps(unittest.TestCase):
    def test_instancia_base_custos_e_duais(self):
        sem = resolver_lp(**BASE, usar_pacote=False)
        com = resolver_lp(**BASE, usar_pacote=True)

        self.assertAlmostEqual(sem["custo"], 250.0, places=6)
        self.assertAlmostEqual(com["custo"], 230.0, places=6)
        self.assertGreater(com["nit"], 0)
        self.assertAlmostEqual(com["duais"][0], -1.0, places=6)
        self.assertAlmostEqual(com["duais"][1], -3.0, places=6)

        # Tipos nativos Python (evita np.float64 na saída no NumPy 2.x)
        self.assertIs(type(com["custo"]), float)
        self.assertIs(type(com["nit"]), int)
        self.assertIs(type(com["fluxo"][0]["pacote"]), float)
        self.assertIs(type(com["duais"][0]), float)

    def test_instancia_base_regras_simples(self):
        self.assertAlmostEqual(regra_sem_pacote(**BASE), 250.0, places=6)
        self.assertAlmostEqual(regra_etapa_com_pacote(**BASE), 230.0, places=6)
        self.assertAlmostEqual(regra_realocacao(**BASE), 230.0, places=6)

    def test_conservacao_de_fluxo_e_capacidades(self):
        rng = np.random.default_rng(123)
        for K, S in [(2, 2), (5, 3), (10, 5)]:
            d, u, ci, cf, p = gerar_cenario(rng, K, S)
            res = resolver_lp(d, u, ci, cf, p)
            for k in range(K):
                f = res["fluxo"][k]
                self.assertGreaterEqual(f["pacote"], -1e-7)
                for s in range(S):
                    self.assertGreaterEqual(f["interno"][s], -1e-7)
                    self.assertGreaterEqual(f["freelancer"][s], -1e-7)
                    # Em cada etapa: interno + freelancer + pacote == demanda d_k
                    total_etapa = f["interno"][s] + f["freelancer"][s] + f["pacote"]
                    self.assertAlmostEqual(total_etapa, d[k], places=5)
            for s in range(S):
                uso_interno = sum(res["fluxo"][k]["interno"][s] for k in range(K))
                self.assertLessEqual(uso_interno, u[s] + 1e-6)

    def test_heuristicas_nunca_batem_otimo_lp(self):
        rng = np.random.default_rng(2026)
        for faixa in [(0.6, 1.1), (0.8, 1.5)]:
            for _ in range(30):
                d, u, ci, cf, p = gerar_cenario(rng, 5, 3, faixa=faixa)
                z_lp = resolver_lp(d, u, ci, cf, p)["custo"]
                for nome, regra in REGRAS.items():
                    z_r = regra(d, u, ci, cf, p)
                    self.assertGreaterEqual(z_r + 1e-6, z_lp, msg=f"{nome} ficou abaixo do ótimo")

    def test_caso_de_borda_freelancer_mais_barato_que_interno(self):
        d = np.array([20.0, 15.0])
        u = np.array([25.0, 20.0])
        ci = np.array([5.0, 5.0])
        cf = np.array([[2.0, 2.0], [3.0, 3.0]])
        p = np.array([9.0, 13.0])

        z_lp = resolver_lp(d, u, ci, cf, p)["custo"]
        z_r1 = regra_sem_pacote(d, u, ci, cf, p)
        z_r2 = regra_etapa_com_pacote(d, u, ci, cf, p)
        z_r3 = regra_realocacao(d, u, ci, cf, p)

        # Freelancer é sempre mais barato que interno e pacote: ótimo = 20*4 + 15*6 = 170
        self.assertAlmostEqual(z_lp, 170.0, places=6)
        self.assertAlmostEqual(z_r1, 170.0, places=6)
        self.assertAlmostEqual(z_r2, 170.0, places=6)
        self.assertAlmostEqual(z_r3, 170.0, places=6)

    def test_sem_pacote_regra_r1_eh_exata(self):
        rng = np.random.default_rng(99)
        for _ in range(20):
            d, u, ci, cf, p = gerar_cenario(rng, 6, 4)
            z_lp = resolver_lp(d, u, ci, cf, p, usar_pacote=False)["custo"]
            z_r1 = regra_sem_pacote(d, u, ci, cf, p)
            self.assertAlmostEqual(z_r1, z_lp, places=5)


if __name__ == "__main__":
    unittest.main()
