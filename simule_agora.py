"""
STUDIO OPS: painel interativo (Dash) para experimentar o modelo do artigo.

Usa o mesmo núcleo do repositório (modelo.py, solver HiGHS), reproduzindo os
números exatos do artigo (incluindo iterações do solver, regras R1, R2 e R3 e
as duas faixas de preço do pacote).

Uso:  python simule_agora.py      e abra  http://127.0.0.1:8050  no navegador
"""
import time
import numpy as np
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, ctx, dcc, html

from modelo import (
    gerar_cenario,
    regra_etapa_com_pacote,
    regra_realocacao,
    regra_sem_pacote,
    resolver_lp,
)

SEM_PACOTE = 1e6          # preço "infinito": equivale a não ter pacote
REAIS_POR_UM = 20         # 1 u.m. = R$ 20 (calibração do artigo)
TOL_GAP_PCT = 1e-4
COR = dict(
    interno="#22d3ee",
    freelancer="#fbbf24",
    pacote="#4ade80",
    r1="#a78bfa",
    r2="#f472b6",
    r3="#38bdf8",
)

# id, rótulo, valor da instância base
CAMPOS = [
    ("dA", "Demanda Jogo A (h)", 20),
    ("dB", "Demanda Jogo B (h)", 15),
    ("u1", "Equipe interna, etapa 1 (h)", 25),
    ("u2", "Equipe interna, etapa 2 (h)", 20),
    ("ci1", "Custo interno, etapa 1", 2),
    ("ci2", "Custo interno, etapa 2", 3),
    ("fA1", "Freelancer A, etapa 1", 5),
    ("fA2", "Freelancer A, etapa 2", 6),
    ("fB1", "Freelancer B, etapa 1", 7),
    ("fB2", "Freelancer B, etapa 2", 8),
    ("pA", "Pacote externo, Jogo A", 9),
    ("pB", "Pacote externo, Jogo B", 13),
]
IDS = [c[0] for c in CAMPOS]
BASE = [c[2] for c in CAMPOS]

# Cenários ilustrativos (premissas do grupo): ordem = IDS
PRESETS = [
    ("Indie · escopo menor", "≈ 40–90 h por etapa", [
        ("Puzzle 2D + Plataforma", [80, 60, 100, 80, 2, 3, 5, 6, 6, 7, 9, 11],
         "Pacote compensa só para o Jogo A (40 h). R2 e R3 acertam o ótimo; R1 perde 8,7%."),
        ("Jam estendida", [40, 40, 70, 50, 2, 3, 5, 6, 5, 6, 12, 12],
         "Pacote caro demais: não é usado e a regra R1 (sem pacote) já é ótima."),
        ("Visual novel + Roguelite", [90, 50, 100, 100, 2, 3, 5, 7, 5, 8, 9, 9],
         "O pacote compensa para um dos jogos (40 h; há empate entre os dois). Todas as três regras simples perdem 14%."),
    ]),
    ("Indie · escopo moderado", "≈ 300–500 h por etapa", [
        ("Metroidvania + Tower defense", [400, 300, 450, 350, 2, 3, 5, 7, 6, 8, 10, 13],
         "Pacote só para o Jogo A (250 h). R2 e R3 acertam o ótimo; R1 perde 9,7%."),
        ("Survival coop + Card game", [400, 300, 360, 300, 2, 3, 5, 7, 4, 5, 11, 6],
         "Equipe interna escassa: o Jogo B vai inteiro ao pacote (300 h) e o Jogo A envia 40 h. R2 e R3 acertam o ótimo; R1 perde 22%."),
        ("RPG tático + Corrida arcade", [460, 490, 490, 650, 2, 3, 6, 7, 5, 9, 9, 10],
         "Pacote só para o Jogo A (300 h). Todas as três regras simples perdem 14%."),
    ]),
    ("Indie · escala AAA", "≈ 2.000–6.000 h por etapa", [
        ("Mundo aberto + Soulslike", [2100, 2100, 3200, 2900, 3, 4, 9, 10, 6, 7, 17, 9],
         "Pacote só para o Jogo B (1.300 h). R2 e R3 acertam o ótimo; R1 perde 13,4%."),
        ("Shooter online + RPG de ação", [2400, 2100, 2300, 2300, 3, 4, 9, 10, 6, 10, 17, 11],
         "Equipe interna esgotada: o Jogo B vai inteiro ao pacote (2.100 h) e o Jogo A envia 100 h. R2 e R3 acertam o ótimo; R1 perde 26,2%."),
        ("RPG cinematográfico + Simulador", [5700, 2800, 6000, 5500, 3, 4, 9, 8, 7, 10, 11, 14],
         "Pacote só para o Jogo A (2.500 a 3.000 h; há soluções equivalentes). Todas as três regras simples perdem 14%."),
    ]),
]
FLAT = [p for _, _, itens in PRESETS for p in itens]


