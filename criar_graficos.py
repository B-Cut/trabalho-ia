"""
graficar_consolidada.py
=======================
Gera um grafico por familia de metricas a partir de analise_consolidada.csv,
produzido por analisar_resultados.py. Cada algoritmo e uma linha, com paleta
de alto contraste (amigavel a daltonicos, padrao Okabe-Ito intensificado).

Metricas plotadas: todas EXCETO "mov_*", "gap_*", "falhas" e "corretos_pct".
"ger_mediana" e "ger_total" ficam em graficos separados (escalas muito
distintas: media por labirinto vs soma sobre toda a base).

Algoritmos: "bfs", "dfs", "astar", "astarp".

Tamanhos suportados: numericos ("5x5", "7x7", "9x9", "15x15") e variantes
com dificuldade ("15x15_easy", "15x15_medium", "15x15_hard"). A ordenacao no
eixo usa primeiro a dimensao do grid e depois a dificuldade
(s/sem sufixo < easy < medium < hard).

Uso:
    python graficar_consolidada.py [--csv analise_consolidada.csv] [--saida ./graficos]
"""

import argparse
import os
import re

import pandas as pd
import matplotlib.pyplot as plt

# Paleta de alto contraste (Okabe-Ito com saturacao elevada): preto, laranja,
# azul profundo e verde esmeralda — diferenciais fortes mesmo em projecao
# ou para daltonicos.
CORES_ALTO_CONTRASTE = {
    "bfs":    "#000000",   # preto
    "dfs":    "#E69F00",   # laranja vivo
    "astar":  "#0072B2",   # azul profundo
    "astarp": "#009E73",   # verde esmeralda
}

# Marcadores distintos reforçam o contraste (para impressão P&B também)
MARCADORES = {"bfs": "o", "dfs": "s", "astar": "^", "astarp": "D"}

ALGORITMOS_ORDEM = ["bfs", "dfs", "astar", "astarp"]

# Ordem de dificuldade quando o tamanho carrega sufixo
_ORDEM_DIFICULDADE = {"": 0, "easy": 1, "medium": 2, "hard": 3}

# Metricas a ignorar sempre (contagens de falhas/acertos mov/gap)
METRICAS_IGNORADAS = ("mov", "gap", "falhas", "corretos_pct")

# Familias de metricas com escala própria (um painel por familia);
# ger_mediana e ger_total separados porque a soma total opera em outra ordem
# de grandeza (milhoes) que a mediana (dezenas/milhares).
FAMILIAS = {
    "Nos expandidos":            ["exp_mediana", "exp_p90", "exp_max"],
    "Nos gerados (mediana)":     ["ger_mediana"],
    "Nos gerados (total)":       ["ger_total"],
    "Fila maxima (memoria)":     ["fmax_mediana", "fmax_p90", "fmax_max"],
}


def _ordem_tamanhos(valores):
    """Ordena os tamanhos: primeiro pela dimensao do grid (5 < 7 < 9 < 15),
    depois pela dificuldade ('' < easy < medium < hard).
    Ex.: 5x5 < 7x7 < 9x9 < 15x15 < 15x15_easy < 15x15_medium < 15x15_hard."""
    def chave(nome):
        nome = str(nome)
        m = re.match(r"(\d+)x\d+(?:_(\w+))?$", nome)
        if not m:
            return (float("inf"), 0, nome)      # fora do padrao vai pro fim
        dimensao = int(m.group(1))
        dificuldade = _ORDEM_DIFICULDADE.get(m.group(2) or "", 9)
        return (dimensao, dificuldade, nome)
    return sorted(valores, key=chave)


def _nome_arquivo(titulo):
    nome = titulo.lower().replace(" ", "_").replace("(%)", "pct")
    nome = nome.replace("(", "").replace(")", "")
    return re.sub(r"_+", "_", nome).strip("_")


def graficar_todas_metricas(csv_path="analise_consolidada.csv",
                            pasta_saida=".", prefixo="metrica"):
    """Le o CSV consolidado e gera um PNG por familia de metricas.

    Parameters
    ----------
    csv_path   : caminho do analise_consolidada.csv
    pasta_saida: diretorio onde gravar os PNGs
    prefixo    : prefixo do nome dos arquivos de saida

    Returns
    -------
    lista com os caminhos dos graficos gerados
    """
    df = pd.read_csv(csv_path)

    tamanhos = _ordem_tamanhos(df["maze_size"].unique())
    algoritmos = [a for a in ALGORITMOS_ORDEM
                  if a in df["algoritmo"].unique()]

    # colunas efetivamente presentes, excluindo as metricas ignoradas
    colunas_disponiveis = [c for c in df.columns
                           if not c.startswith(METRICAS_IGNORADAS[:2])
                           and c not in METRICAS_IGNORADAS[2:]
                           and c not in ("maze_size", "algoritmo")]

    os.makedirs(pasta_saida, exist_ok=True)
    caminhos = []

    for titulo, metricas in FAMILIAS.items():
        usadas = [m for m in metricas if m in colunas_disponiveis]
        if not usadas:
            continue

        fig, ax = plt.subplots(figsize=(9, 5.5))
        for alg in algoritmos:
            sub = df[df["algoritmo"] == alg].set_index("maze_size")
            cor = CORES_ALTO_CONTRASTE.get(alg, None)
            for metrica in usadas:
                xs = tamanhos
                ys = [sub.loc[t, metrica] if t in sub.index else float("nan")
                      for t in xs]
                estilo_linha = "-" if metrica.endswith(("mediana", "_pct")) else ":"
                ax.plot(xs, ys,
                        marker=MARCADORES.get(alg, "o"),
                        color=cor,
                        linestyle=estilo_linha,
                        linewidth=2.2 if metrica == usadas[0] else 1.4,
                        markersize=7,
                        label=f"{alg} — {metrica}")

        ax.set_title(titulo, fontsize=13)
        ax.set_xlabel("Tamanho do labirinto")
        ax.set_ylabel(", ".join(usadas))
        ax.grid(True, alpha=0.35)
        ax.set_xticks(tamanhos)
        # rotulos inclinados: "15x15_medium" e longo demais para caber reto
        ax.set_xticklabels(tamanhos, rotation=20, ha="right")
        # legenda fora do eixo, para nao cobrir os dados
        ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=9)
        fig.tight_layout()

        caminho = os.path.join(pasta_saida,
                               f"{prefixo}_{_nome_arquivo(titulo)}.png")
        fig.savefig(caminho, dpi=160, bbox_inches="tight")
        plt.close(fig)
        caminhos.append(caminho)
        print(f"  grafico: {caminho}")

    return caminhos


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Graficos por familia de metricas do analise_consolidada.csv")
    parser.add_argument("--csv", default="analise_consolidada.csv",
                        help="Caminho do CSV consolidado.")
    parser.add_argument("--saida", default=".",
                        help="Pasta para gravar os PNGs.")
    args = parser.parse_args()
    graficar_todas_metricas(args.csv, args.saida)
