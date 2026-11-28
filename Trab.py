import pandas as pd
from pyswip import Prolog
import csv
import time
import subprocess
import os

#Dataset transformado em arquivos individuais para cada categoria de labirinto
GRID_SIZES = [5, 7, 9]
DRIVER_PL = "./driver.pl"
#BASE_DIR = os.path.dirname(os.path.abspath(__file__))
url = "https://huggingface.co/datasets/selimaktas/maze-curriculum-dataset/resolve/main/data/train-00000-of-00001.parquet"
df = pd.read_parquet(url)

#Converte os valores ascii em fatos prolog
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


#Gerar por tamanho
resumo = {}   # {GRID_SIZE: (n_mazes, arquivo_mazes, arquivo_ref)}

for GRID_SIZE in GRID_SIZES:
    PREFIXO       = f"mazes_{GRID_SIZE}x{GRID_SIZE}"
    ARQUIVO_SAIDA = f"{PREFIXO}.pl"
    ARQUIVO_REF   = f"solucao_ref_{GRID_SIZE}x{GRID_SIZE}.pl"

    candidatos = df[df["grid_size"] == GRID_SIZE].reset_index(drop=True)

    if len(candidatos) == 0:
        resumo[GRID_SIZE] = (0, ARQUIVO_SAIDA, ARQUIVO_REF)
        continue

    amostras = candidatos   # usa TODOS os exemplos da categoria

    #Gerando mazes_<N>x<N>.pl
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

    #Gerando solucao_ref_<N>x<N>.pl
    with open(ARQUIVO_REF, "w", encoding="utf-8") as f:
        f.write(f"% {ARQUIVO_REF} - referência para {GRID_SIZE}x{GRID_SIZE}\n")
        f.write(":- discontiguous(solucao_ref/2).\n\n")
        for idx, ref in validos:
            f.write(f"solucao_ref({idx},{ref}).\n")

    resumo[GRID_SIZE] = (len(validos), ARQUIVO_SAIDA, ARQUIVO_REF)


#Print de resumo da execução
print("RESUMO DA GERAÇÃO")
total_geral = 0
for size in sorted(resumo):
    n, arq_m, arq_r = resumo[size]
    total_geral += n
    print(f"{size}x{size}:")
    print(f"  {arq_m:<30} = {n:>6} labirintos")
    print(f"  {arq_r:<30} = {n:>6} referências")
print(f"TOTAL de labirintos gerados em todos os arquivos: {total_geral}")

ALGORITMOS = {
    "bfs":     ("BFS",          "resultado_bfs",     "bfs.pl",             "bfs"),
    "dfs":     ("DFS",          "resultado_dfs",     "dfs.pl",             "dfs"),
    "astar":   ("A*",           "resultado_astar",   "astar.pl",           "astar"),
    "astarp": ("A* Ponderado", "resultado_astar_p", "astar_ponderado.pl", "astarp"),
}