# ------------------------------------------------------------------ lógica (testável sem a interface)
def num(v):
    try:
        return max(0.0, float(v))
    except (TypeError, ValueError):
        return 0.0


def calcular(vals, pacote_ligado):
    d = np.array([num(vals[0]), num(vals[1])])
    u = np.array([num(vals[2]), num(vals[3])])
    c_int = np.array([num(vals[4]), num(vals[5])])
    c_fr = np.array([[num(vals[6]), num(vals[7])], [num(vals[8]), num(vals[9])]])
    p = np.array([num(vals[10]), num(vals[11])]) if pacote_ligado else np.array([SEM_PACOTE] * 2)
    if (d <= 0).any():
        return None
    ot = resolver_lp(d, u, c_int, c_fr, p, usar_pacote=pacote_ligado)
    sem = resolver_lp(d, u, c_int, c_fr, p, usar_pacote=False)["custo"]
    return dict(
        d=d,
        ot=ot,
        sem=sem,
        r1=regra_sem_pacote(d, u, c_int, c_fr, p),
        r2=regra_etapa_com_pacote(d, u, c_int, c_fr, p),
        r3=regra_realocacao(d, u, c_int, c_fr, p),
        ligado=pacote_ligado,
    )


def experimento(K, S, n, faixa=(0.6, 1.1), semente=2026):
    rng = np.random.default_rng(semente)
    g1, g2, g3, nits, tempos = [], [], [], [], []
    pac = misto = 0
    for _ in range(n):
        d, u, ci, cf, p = gerar_cenario(rng, K, S, faixa=faixa)
        t0 = time.perf_counter()
        ot = resolver_lp(d, u, ci, cf, p)
        tempos.append((time.perf_counter() - t0) * 1000.0)
        nits.append(ot["nit"])
        z = ot["custo"]
        g1.append(100.0 * (regra_sem_pacote(d, u, ci, cf, p) - z) / z)
        g2.append(100.0 * (regra_etapa_com_pacote(d, u, ci, cf, p) - z) / z)
        g3.append(100.0 * (regra_realocacao(d, u, ci, cf, p) - z) / z)
        usados = [v > 1e-6 for v in ot["pacote"]]
        pac += any(usados)
        misto += any(usados) and not all(usados)
    g1, g2, g3 = np.array(g1), np.array(g2), np.array(g3)
    return dict(
        g1=g1,
        g2=g2,
        g3=g3,
        pac=100.0 * pac / n,
        misto=100.0 * misto / n,
        ok2=100.0 * np.mean(g2 <= TOL_GAP_PCT),
        ok3=100.0 * np.mean(g3 <= TOL_GAP_PCT),
        nit_med=float(np.mean(nits)),
        n=n,
        K=K,
        S=S,
        faixa=faixa,
        ms=float(np.mean(tempos)),
    )


# ------------------------------------------------------------------ componentes visuais
def card(titulo, valor, extra="", cor="#ffffff"):
    return html.Div(
        className="card",
        children=[
            html.Small(titulo),
            html.Div(valor, className="num", style={"color": cor}),
            html.Em(extra),
        ],
    )


