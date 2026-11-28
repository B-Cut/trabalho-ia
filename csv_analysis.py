import csv
import sys
import os

maze_sizes = ['5x5', '7x7', '9x9']
algos = ['bfs', 'dfs', 'astar', 'astarp']
# Número de labirintos em cada dataset 

total_mazes = {'5x5': 25_000, '7x7': 20_000, '9x9': 15_000}

files_to_analyze : list[str] = [file for file in os.listdir('./csv') if file.endswith(".csv")]

results = []

default_csv_folder_path = os.path.abspath('./csv')

for filename in files_to_analyze:
    _, size, algo = filename[:-4].split('_')

    total_solved = 0
    data = open(os.path.join(default_csv_folder_path, filename))
    # Avançamos a linha contendo os nomes do csv
    data.readline()

    reader = csv.DictReader(data, fieldnames=[
        "id",
        "expected_moves",
        "realized_moves",
        "expanded_moves",
        "generated_nodes",
        "max_stack_size",
        "ok"])
    
    average_expansions = 0
    min_expansion = 9999999
    max_expansion = -1

    average_generated_nodes = 0
    min_generated_nodes = 9999999
    max_generated_nodes = -1
    
    average_stack_size = 0
    min_stack_size = 999999999
    max_stack_size = -1



    # Estou usando uma medida chamada "Deviation from expected"
    # Para medir o quanto um algoritmo passa do número de movimentos esperados
    # Para solucionar o labirinto.

    # Calculado como realized_moves/expected_moves.
    # Então, claramente:
    # Se 1, o desempenho foi como esperado
    # Se >1, o desempenho foi pior que o esperado
    # Se <1, o desempenho foi melhor que o esperado
    highest_deviation = {"id": -1, "deviation": -1, "moves": 0, "expected_moves":0}
    lowest_deviation = {"id": -1, "deviation": 1000000, "moves": 0, "expected_moves":0}
    average_deviation = 0
    
    highest_expansion_over_real = {"id": -1, "expanded_moves": -1, "realized_moves": 0, "expected_moves":0}
    lowest_expansion_over_real = {"id": -1, "expanded_moves": 1000000, "realized_moves": 0, "expected_moves":0}
    average_exp_over_real = 0


    for row in reader:
        
        realized_moves = int(row['realized_moves'])
        expected_moves = int(row['expected_moves'])
        expanded_moves = int(row['expanded_moves'])
        generated_nodes = int(row['generated_nodes'])
        stack_size = int(row['max_stack_size'])

        # Ok meramente diz se o número de movimentos realizados foi igual ao esperado
        # Vamos assumir, no momento, que mais movimentos realizados indicam que o labirinto foi solucionado
        # Esse não é necessariamente o caso
        if realized_moves < expected_moves:
            continue
        
        total_solved +=1

        average_expansions += expanded_moves
        average_generated_nodes += generated_nodes
        average_stack_size += stack_size

        min_expansion = min(min_expansion, expanded_moves)
        max_expansion = max(max_expansion, expanded_moves)

        min_generated_nodes = min(min_generated_nodes, generated_nodes)
        max_generated_nodes = max(max_generated_nodes, generated_nodes)

        min_stack_size = min(stack_size, max_stack_size)
        max_stack_size = max(max_stack_size, stack_size)


        deviation = realized_moves/expected_moves 
        exp_over_real = expanded_moves - realized_moves
        
        average_deviation += deviation
        average_exp_over_real += exp_over_real
        
        if deviation > highest_deviation['deviation']:
            highest_deviation = {
                'id': row['id'],
                'deviation': deviation,
                'moves': realized_moves,
                "expected_moves": expected_moves,
                'expanded_moves': expanded_moves
            }
        elif realized_moves != 0 and deviation < lowest_deviation['deviation']:
            lowest_deviation = {
                'id': row['id'],
                'deviation': deviation,
                'moves': realized_moves,
                "expected_moves": expected_moves,
                'expanded_moves': expanded_moves
            }

        if exp_over_real > highest_expansion_over_real['expanded_moves']:
            highest_expansion_over_real = {
                "id": row['id'],
                "expanded_moves": expanded_moves,
                "realized_moves": realized_moves,
                "expected_moves": expected_moves
            }
        elif exp_over_real < lowest_expansion_over_real['expanded_moves']:
            lowest_expansion_over_real = {
                "id": row['id'],
                "expanded_moves": expanded_moves,
                "realized_moves": realized_moves,
                "expected_moves": expected_moves
            }

    results.append(
        {
            'algo': algo,
            'size': size,

            'percent_solved_mazes': total_solved/total_mazes[size],

            'average_deviation': average_deviation/total_mazes[size],
            'highest_deviation': highest_deviation,
            'lowest_deviation': lowest_deviation,

            'average_expansion_over_real': average_exp_over_real/total_mazes[size],
            'highest_expansion_over_real': highest_expansion_over_real,
            'lowest_expansion_over_real': lowest_expansion_over_real,

            'average_expansion_size': average_expansions/total_mazes[size],
            'highest_expansions': max_expansion,
            'lowest_expansions': min_expansion,

            'average_generated_nodes': average_generated_nodes/total_mazes[size],
            'highest_generated_nodes': max_expansion,
            'lowest_generated_nodes': min_expansion,

            'average_stack_size': average_stack_size/total_mazes[size],
            
        }
    )


    data.close()


for result in results:
    print("="*20)
    print(result['algo'].upper() + ' ' + result['size'])
    print()
    print(result)