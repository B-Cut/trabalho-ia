import pandas as pd
import os

#Dataset zeyuzy/puzzle-bench

GRID_SIZE = 15
ARQUIVO_BASE = f"mazes_{GRID_SIZE}x{GRID_SIZE}"

PASTA_SAIDA = "mazes_pl"


def decodificar_maze_puzzlebench(maze_str, n):
    """
    Decodifica a string binária nativa do puzzle-bench.
    Formato: 2*n*(n-1) chars.
      - Primeiros n*(n-1): conexões horizontais (direita)
      - Últimos (n-1)*n: conexões verticais (baixo)
    '1' = passagem aberta, '0' = parede.
    Retorna dict com listas de paredes (1-indexed) no formato Prolog.
    """
    h_size = n * (n - 1)
    hf = maze_str[:h_size]
    vf = maze_str[h_size:]

    #Reconstrói matrizes de conexão (True = aberto)
    h_conn = [[hf[r * (n - 1) + c] == '1' for c in range(n - 1)] for r in range(n)]
    v_conn = [[vf[r * n + c] == '1' for c in range(n)] for r in range(n - 1)]

    paredes_v, paredes_h = [], []

    #Parede vertical entre (r+1, c+1) e (r+1, c+2) quando h_conn[r][c] é False
    for r in range(n):
        for c in range(n - 1):
            if not h_conn[r][c]:
                # No formato Prolog: parede_v(L, C) entre (L,C) e (L,C+1)
                paredes_v.append((r + 1, c + 1))

    #Parede horizontal entre (r+1, c+1) e (r+2, c+1) quando v_conn[r][c] é False
    for r in range(n - 1):
        for c in range(n):
            if not v_conn[r][c]:
                paredes_h.append((r + 1, c + 1))

    return {"paredes_v": paredes_v, "paredes_h": paredes_h}


def gerar_arquivos():
    os.makedirs(PASTA_SAIDA, exist_ok=True)

    print("Carregando dataset zeyuzy/puzzle-bench (maze_15x15)...")
    URL_PARQUET = (
        "https://huggingface.co/datasets/zeyuzy/puzzle-bench/"
        "resolve/main/maze_15x15/train-00000-of-00001.parquet"
    )
    df = pd.read_parquet(URL_PARQUET)
    print(f"Total de labirintos carregados: {len(df)}")

    resumo = {}

    for dificuldade in ["easy", "medium", "hard"]:
        subset = df[df["difficulty"] == dificuldade].reset_index(drop=True)
        print(f"\n[{dificuldade}] {len(subset)} labirintos")

        ARQUIVO_SAIDA = os.path.join(PASTA_SAIDA, f"{ARQUIVO_BASE}_{dificuldade}.pl")
        ARQUIVO_REF   = os.path.join(
            PASTA_SAIDA, f"solucao_ref_{GRID_SIZE}x{GRID_SIZE}_{dificuldade}.pl"
        )

        validos = []
        with open(ARQUIVO_SAIDA, "w", encoding="utf-8") as f:
            f.write(f"% {ARQUIVO_SAIDA} - labirintos {GRID_SIZE}x{GRID_SIZE} ({dificuldade})\n")
            f.write("% Fonte: zeyuzy/puzzle-bench\n\n")
            for pred in ["maze_id/1", "grid_size/2", "inicio/2", "objetivo/2",
                         "parede_v/3", "parede_h/3"]:
                f.write(f":- discontiguous({pred}).\n")
            f.write("\n")

            for _, row in subset.iterrows():
                sr, sc = map(int, row["start"].split(","))
                gr, gc = map(int, row["goal"].split(","))
                inicio   = (sr + 1, sc + 1)
                objetivo = (gr + 1, gc + 1)

                m = decodificar_maze_puzzlebench(row["maze"], GRID_SIZE)
                idx = len(validos)
                ref = int(row["solution_length"])

                f.write(f"maze_id({idx}). grid_size({idx},{GRID_SIZE}). "
                        f"inicio({idx},pos({inicio[0]},{inicio[1]})). "
                        f"objetivo({idx},pos({objetivo[0]},{objetivo[1]})).\n")
                for L, C in m["paredes_v"]:
                    f.write(f"parede_v({idx},{L},{C}).\n")
                for L, C in m["paredes_h"]:
                    f.write(f"parede_h({idx},{L},{C}).\n")
                validos.append((idx, ref))

            f.write(f"\ntotal_mazes({len(validos)}).\n")

        with open(ARQUIVO_REF, "w", encoding="utf-8") as f:
            f.write(f"% {ARQUIVO_REF} - referência {GRID_SIZE}x{GRID_SIZE} ({dificuldade})\n")
            f.write(":- discontiguous(solucao_ref/2).\n\n")
            for idx, ref in validos:
                f.write(f"solucao_ref({idx},{ref}).\n")

        resumo[dificuldade] = (len(validos), ARQUIVO_SAIDA, ARQUIVO_REF)

    return resumo


if __name__ == "__main__":
    resumo = gerar_arquivos()
    print("\n" + "=" * 60)
    print("RESUMO DA GERAÇÃO (15x15)")
    print("=" * 60)
    total_geral = 0
    for dif in ["easy", "medium", "hard"]:
        if dif in resumo:
            n, arq_m, arq_r = resumo[dif]
            total_geral += n
            print(f"{dif.capitalize()}:")
            print(f"  {arq_m:<60} = {n:>6} labirintos")
            print(f"  {arq_r:<60} = {n:>6} referências")
    print(f"TOTAL de labirintos gerados: {total_geral}")