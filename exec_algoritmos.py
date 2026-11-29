import csv
import time
import subprocess
import os


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DRIVER_PL = os.path.join(BASE_DIR, "driver.pl")

PASTA_MAZES = os.path.join(BASE_DIR, "mazes_pl")

ALGORITMOS = {
    "bfs":     ("BFS",          "resultado_bfs",     "bfs.pl",             "bfs"),
    "dfs":     ("DFS",          "resultado_dfs",     "dfs.pl",             "dfs"),
    "astar":   ("A*",           "resultado_astar",   "astar.pl",           "astar"),
    "astar_p": ("A* Ponderado", "resultado_astar_p", "astar_ponderado.pl", "astarp"),
}


def executar_algoritmo(ALGORITMO, ARQ_MAZES, ARQ_REF, SUFIXO_SAIDA,
                       ROTULO_EXTRA="", MAX_MAZES=None):
    if ALGORITMO not in ALGORITMOS:
        raise ValueError(f"algoritmo deve ser um de {list(ALGORITMOS)}")

    rotulo, predicado, arquivo_pl, sufixo = ALGORITMOS[ALGORITMO]
    rotulo_full = f"{rotulo} [{ROTULO_EXTRA}]" if ROTULO_EXTRA else rotulo

    pasta_csv = "./csv"
    pasta_md  = "./md"
    if not os.path.exists(pasta_csv):
        os.makedirs(pasta_csv)
    if not os.path.exists(pasta_md):
        os.makedirs(pasta_md)

    ARQ_CSV = f"{pasta_csv}/resultados_{SUFIXO_SAIDA}_{sufixo}.csv"
    ARQ_MD  = f"{pasta_md}/resultados_{SUFIXO_SAIDA}_{sufixo}.md"

    limite_arg = "-1" if MAX_MAZES is None else str(MAX_MAZES)
    cmd = ["swipl", "-g", "main", "-q", "-s", DRIVER_PL, "--",
           ARQ_MAZES, ARQ_REF, arquivo_pl, predicado, ARQ_CSV, limite_arg]

    print(f"[{rotulo_full}] {os.path.basename(ARQ_MAZES)} — executando...")
    t0 = time.time()
    proc = subprocess.run(cmd, text=True, capture_output=True)
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr)
        raise RuntimeError(f"swipl falhou ao avaliar {rotulo_full}")
    print(f"  busca concluída em {time.time()-t0:.1f}s")

    total = limite = None
    for linha_txt in proc.stdout.splitlines():
        if linha_txt.startswith("TOTAL "):
            total = int(linha_txt.split()[1])
        elif linha_txt.startswith("AVALIADAS "):
            limite = int(linha_txt.split()[1])
    print(f"  {limite}/{total} labirintos")

    linhas = []
    with open(ARQ_CSV, newline="", encoding="utf-8") as f:
        leitor = csv.reader(f)
        next(leitor)
        for maze, ref, mov, exp, ger, fmax in leitor:
            mov_val = None if mov == "falhou" else int(mov)
            linhas.append({
                "maze": int(maze),
                "ref_mov": int(ref),
                "mov": mov_val if mov_val is not None else "falhou",
                "exp": int(exp),
                "ger": int(ger),
                "fmax": int(fmax),
                "ok": "OK" if mov_val == int(ref) else "DIF",
            })

    campos = ["maze", "ref_mov", "mov", "exp", "ger", "fmax", "ok"]
    with open(ARQ_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader(); w.writerows(linhas)
    print(f"  CSV: {ARQ_CSV}")

    n_ok  = sum(1 for r in linhas if r["ok"] == "OK")
    n_dif = len(linhas) - n_ok
    mov_vals = [r["mov"] for r in linhas if r["mov"] != "falhou"]
    exp_vals = [r["exp"] for r in linhas]
    media_mov = sum(mov_vals) / len(mov_vals) if mov_vals else 0
    media_exp = sum(exp_vals) / len(exp_vals) if exp_vals else 0
    max_exp   = max(linhas, key=lambda r: r["exp"]) if linhas else None
    min_exp   = min(linhas, key=lambda r: r["exp"]) if linhas else None

    with open(ARQ_MD, "w", encoding="utf-8") as f:
        f.write(f"Resultados — {rotulo_full}\n\n")
        f.write(f"Fonte: `zeyuzy/puzzle-bench` — **{total}** labirintos "
                f"(avaliados: {limite}).\n\n")
        f.write("Tabela completa\n\n")
        f.write(f"| Maze | Ref | {rotulo} mov | {rotulo} exp | Status |\n")
        f.write("|---:|---:|---:|---:|:---:|\n")
        for r in linhas:
            f.write(f"| {r['maze']} | {r['ref_mov']} | "
                    f"{r['mov']} | {r['exp']} | {r['ok']} |\n")
        f.write("\n Consolidados\n\n")
        f.write("| Métrica | Valor |\n|:---|---:|\n")
        f.write(f"| Labirintos corretos | {n_ok}/{limite} |\n")
        if n_dif:
            f.write(f"| Divergências | {n_dif} |\n")
            n_falhou = sum(1 for r in linhas if r["mov"] == "falhou")
            if n_falhou:
                f.write(f"| Falhas (nenhum caminho) | {n_falhou} |\n")
        f.write(f"| Média de movimentos | {media_mov:.2f} |\n")
        f.write(f"| Média de nós expandidos | {media_exp:.1f} |\n")
        if max_exp and min_exp:
            f.write(f"| Menor expansão | {min_exp['exp']} (maze {min_exp['maze']}) |\n")
            f.write(f"| Maior expansão | {max_exp['exp']} (maze {max_exp['maze']}) |\n")

    print(f"  Markdown: {ARQ_MD}")
    return linhas


if __name__ == "__main__":
    
    #Executa os 4 algoritmos para o selimaktas/maze-curriculum (5x5, 7x7, 9x9) 
    for size in [5, 7, 9]:
        arq_m = os.path.join(PASTA_MAZES, f"mazes_{size}x{size}.pl")
        arq_r = os.path.join(PASTA_MAZES, f"solucao_ref_{size}x{size}.pl")
        for alg in ["bfs", "dfs", "astar", "astar_p"]:
            executar_algoritmo(
                ALGORITMO    = alg,
                ARQ_MAZES    = arq_m,
                ARQ_REF      = arq_r,
                SUFIXO_SAIDA = f"{size}x{size}",
                ROTULO_EXTRA = f"{size}x{size}",
                MAX_MAZES    = None,
            )
            
    #Executa os 4 algoritmos para o zeyuzy/puzzle-bench (15x15 - easy, medium, hard)
    for dif in ["easy", "medium", "hard"]:
        arq_m = os.path.join(PASTA_MAZES, f"mazes_15x15_{dif}.pl")
        arq_r = os.path.join(PASTA_MAZES, f"solucao_ref_15x15_{dif}.pl")
        for alg in ["bfs", "dfs", "astar", "astar_p"]:
            executar_algoritmo(
                ALGORITMO    = alg,
                ARQ_MAZES    = arq_m,
                ARQ_REF      = arq_r,
                SUFIXO_SAIDA = f"15x15_{dif}",
                ROTULO_EXTRA = f"15x15 {dif}",
                MAX_MAZES    = None,
            )