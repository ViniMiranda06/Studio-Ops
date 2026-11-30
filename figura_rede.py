"""Gera as figuras da rede (com pacote externo) e do fluxo ótimo da instância base."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch
from matplotlib.path import Path
from modelo import BASE, resolver_lp

NAVY, ORANGE, GREY, GREEN = "#1F3864", "#C55A11", "#555555", "#2E7D32"
pos = {"O": (0, 0), "Pl": (3.2, 0), "D": (6.4, 0), "TA": (9.6, 1.1), "TB": (9.6, -1.1)}
rot = {"O": "O", "Pl": "Pl", "D": "D", "TA": "T$_A$", "TB": "T$_B$"}


def base(ax):
    ax.set_xlim(-2.6, 11.5)
    ax.set_ylim(-4.2, 4.2)
    ax.set_aspect("equal")
    ax.axis("off")
    for k, (x, y) in pos.items():
        ax.add_patch(Circle((x, y), 0.45, facecolor=NAVY, edgecolor="white", lw=1.5, zorder=5))
        ax.text(x, y, rot[k], color="white", ha="center", va="center", fontsize=13, fontweight="bold", zorder=6)


def arco(ax, p, q, rad, cor, ls="-", lw=2.0):
    ax.add_patch(
        FancyArrowPatch(
            pos[p],
            pos[q],
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>",
            mutation_scale=16,
            color=cor,
            linestyle=ls,
            lw=lw,
            shrinkA=19,
            shrinkB=19,
            zorder=2,
        )
    )


def pacote(ax, sinal, lw=2.0):
    """Arco do pacote externo: O -> T_k, por cima (A) ou por baixo (B), sem cruzar rótulos."""
    y_t = 1.1 * sinal
    caminho = Path(
        [(0.05, 0.47 * sinal), (0.15, 4.15 * sinal), (7.1, 4.15 * sinal), (9.35, y_t + 0.45 * sinal)],
        [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4],
    )
    ax.add_patch(FancyArrowPatch(path=caminho, arrowstyle="-|>", mutation_scale=16, color=GREEN, lw=lw, zorder=1))


def desenhar(solucao=False):
    fig, ax = plt.subplots(figsize=(10.2, 5.8), facecolor="white")
    base(ax)
    lw = (lambda v: 1.5 + 0.18 * v) if solucao else (lambda v: 2.0)
    res = resolver_lp(**BASE) if solucao else None
    f = res["fluxo"] if solucao else None
    soma_int = lambda s: (f[0]["interno"][s] + f[1]["interno"][s]) if solucao else 0.0
    soma_fr = lambda s: (f[0]["freelancer"][s] + f[1]["freelancer"][s]) if solucao else 0.0

    arco(ax, "O", "Pl", -0.36, NAVY, lw=lw(soma_int(0)) if solucao else 2.0)
    arco(ax, "Pl", "D", -0.36, NAVY, lw=lw(soma_int(1)) if solucao else 2.0)
    arco(ax, "O", "Pl", 0.36, ORANGE, "--", lw=lw(soma_fr(0)) if solucao else 2.0)
    arco(ax, "Pl", "D", 0.36, ORANGE, "--", lw=lw(soma_fr(1)) if solucao else 2.0)
    arco(ax, "D", "TA", 0.0, GREY)
    arco(ax, "D", "TB", 0.0, GREY)
    pacote(ax, +1, lw=lw(f[0]["pacote"]) if solucao else 2.0)
    pacote(ax, -1, lw=lw(f[1]["pacote"]) if solucao else 2.0)

    if not solucao:
        ax.text(1.70, 0.92, "Interno\n$u$=25 h, $c$=2", ha="center", va="bottom", fontsize=9.5, color=NAVY)
        ax.text(4.80, 0.92, "Interno\n$u$=20 h, $c$=3", ha="center", va="bottom", fontsize=9.5, color=NAVY)
        ax.text(1.70, -0.92, "Freelancer\n$c_A$=5, $c_B$=7", ha="center", va="top", fontsize=9.5, color=ORANGE)
        ax.text(4.80, -0.92, "Freelancer\n$c_A$=6, $c_B$=8", ha="center", va="top", fontsize=9.5, color=ORANGE)
        ax.text(4.60, 3.65, "Pacote externo, Jogo A: $p_A$ = 9 u.m./h", ha="center", va="bottom", fontsize=9.5, color=GREEN)
        ax.text(4.60, -3.65, "Pacote externo, Jogo B: $p_B$ = 13 u.m./h", ha="center", va="top", fontsize=9.5, color=GREEN)
        ax.text(-0.65, 0, "oferta\nA: +20 h\nB: +15 h", ha="right", va="center", fontsize=9)
        ax.text(10.45, 1.1, "A: −20 h", va="center", fontsize=9)
        ax.text(10.45, -1.1, "B: −15 h", va="center", fontsize=9)
        ax.plot([], [], color=NAVY, lw=2, label="Interno (capacidade compartilhada)")
        ax.plot([], [], color=ORANGE, lw=2, ls="--", label="Freelancer")
        ax.plot([], [], color=GREEN, lw=2, label="Pacote externo (pula as duas etapas)")
        ax.legend(loc="lower center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.05))
        nome = "fig_rede_pacote.png"
    else:
        tot = res["custo"]
        ax.text(
            1.70,
            0.92,
            f"Interno {soma_int(0):.0f}/25 h\nA = {f[0]['interno'][0]:.0f} · B = {f[1]['interno'][0]:.0f}",
            ha="center",
            va="bottom",
            fontsize=9.5,
            color=NAVY,
        )
        ax.text(
            4.80,
            0.92,
            f"Interno {soma_int(1):.0f}/20 h\nA = {f[0]['interno'][1]:.0f} · B = {f[1]['interno'][1]:.0f}",
            ha="center",
            va="bottom",
            fontsize=9.5,
            color=NAVY,
        )
        ax.text(
            1.70,
            -0.92,
            f"Freelancer\nA = {f[0]['freelancer'][0]:.0f} · B = {f[1]['freelancer'][0]:.0f}",
            ha="center",
            va="top",
            fontsize=9.5,
            color=ORANGE,
        )
        ax.text(
            4.80,
            -0.92,
            f"Freelancer\nA = {f[0]['freelancer'][1]:.0f} · B = {f[1]['freelancer'][1]:.0f}",
            ha="center",
            va="top",
            fontsize=9.5,
            color=ORANGE,
        )
        ax.text(4.60, 3.65, f"Pacote externo, Jogo A: {f[0]['pacote']:.0f} h", ha="center", va="bottom", fontsize=9.5, color=GREEN)
        rot_b = (
            f"Pacote externo, Jogo B: {f[1]['pacote']:.0f} h (não usado)"
            if f[1]["pacote"] < 1e-6
            else f"Pacote externo, Jogo B: {f[1]['pacote']:.0f} h"
        )
        ax.text(4.60, -3.65, rot_b, ha="center", va="top", fontsize=9.5, color=GREEN)
        ax.text(11.3, -3.45, f"Custo total mínimo:\nZ = {tot:.0f} u.m.", ha="right", va="center", fontsize=11, fontweight="bold", color=NAVY)
        nome = "fig_solucao_pacote.png"

    fig.savefig(nome, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("salvo", nome)


if __name__ == "__main__":
    desenhar(False)
    desenhar(True)
