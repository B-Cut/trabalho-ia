import pandas as pd
import os

#Dataset selimaktas/maze-curriculum
GRID_SIZES = [5, 7, 9]

PASTA_SAIDA = "mazes_pl"

url = "https://huggingface.co/datasets/selimaktas/maze-curriculum-dataset/resolve/main/data/train-00000-of-00001.parquet"
df = pd.read_parquet(url)


def extrair_maze(maze_str, n):
    """Converte ASCII (2n+1)x(2n+1) em dict {inicio, objetivo, paredes_v, paredes_h}."""
    linhas = maze_str.replace("\\n", "\n").strip("\n").split("\n")
    pos_S = pos_E = None
    for r, linha in enumerate(linhas):
        for c, ch in enumerate(linha):
            if ch == "S": pos_S = (r, c)
            elif ch == "E": pos_E = (r, c)
    if pos_S is None or pos_E is None: return None
    if pos_S[0] % 2 == 0 or pos_S[1] % 2 == 0: return None
    if pos_E[0] % 2 == 0 or pos_E[1] % 2 == 0: return None
    inicio = ((pos_S[0] + 1) // 2, (pos_S[1] + 1) // 2)
    objetivo = ((pos_E[0] + 1) // 2, (pos_E[1] + 1) // 2)
    if not (1 <= inicio[0] <= n and 1 <= inicio[1] <= n): return None
    if not (1 <= objetivo[0] <= n and 1 <= objetivo[1] <= n): return None
    paredes_v, paredes_h = [], []
    for L in range(1, n + 1):
        for C in range(1, n + 1):
            ar, ac = 2 * L - 1, 2 * C - 1
            if C < n and ac + 1 < len(linhas[ar]) and linhas[ar][ac + 1] == "#":
                paredes_v.append((L, C))
            if L < n and ar + 1 < len(linhas) and ac < len(linhas[ar + 1]) and linhas[ar + 1][ac] == "#":
                paredes_h.append((L, C))
    return {"inicio": inicio, "objetivo": objetivo,
            "paredes_v": paredes_v, "paredes_h": paredes_h}


def gerar_arquivos():
    os.makedirs(PASTA_SAIDA, exist_ok=True)

    resumo = {}   # {GRID_SIZE: (n_mazes, caminho_mazes, caminho_ref)}

    for GRID_SIZE in GRID_SIZES:
        PREFIXO       = f"mazes_{GRID_SIZE}x{GRID_SIZE}"
        ARQUIVO_SAIDA = os.path.join(PASTA_SAIDA, f"{PREFIXO}.pl")
        ARQUIVO_REF   = os.path.join(PASTA_SAIDA, f"solucao_ref_{GRID_SIZE}x{GRID_SIZE}.pl")

        candidatos = df[df["grid_size"] == GRID_SIZE].reset_index(drop=True)

        if len(candidatos) == 0:
            resumo[GRID_SIZE] = (0, ARQUIVO_SAIDA, ARQUIVO_REF)
            continue

        amostras = candidatos

        validos = []
        with open(ARQUIVO_SAIDA, "w", encoding="utf-8") as f:
            f.write(f"% {ARQUIVO_SAIDA} - labirintos {GRID_SIZE}x{GRID_SIZE}\n")
            f.write("% Fonte: selimaktas/maze-curriculum-dataset\n\n")
            for pred in ["maze_id/1", "grid_size/2", "inicio/2", "objetivo/2",
                         "parede_v/3", "parede_h/3"]:
                f.write(f":- discontiguous({pred}).\n")
            f.write("\n")

            for i, row in amostras.iterrows():
                m = extrair_maze(row["maze"], GRID_SIZE)
                if m is None:
                    continue
                idx = len(validos)
                ref = len(row["solution"])
                f.write(f"maze_id({idx}). grid_size({idx},{GRID_SIZE}). "
                        f"inicio({idx},pos({m['inicio'][0]},{m['inicio'][1]})). "
                        f"objetivo({idx},pos({m['objetivo'][0]},{m['objetivo'][1]})).\n")
                for L, C in m["paredes_v"]:
                    f.write(f"parede_v({idx},{L},{C}).\n")
                for L, C in m["paredes_h"]:
                    f.write(f"parede_h({idx},{L},{C}).\n")
                validos.append((idx, ref))

            f.write(f"\ntotal_mazes({len(validos)}).\n")

        with open(ARQUIVO_REF, "w", encoding="utf-8") as f:
            f.write(f"% {ARQUIVO_REF} - referência para {GRID_SIZE}x{GRID_SIZE}\n")
            f.write(":- discontiguous(solucao_ref/2).\n\n")
            for idx, ref in validos:
                f.write(f"solucao_ref({idx},{ref}).\n")

        resumo[GRID_SIZE] = (len(validos), ARQUIVO_SAIDA, ARQUIVO_REF)

    return resumo


if __name__ == "__main__":
    resumo = gerar_arquivos()
    print("RESUMO DA GERAÇÃO")
    total_geral = 0
    for size in sorted(resumo):
        n, arq_m, arq_r = resumo[size]
        total_geral += n
        print(f"{size}x{size}:")
        print(f"  {arq_m:<45} = {n:>6} labirintos")
        print(f"  {arq_r:<45} = {n:>6} referências")
    print(f"TOTAL de labirintos gerados em todos os arquivos: {total_geral}")