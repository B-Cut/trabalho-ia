% driver.pl — avalia um algoritmo e grava CSV com exp/gerados/fila_max.
% Uso: swipl -q -g main -s driver.pl -- <mazes.pl> <ref.pl> <alg.pl> <predicado/5> <saida.csv> <limite>

:- use_module(library(csv)).

main :-
    current_prolog_flag(argv, [AM, AR, AA, PredAtom, Csv, LimiteAtom]),
    forall(member(F, [AM, AR, AA]),
           ( exists_file(F) -> true
           ; format(user_error, "ARQUIVO AUSENTE: ~w~n", [F]), halt(2) )),
    consult(AM), consult(AR), consult(AA),
    atom_to_term(PredAtom, Pred, []),
    ( total_mazes(Total) -> true
    ; format(user_error, "total_mazes/1 ausente em ~w~n", [AM]), halt(2) ),
    ( atom_number(LimiteAtom, L), L >= 0
    -> Limite is min(L, Total)
    ;  Limite = Total ),
    LimiteUltimo is Limite - 1,
    findall(row(I, Ref, Mov, Exp, Gen, FMax),
            ( between(0, LimiteUltimo, I),
              solucao_ref(I, Ref),
              call(Pred, I, Mov, Exp, Gen, FMax) ),
            Dados),
    csv_write_file(Csv,
        [row('maze','ref_mov','mov','exp','gerados','fila_max')|Dados]),
    format("TOTAL ~w~n",     [Total]),
    format("AVALIADAS ~w~n", [Limite]),
    halt(0).

main :- halt(1).