def executar_algoritmo(GRID_SIZE, algoritmo, MAX_MAZES=None):
    #Executa um algoritmo, dado tamanho e tipo, pode receber limite de labirintos para recortes
    if algoritmo not in ALGORITMOS:
        raise ValueError(f"algoritmo deve ser um de {list(ALGORITMOS)}")

    rotulo, predicado, arquivo_pl, sufixo = ALGORITMOS[algoritmo]

    pasta_csv = "./csv"
    pasta_md = "./md"

    if not os.path.exists(pasta_csv):
        os.makedirs(pasta)
    if not os.path.exists(pasta_md):
        os.makedirs(pasta_md)

    ARQUIVO_CSV = f"{pasta_csv}/resultados_{GRID_SIZE}x{GRID_SIZE}_{sufixo}.csv"
    ARQUIVO_MD  = f"{pasta_md}/resultados_{GRID_SIZE}x{GRID_SIZE}_{sufixo}.md"

    # Cada algoritmo é executado como um subcomando, usando SWI-Prolog
    limite_arg = "-1" if MAX_MAZES is None else str(MAX_MAZES)
    cmd = ["swipl", "-g", "main", "-q", "-s", DRIVER_PL, "--",
           f"mazes_{GRID_SIZE}x{GRID_SIZE}.pl",
           f"solucao_ref_{GRID_SIZE}x{GRID_SIZE}.pl",
           arquivo_pl,
           predicado,
           ARQUIVO_CSV,
           limite_arg]

    print(f"[{rotulo}] {GRID_SIZE}x{GRID_SIZE} — executando avaliação...")
    t0 = time.time()
    proc = subprocess.run(cmd, text=True, capture_output=True)
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr)
        raise RuntimeError(f"swipl falhou ao avaliar {rotulo} em {GRID_SIZE}x{GRID_SIZE}")
    print(f"  busca concluída em {time.time()-t0:.1f}s")

    #Recupera totais impressos pelo driver
    total = limite = None
    for linha_txt in proc.stdout.splitlines():
        if linha_txt.startswith("TOTAL "):
            total = int(linha_txt.split()[1])
        elif linha_txt.startswith("AVALIADAS "):
            limite = int(linha_txt.split()[1])
    print(f"  {limite}/{total} labirintos")

    #Lê o CSV bruto gerado pelo Prolog
    linhas = []
    with open(ARQUIVO_CSV, newline="", encoding="utf-8") as f:
        leitor = csv.reader(f)
        next(leitor)  #pula o cabeçalho
        for maze, ref, mov, exp, ger, fmax in leitor:
            mov_val = None if mov == "falhou" else int(mov)
            linhas.append({
                "maze": int(maze),
                "ref_mov": int(ref),
                f"mov": mov_val if mov_val is not None else "falhou",
                f"exp": int(exp),
                f"ger": int(ger),
                f"fmax": int(fmax),
                "ok": "OK" if mov_val == int(ref) else "DIF",
            })

    #Regrava o CSV no mesmo formato de antes
    campos = ["maze", "ref_mov", "mov", "exp",
              "ger", "fmax", "ok"]
    with open(ARQUIVO_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader(); w.writerows(linhas)
    print(f"  CSV: {ARQUIVO_CSV}")

    #Consolidação dos dados para MD
    n_ok  = sum(1 for r in linhas if r["ok"] == "OK")
    n_dif = len(linhas) - n_ok
    mov_vals = [r[f"mov"] for r in linhas if r[f"mov"] != "falhou"]
    exp_vals = [r[f"exp"] for r in linhas]
    media_mov = sum(mov_vals) / len(mov_vals) if mov_vals else 0
    media_exp = sum(exp_vals) / len(exp_vals) if exp_vals else 0
    max_exp   = max(linhas, key=lambda r: r[f"exp"]) if linhas else None
    min_exp   = min(linhas, key=lambda r: r[f"exp"]) if linhas else None

    with open(ARQUIVO_MD, "w", encoding="utf-8") as f:
        f.write(f"Resultados — {rotulo} ({GRID_SIZE}×{GRID_SIZE})\n\n")
        f.write(f"Fonte: `selimaktas/maze-curriculum-dataset` — "
                f"**{total}** labirintos (avaliados: {limite}).\n\n")

        f.write("Tabela completa\n\n")
        f.write(f"| Maze | Ref | {rotulo} mov | {rotulo} exp | Status |\n")
        f.write("|---:|---:|---:|---:|:---:|\n")
        for r in linhas:
            f.write(f"| {r['maze']} | {r['ref_mov']} | "
                    f"{r[f'mov']} | {r[f'exp']} | {r['ok']} |\n")

        f.write("\n Consolidados\n\n")
        f.write("| Métrica | Valor |\n")
        f.write("|:---|---:|\n")
        f.write(f"| Labirintos corretos | {n_ok}/{limite} |\n")
        if n_dif:
            f.write(f"| Divergências | {n_dif} |\n")
        if n_dif:
            n_falhou = sum(1 for r in linhas if r[f"{sufixo}_mov"] == "falhou")
            f.write(f"| Falhas (nenhum caminho) | {n_falhou} |\n")
        f.write(f"| Média de movimentos | {media_mov:.2f} |\n")
        f.write(f"| Média de nós expandidos | {media_exp:.1f} |\n")
        if max_exp and min_exp:
            f.write(f"| Menor expansão | {min_exp[f'exp']} (maze {min_exp['maze']}) |\n")
            f.write(f"| Maior expansão | {max_exp[f'exp']} (maze {max_exp['maze']}) |\n")

    print(f"  Markdown: {ARQUIVO_MD}")
    return linhas

for alg in ["bfs", "dfs", "astar", "astarp"]:
    for size in [5, 7, 9]:
        executar_algoritmo(size, alg)