def fmt(v):
    if abs(v) < 1e5:
        return f"{v:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".").rstrip("0").rstrip(",")
    return f"{v:,.0f}".replace(",", ".")


def figura_jogo(r, k):
    f = r["ot"]["fluxo"][k]
    nome = "AB"[k]
    fig = go.Figure()
    series = [
        ("Equipe interna", COR["interno"], f["interno"] + [0]),
        ("Freelancer", COR["freelancer"], f["freelancer"] + [0]),
        ("Pacote externo", COR["pacote"], [0, 0, f["pacote"]]),
    ]
    for nm, cor, xs in series:
        xs = [x if x > 1e-6 else 0 for x in xs]
        fig.add_trace(
            go.Bar(
                name=nm,
                y=["Etapa 1", "Etapa 2", "Pacote"],
                x=xs,
                orientation="h",
                marker_color=cor,
                marker_line=dict(color="#0f172a", width=2),
                text=[fmt(x) if x > 0 else "" for x in xs],
                textposition="inside",
                insidetextanchor="middle",
                textfont=dict(color="#04101c", size=13),
                hovertemplate="%{y}: %{x:.1f} h<extra>" + nm + "</extra>",
            )
        )
    fig.update_layout(
        barmode="stack",
        height=200,
        margin=dict(l=70, r=10, t=34, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#0f172a",
        font=dict(color="#e6edf7"),
        showlegend=(k == 0),
        legend=dict(orientation="h", x=1, xanchor="right", y=1.22, traceorder="normal"),
        title=dict(text=f"Jogo {nome} · {fmt(r['d'][k])} h", x=0, font=dict(size=14)),
        xaxis=dict(range=[0, r["d"][k] * 1.02], gridcolor="#334155"),
        yaxis=dict(autorange="reversed"),
    )
    return fig


# ------------------------------------------------------------------ app
CSS = """
html{background:#0f172a;color-scheme:dark}
label{color:#e6edf7}
#pacote,#pacote *{color:#e6edf7!important}
input[type=checkbox]{accent-color:#22d3ee}
body{margin:0;background:radial-gradient(900px 400px at 15% -10%,#1e3a5f55,transparent),radial-gradient(700px 400px at 100% 0,#5a145a40,transparent),#0f172a;color:#e6edf7;font:15px/1.5 "Segoe UI",system-ui,sans-serif;min-height:100vh}
.wrap{max-width:1120px;margin:0 auto;padding:18px 16px 40px}
h1,.num,h2{font-family:Orbitron,"Segoe UI",system-ui,sans-serif}
h1{margin:0;font-size:26px;letter-spacing:.08em;color:#22d3ee;text-shadow:0 0 14px #22d3ee88}.sub{color:#a9b8d4;margin:2px 0 14px}
h2{font-size:13px;letter-spacing:.12em;color:#f472b6;margin:0 0 12px;text-transform:uppercase}
.panel{background:#1e293b;border:1px solid #334155;border-radius:12px;padding:16px;margin-bottom:16px}
.grid{display:grid;grid-template-columns:330px 1fr;gap:16px}@media(max-width:820px){.grid{grid-template-columns:1fr}}
.f{display:grid;grid-template-columns:1fr 90px;gap:6px 10px;align-items:center;margin-bottom:6px}.f label{color:#a9b8d4;font-size:13px}
input[type=number]{width:100%;box-sizing:border-box;background:#0f172a;color:#e6edf7;border:1px solid #334155;border-radius:6px;padding:6px 8px;font:inherit}
input:focus{outline:1px solid #22d3ee}
.btn,.nav button{background:transparent;color:#e6edf7;border:1px solid #334155;border-radius:8px;padding:9px 16px;font:600 14px "Segoe UI",sans-serif;cursor:pointer}
.nav{display:flex;gap:8px;margin-bottom:16px}.nav .on,.btn{border-color:#22d3ee;color:#22d3ee;box-shadow:0 0 10px #22d3ee33}
.btn:hover,.nav button:hover{background:#22d3ee14}
.pg{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}@media(max-width:820px){.pg{grid-template-columns:1fr}}
.pg h4{margin:0 0 6px;font:600 12px "Segoe UI",sans-serif;letter-spacing:.08em;text-transform:uppercase}.pg h4 small{display:block;color:#a9b8d4;text-transform:none;letter-spacing:0;font-weight:400}
.pb{display:block;width:100%;text-align:left;margin-bottom:6px;background:#162033;color:#e6edf7;border:1px solid #334155;border-radius:8px;padding:8px 10px;font:600 13px "Segoe UI",sans-serif;cursor:pointer}
.pb:hover{border-color:#22d3ee}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px;margin-bottom:14px}
.card{background:#162033;border:1px solid #334155;border-radius:10px;padding:10px 12px}.card small{color:#a9b8d4;display:block;font-size:12px}
.card .num{font-size:21px}.card em{font-style:normal;color:#a9b8d4;font-size:12px}
.note{color:#a9b8d4;font-size:13px;margin:10px 0 0}.ctl{display:flex;gap:14px;flex-wrap:wrap;align-items:end;margin-bottom:14px}.ctl label{display:block;color:#a9b8d4;font-size:12px;margin-bottom:4px}
"""
app = Dash(__name__, title="STUDIO OPS — Fluxo Multi-Commodity", suppress_callback_exceptions=True)
app.index_string = (
    "<!DOCTYPE html><html lang='pt-BR'><head>{%metas%}<title>{%title%}</title>{%favicon%}{%css%}"
    "<link rel='stylesheet' href='https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&display=swap'>"
    "<style>" + CSS + "</style></head><body>{%app_entry%}<footer>{%config%}{%scripts%}{%renderer%}</footer></body></html>"
)

app.layout = html.Div(
    className="wrap",
    children=[
        html.H1("STUDIO OPS"),
        html.P("Alocação de equipe interna, freelancers e pacote externo · fluxo multi-commodity", className="sub"),
        html.Div(
            className="nav",
            children=[
                html.Button("Simulador", id="t1", className="on"),
                html.Button("Experimento", id="t2"),
            ],
        ),
        html.Div(
            id="aba-sim",
            children=[
                html.Div(
                    className="panel",
                    children=[
                        html.H2("Cenários prontos"),
                        html.Div(
                            className="pg",
                            children=[
                                html.Div(
                                    [html.H4([t, html.Small(sc)])]
                                    + [
                                        html.Button(nome, id=f"pb-{FLAT.index((nome, v, nota))}", className="pb")
                                        for nome, v, nota in itens
                                    ]
                                )
                                for t, sc, itens in PRESETS
                            ],
                        ),
                        html.P(
                            "Cenários ilustrativos (premissas do grupo), em escalas de horas crescentes. Escolha um para carregar os parâmetros.",
                            id="pnote",
                            className="note",
                        ),
                    ],
                ),
                html.Div(
                    className="grid",
                    children=[
                        html.Div(
                            className="panel",
                            children=[html.H2("Parâmetros")]
                            + [
                                html.Div(
                                    className="f",
                                    children=[
                                        html.Label(l, htmlFor=i),
                                        dcc.Input(id=i, type="number", value=v, min=0, step="any"),
                                    ],
                                )
                                for i, l, v in CAMPOS
                            ]
                            + [
                                dcc.Checklist(
                                    id="pacote",
                                    options=[{"label": " Pacote externo disponível", "value": "on"}],
                                    value=["on"],
                                    style={"margin": "8px 0"},
                                ),
                                html.Button("Restaurar instância base", id="rst", className="btn"),
                                html.P(
                                    f"Custos em u.m. por hora (1 u.m. = R$ {REAIS_POR_UM}). O pacote cobre as duas etapas e não usa a equipe interna.",
                                    className="note",
                                ),
                            ],
                        ),
                        html.Div(
                            className="panel",
                            children=[
                                html.H2("Resultado ótimo"),
                                html.Div(id="cards", className="cards"),
                                dcc.Graph(id="gA", config={"displayModeBar": False}),
                                dcc.Graph(id="gB", config={"displayModeBar": False}),
                                html.P(id="msg", className="note"),
                            ],
                        ),
                    ],
                ),
            ],
        ),
        html.Div(
            id="aba-exp",
            style={"display": "none"},
            children=[
                html.Div(
                    className="panel",
                    children=[
                        html.H2("Experimento: solução exata × regras simples"),
                        html.Div(
                            className="ctl",
                            children=[
                                html.Div([
                                    html.Label("Tamanho (jogos × etapas)"),
                                    dcc.RadioItems(
                                        id="sz",
                                        value="2,2",
                                        inline=True,
                                        inputStyle={"marginRight": "6px"},
                                        labelStyle={"marginRight": "14px"},
                                        options=[{"label": f"{k} × {s}", "value": f"{k},{s}"} for k, s in [(2, 2), (5, 3), (10, 5), (20, 8)]],
                                    ),
                                ]),
                                html.Div([
                                    html.Label("Faixa do pacote"),
                                    dcc.RadioItems(
                                        id="faixa",
                                        value="0.6,1.1",
                                        inline=True,
                                        inputStyle={"marginRight": "6px"},
                                        labelStyle={"marginRight": "14px"},
                                        options=[
                                            {"label": "60–110% (base)", "value": "0.6,1.1"},
                                            {"label": "80–150% (ampla)", "value": "0.8,1.5"},
                                        ],
                                    ),
                                ]),
                                html.Div([
                                    html.Label("Cenários"),
                                    dcc.Input(id="nn", type="number", value=200, min=10, max=1000, step=10),
                                ]),
                                html.Button("▶ Rodar", id="run", className="btn"),
                            ],
                        ),
                        dcc.Loading(
                            type="dot",
                            color="#22d3ee",
                            children=[
                                html.Div(id="ecards", className="cards"),
                                dcc.Graph(id="egraf", config={"displayModeBar": False}),
                            ],
                        ),
                        html.P(
                            "R1 ignora o pacote e aloca a equipe interna etapa por etapa. R2 decide quanto mandar ao pacote sem realocar "
                            "a equipe liberada. R3 repete R2 realocando a equipe liberada. Semente 2026, reproduzindo os scripts do artigo.",
                            className="note",
                        ),
                    ],
                )
            ],
        ),
    ],
)


@app.callback(
    Output("aba-sim", "style"),
    Output("aba-exp", "style"),
    Output("t1", "className"),
    Output("t2", "className"),
    Input("t1", "n_clicks"),
    Input("t2", "n_clicks"),
)
def trocar_aba(_a, _b):
    exp = ctx.triggered_id == "t2"
    return (
        {"display": "none" if exp else "block"},
        {"display": "block" if exp else "none"},
        "" if exp else "on",
        "on" if exp else "",
    )


@app.callback(
    [Output(i, "value") for i in IDS] + [Output("pacote", "value"), Output("pnote", "children")],
    [Input(f"pb-{i}", "n_clicks") for i in range(len(FLAT))] + [Input("rst", "n_clicks")],
    prevent_initial_call=True,
)
def carregar_preset(*_):
    t = ctx.triggered_id
    if t == "rst" or t is None:
        return BASE + [["on"], "Instância base do artigo restaurada."]
    nome, v, nota = FLAT[int(t.split("-")[1])]
    return v + [["on"], html.Span([html.B(nome), " · " + nota])]


@app.callback(
    Output("cards", "children"),
    Output("gA", "figure"),
    Output("gB", "figure"),
    Output("msg", "children"),
    [Input(i, "value") for i in IDS] + [Input("pacote", "value")],
)
def atualizar(*args):
    vals, ligado = args[:-1], bool(args[-1])
    vazio = go.Figure().update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=60)
    try:
        r = calcular(vals, ligado)
    except RuntimeError as err:
        return [], vazio, vazio, f"Erro no solver: {err}"
    if r is None:
        return [], vazio, vazio, "Informe demandas maiores que zero."
    z = r["ot"]["custo"]
    gap = lambda x: f"{100.0 * (x - z) / z:.1f}% acima do ótimo" if z > 1e-9 else "0,0% acima do ótimo"
    cards = [
        card("Custo ótimo Z", fmt(z), f"≈ R$ {z * REAIS_POR_UM:,.0f} · {r['ot']['nit']} it.".replace(",", ".")),
        card("Economia do pacote", fmt(r["sem"] - z) if ligado else "—", f"sem pacote: {fmt(r['sem'])}", COR["pacote"]),
        card("Regra R1", fmt(r["r1"]), gap(r["r1"]), COR["r1"]),
        card("Regra R2", fmt(r["r2"]), gap(r["r2"]), COR["r2"]),
        card("Regra R3", fmt(r["r3"]), gap(r["r3"]), COR["r3"]),
        card("Preço-sombra, etapa 1", fmt(-r["ot"]["duais"][0]), "u.m. por hora interna extra", COR["interno"]),
        card("Preço-sombra, etapa 2", fmt(-r["ot"]["duais"][1]), "u.m. por hora interna extra", COR["interno"]),
    ]
    if not ligado:
        msg = "Sem pacote, as etapas são independentes e a regra R1 já é exata."
    elif r["ot"]["usa_pacote"]:
        msg = "O ótimo manda horas ao pacote, o que acopla as duas etapas: nenhuma regra por etapa garante o ótimo."
    else:
        msg = "Com estes preços o pacote não compensa para nenhum jogo."
    return cards, figura_jogo(r, 0), figura_jogo(r, 1), msg


