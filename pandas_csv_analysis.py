import os
import sys
import math
import pandas as pd

# --------------------------------------------------------------------------- #
# Configuracao
# --------------------------------------------------------------------------- #
COLUNAS_ESPERADAS = ["maze", "ref_mov", "mov", "exp", "ger", "fmax", "ok"]
ALGORITMOS_CONHECIDOS = ["bfs", "dfs", "astar", "astar_p"]
ROTULOS = {
    "bfs": "BFS",
    "dfs": "DFS",
    "astar": "A*",
    "astar_p": "A* Ponderado",
}

INPUT_CSV_DIR = os.path.abspath("./csv")
OUTPUT_DIR = os.path.abspath("./out")

if not os.path.exists(INPUT_CSV_DIR):
    print(f"Pasta contendo os .csv de entrada \"{INPUT_CSV_DIR}\" não existe" )
    exit(1)
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

# --------------------------------------------------------------------------- #
# Carregamento
# --------------------------------------------------------------------------- #

def carregar_csv():
    """Le todos os resultados_<maze_size>_<algoritmo>.csv e devolve um DataFrame
    unico em formato longo: (maze_size, algoritmo, maze, ref_mov, mov, exp, ger, fmax, ok)."""
    arquivos = [os.path.join(INPUT_CSV_DIR, file) for file in os.listdir(INPUT_CSV_DIR) if file.endswith(".csv")]
    if len(arquivos) == 0:
        raise ValueError("Nenhum arquivo CSV encontrado no caminho: " + INPUT_CSV_DIR)
    registros = []
    for caminho in arquivos:
        nome = os.path.basename(caminho)
        nome_split = nome[:-4].split("_")
        maze_size = "_".join(nome_split[1:-1])
        algoritmo = nome_split[-1]
        df = pd.read_csv(caminho)

        colunas_necessarias = {"maze", "ref_mov", "mov",
                               "exp", "ger",
                               "fmax", "ok"}
        parte = df[COLUNAS_ESPERADAS].copy()
        parte["maze_size"] = maze_size
        parte["algoritmo"] = algoritmo
        registros.append(parte)
        print(f"  carregado: {nome} ({len(parte)} linhas)")


    dados = pd.concat(registros, ignore_index=True)
    # garante ordem logica dos tamanhos (5x5 < 7x7 < 9x9)
    dados["_ordem"] = dados["maze_size"].str.extract(r"(\d+)").astype(float)
    dados = dados.sort_values("_ordem").drop(columns="_ordem")
    return dados


# --------------------------------------------------------------------------- #
# Metricas
# --------------------------------------------------------------------------- #

def adicionar_metricas(dados):
    """Colunas derivadas: mov_num (falhou -> NaN), gap = mov - ref,
    fracasso (True onde mov = 'falhou')."""
    d = dados.copy()
    d["mov_num"] = pd.to_numeric(d["mov"], errors="coerce")
    d["gap"] = d["mov_num"] - d["ref_mov"]
    d["fracasso"] = d["mov_num"].isna()
    d["pct_exp_over_mov"] = (d["exp"]/d["mov_num"] - 1)*100
    return d



def resumir(grupo):
    """Metricas de consolidacao para um grupo (algoritmo x maze_size)."""
    n = len(grupo)
    falhou = int(grupo["fracasso"].sum())
    gaps_validos = grupo["gap"].dropna()
    return pd.Series({
        "n_labirintos": n,
        "sucesso_pct": 100.0 * (n - falhou) / n if n else float("nan"),
        "falhas": falhou,
        "corretos_pct": 100.0 * (grupo["ok"] == "OK").sum() / n if n else float("nan"),
        "mov_media": grupo["mov_num"].mean(),
        "gap_medio": gaps_validos.mean(),
        "gap_mediano": gaps_validos.median(),
        "gap_max": gaps_validos.max(),
        "exp_mediana": grupo["exp"].median(),
        "exp_p90": grupo["exp"].quantile(0.90),
        "exp_max": grupo["exp"].max(),
        "pct_exp_over_mov_mediana": grupo["pct_exp_over_mov"].median(),
        "pct_exp_over_mov_max": grupo["pct_exp_over_mov"].max(),
        "ger_mediana": grupo["ger"].median(),
        "ger_total": grupo["ger"].sum(),
        "fmax_mediana": grupo["fmax"].median(),
        "fmax_p90": grupo["fmax"].quantile(0.90),
        "fmax_max": grupo["fmax"].max(),
    })

