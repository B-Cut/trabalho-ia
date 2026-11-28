import glob
import os
import re
import sys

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

# --------------------------------------------------------------------------- #
# Carregamento
# --------------------------------------------------------------------------- #

def carregar_csv():
    """Le todos os resultados_<maze_size>_<algoritmo>.csv e devolve um DataFrame
    unico em formato longo: (maze_size, algoritmo, maze, ref_mov, mov, exp, ger, fmax, ok)."""
    pasta = os.path.abspath("./csv")
    
    arquivos = [os.path.join(pasta, file) for file in os.listdir(pasta) if file.endswith(".csv")]

    registros = []
    for caminho in arquivos:
        nome = os.path.basename(caminho)
        _, maze_size, algoritmo = nome[:-4].split("_")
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

def gap(dados):
    """Diferenca em movimentos entre a solucao encontrada e a otima (ref).
    Mov = 'falhou' vira NaN aqui (tratado a parte como fracasso)."""
    mov_num = pd.to_numeric(dados["mov"], errors="coerce")
    return mov_num - dados["ref_mov"]


def resumir(grupo):
    """Metricas de consolidacao para um grupo (algoritmo x maze_size)."""
    g = gap(grupo)
    falhou = (grupo["mov"] == "falhou").sum()
    n = len(grupo)
    fora = {
        "n_labirintos": n,
        "sucesso_pct": 100.0 * (n - falhou) / n if n else float("nan"),
        "falhas": falhou,
        "corretos_pct": 100.0 * (grupo["ok"] == "OK").sum() / n if n else float("nan"),
        "mov_media": grupo.loc[g.notna(), "mov"].mean(),
        "gap_medio": g.mean(),
        "gap_mediano": g.median(),
        "gap_max": g.max(),
        "exp_mediana": grupo["exp"].median(),
        "exp_p90": grupo["exp"].quantile(0.90),
        "exp_max": grupo["exp"].max(),
        "ger_mediana": grupo["ger"].median(),
        "ger_total": grupo["ger"].sum(),
        "fmax_mediana": grupo["fmax"].median(),
        "fmax_p90": grupo["fmax"].quantile(0.90),
        "fmax_max": grupo["fmax"].max(),
    }
    return pd.Series(fora)


def razoes_geometricas(dados):
    """Razao geometrica (por labirinto, pareado) de exp e fmax entre pares
    de algoritmos dentro de cada maze_size — metrica robusta a outliers."""
    pares = [("astar", "bfs"), ("astar_p", "astar"), ("dfs", "bfs")]
    linhas = []
    for (tamanho, subdf) in dados.groupby("maze_size"):
        pivot = subdf.pivot_table(index="maze",
                                  values=["exp", "fmax"],
                                  columns="algoritmo",
                                  aggfunc="first")
        for a, b in pares:
            if a in pivot["exp"].columns and b in pivot["exp"].columns:
                for metrica in ["exp", "fmax"]:
                    va = pivot[metrica][a].astype(float)
                    vb = pivot[metrica][b].astype(float)
                    mascara = (va > 0) & (vb > 0)
                    if mascara.sum() == 0:
                        continue
                    rg = (va[mascara] / vb[mascara]).apply(
                        lambda x: x if x > 0 else float("nan")).pow(1)
                    # media geometrica dos log-ratios
                    import math
                    lg = (va[mascara] / vb[mascara]).apply(math.log).mean()
                    linhas.append({
                        "maze_size": tamanho,
                        "par": f"{a}/{b}",
                        "metrica": metrica,
                        "razao_geo": math.exp(lg),
                        "n_pares": int(mascara.sum()),
                    })
    return pd.DataFrame(linhas)


# --------------------------------------------------------------------------- #
# Graficos (opcionais)
# --------------------------------------------------------------------------- #

def gerar_graficos(conso, pasta):
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib nao instalado — graficos ignorados.")
        return

    ordem_alg = [a for a in ALGORITMOS_CONHECIDOS if a in conso.index.get_level_values("algoritmo")]

    for metrica, titulo, arq_saida in [
        ("exp_mediana", "Mediana de nos expandidos", "grafico_expandidos.png"),
        ("fmax_mediana", "Mediana da fila maxima (memoria)", "grafico_fmax.png"),
        ("gap_mediano", "Gap mediano vs solucao otima", "grafico_gap.png"),
    ]:
        fig, ax = plt.subplots(figsize=(8, 5))
        for alg in ordem_alg:
            sub = conso.xs(alg, level="algoritmo")[metrica]
            ax.plot(sub.index, sub.values, marker="o", label=ROTULOS.get(alg, alg))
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

    print("=== SANIDADE ===")
    # invariantes esperados pela teoria
    mov_num = pd.to_numeric(dados["mov"], errors="coerce")
    dfs_menor_que_ref = (dados.query("algoritmo == 'dfs'")
                         .assign(g=gap)
                         .query("g.notna() and g < 0"))
    if len(dfs_menor_que_ref):
        print(f"  ATENCAO: DFS encontrou caminho mais curto que o otimo em "
              f"{len(dfs_menor_que_ref)} labirintos — verificar implementacao/instrumentacao.")
    bfs_curtos = (dados.query("algoritmo == 'bfs'")
                  .assign(g=gap)
                  .query("g.notna() and g < 0"))
    if len(bfs_curtos):
        print(f"  ATENCAO: BFS abaixo da referencia otima em {len(bfs_curtos)} labirintos "
              f"— verificar geracao de ref ou leitura de CSV.")
    print("  (sem avisos acima = invariantes ok)\n")

    print("=== METRICAS POR ALGORITMO x TAMANHO ===")
    conso = (dados.groupby(["maze_size", "algoritmo"])
                  .apply(resumir, include_groups=False))
    with pd.option_context("display.width", 200,
                           "display.max_columns", None,
                           "display.float_format", "{:.2f}".format):
        print(conso.to_string(), "\n")

    # reordena com rotulos amigaveis e grava
    conso_out = conso.reset_index()
    conso_out["algoritmo_rotulo"] = conso_out["algoritmo"].map(ROTULOS).fillna(conso_out["algoritmo"])
    saida_conso = os.path.join(args.pasta, "analise_consolidada.csv")
    conso_out.to_csv(saida_consa := saida_conso, index=False)
    print(f"  consolidado salvo em: {saida_consa}\n")

    print("=== RAZOES GEOMETRICAS (pareado por labirinto) ===")
    raz = razoes_geometricas(dados)
    if not raz.empty:
        with pd.option_context("display.width", 200,
                               "display.float_format", "{:.3f}".format):
            print(raz.to_string(index=False), "\n")
        raz.to_csv(os.path.join(args.pasta, "razoes_geometricas.csv"), index=False)

    print("=== DIVERGENCIAS (ok = DIF) ===")
    dif = dados[dados["ok"] == "DIF"]
    print(f"  {len(dif)} linhas com desvio em relacao a referencia\n")
    dif.to_csv(os.path.join(args.pasta, "divergencias.csv"), index=False)
    if len(dif):
        resumo_dif = (dif.groupby(["maze_size", "algoritmo"])
                          .agg(n_div=("maze", "count"),
                               gap_medio=("gap", "mean") if "gap" in dif else ("mov", "count")))
        print(resumo_dif, "\n")

    print("=== GRAFICOS ===")
    gerar_graficos(conso, args.pasta)


if __name__ == "__main__":
    main()