@app.callback(
    Output("ecards", "children"),
    Output("egraf", "figure"),
    Input("run", "n_clicks"),
    State("sz", "value"),
    State("faixa", "value"),
    State("nn", "value"),
)
def rodar(_n, sz, faixa_str, nn):
    K, S = map(int, sz.split(","))
    faixa = tuple(map(float, faixa_str.split(",")))
    n = int(min(1000, max(10, num(nn) or 200)))
    e = experimento(K, S, n, faixa=faixa)
    cards = [
        card("Pacote usado no ótimo", f"{e['pac']:.1f}%"),
        card("R2 acerta o ótimo", f"{e['ok2']:.1f}%", cor=COR["r2"]),
        card("R3 acerta o ótimo", f"{e['ok3']:.1f}%", cor=COR["r3"]),
        card("Pior caso R1 / R2 / R3", f"{e['g1'].max():.1f}%", f"R2: {e['g2'].max():.1f}% · R3: {e['g3'].max():.1f}%", COR["r1"]),
        card("Iterações HiGHS", f"{e['nit_med']:.1f}", f"média ({K}×{S})", COR["interno"]),
        card("Tempo do LP", f"{e['ms']:.1f} ms", f"por cenário ({K}×{S})"),
    ]
    medias = [e["g1"].mean(), e["g2"].mean(), e["g3"].mean()]
    fig = go.Figure(
        go.Bar(
            x=medias,
            y=["R1 (sem pacote)", "R2 (etapa + pacote)", "R3 (com realocação)"],
            orientation="h",
            marker_color=[COR["r1"], COR["r2"], COR["r3"]],
            text=[f"{v:.2f}%" for v in medias],
            textposition="outside",
        )
    )
    rot_faixa = f"{int(faixa[0] * 100)}–{int(faixa[1] * 100)}%"
    fig.update_layout(
        title=dict(text=f"Gap médio sobre o ótimo · {n} cenários {K}×{S} (pacote {rot_faixa})", x=0, font=dict(size=14)),
        height=240,
        margin=dict(l=155, r=50, t=40, b=30),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#0f172a",
        font=dict(color="#e6edf7"),
        xaxis=dict(gridcolor="#334155", ticksuffix="%", range=[0, max(max(medias), 1.0) * 1.25]),
        yaxis=dict(autorange="reversed"),
    )
    return cards, fig


if __name__ == "__main__":
    app.run(debug=False, port=8050)