# --------------------------------------------------------------------------- #
# Graficos (opcionais)
# --------------------------------------------------------------------------- #

def gerar_graficos(conso, pasta):
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib nao instalado — graficos ignorados.")
        return

    tamanhos = list(conso.index.get_level_values("maze_size").unique())
    algs = [a for a in ALGORITMOS_CONHECIDOS
            if a in conso.index.get_level_values("algoritmo")]

    graficos = [
        ("exp_mediana", "Mediana de nos expandidos", "grafico_expandidos.png"),
        ("fmax_mediana", "Mediana da fila maxima (memoria)", "grafico_fmax.png"),
        ("gap_mediano", "Gap mediano vs solucao otima", "grafico_gap.png"),
    ]
    for metrica, titulo, arq_saida in graficos:
        if metrica not in conso.columns:
            continue
        fig, ax = plt.subplots(figsize=(8, 5))
        for alg in algs:
            sub = conso.xs(alg, level="algoritmo")[metrica]
            ax.plot(tamanhos, [sub.get(t, float("nan")) for t in tamanhos],
                    marker="o", label=ROTULOS.get(alg, alg))
        ax.set_xlabel("Tamanho do labirinto")
        ax.set_ylabel(metrica.replace("_", " "))
        ax.set_title(titulo)
        ax.legend()
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        caminho = os.path.join(pasta, arq_saida)
        fig.savefig(caminho, dpi=150)
        plt.close(fig)
        print(f"  grafico: {caminho}")


# --------------------------------------------------------------------------- #
# Programa principal
# --------------------------------------------------------------------------- #

def main():

    print("=== CARREGAMENTO ===")
    dados = carregar_csv()
    print(f"  {len(dados)} linhas, "
          f"{dados['maze_size'].nunique()} tamanhos, "
          f"{dados['algoritmo'].nunique()} algoritmos\n")

    print("=== SANIDADE (invariantes teoricos) ===")
    dados = adicionar_metricas(dados)
    alertas = 0
    for alg, msg in [("bfs",   "BFS abaixo da referencia otima — verificar geracao de ref/leitura de CSV"),
                     ("dfs",   "DFS encontrou caminho mais curto que o otimo — verificar implementacao"),
                     ("astar", "A* abaixo da referencia otima — verificar implementacao")]:
        violacoes = dados.query("algoritmo == @alg").query("gap.notna() and gap < 0")
        if len(violacoes):
            alertas += 1
            print(f"  ATENCAO ({alg}): {msg} em {len(violacoes)} labirintos.")
    if alertas == 0:
        print("  invariantes ok (nenhum algoritmo abaixo da referencia)\n")

    print("=== METRICAS POR ALGORITMO x TAMANHO ===")
    conso = dados.groupby(["maze_size", "algoritmo"]).apply(resumir)
    with pd.option_context("display.width", 250, "display.max_columns", None,
                           "display.float_format", "{:.2f}".format):
        print(conso, "\n")

    saida_conso = os.path.join(OUTPUT_DIR, "analise_consolidada.csv")
    conso.reset_index().to_csv(saida_conso, index=False)
    print(f"  consolidado salvo em: {saida_conso}\n")

    print("=== DIVERGENCIAS (ok = DIF) ===")
    dif = dados[dados["ok"] == "DIF"].copy()
    print(f"  {len(dif)} linhas com desvio em relacao a referencia\n")
    dif.to_csv(os.path.join(OUTPUT_DIR, "divergencias.csv"), index=False)
    if len(dif):
        resumo_dif = (dif.groupby(["maze_size", "algoritmo"])
                         .agg(n_div=("maze", "count"),
                              gap_medio=("gap", "mean"),
                              gap_mediano=("gap", "median"),
                              gap_max=("gap", "max"),
                              falhas=("fracasso", "sum")))
        with pd.option_context("display.width", 200,
                               "display.float_format", "{:.2f}".format):
            print(resumo_dif, "\n")

    print("=== GRAFICOS ===")
    gerar_graficos(conso, OUTPUT_DIR)


if __name__ == "__main__":
    main()
