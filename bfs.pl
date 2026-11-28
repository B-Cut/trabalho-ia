

% Breadth-First Search

% Base comum a todos
:- dynamic(expansoes/1).
:- dynamic(gerados/1).
:- dynamic(tamanho_max/1).


zerar_contador :- 
    retractall(expansoes(_)), assert(expansoes(0)),
    retractall(gerados(_)), assert(gerados(0)),
    retractall(tamanho_max(_)), assert(tamanho_max(0)).

incrementar    :- retract(expansoes(N)), N1 is N+1, assert(expansoes(N1)).

adicionar_gerados(K) :- K > 0, !, retract(gerados(N)), N1 is N+K, assert(gerados(N1)).
adicionar_gerados(_).

atualizar_fila(L) :- 
    retract(tamanho_max(M)),
    ( L > M -> M1 = L; M1 = M),
    assert(tamanho_max(M1)).


ler_contador(Exp, Ger, Max):- expansoes(Exp), gerados(Ger), tamanho_max(Max).

sucessor(I, pos(L,C), pos(L2,C)) :-
    grid_size(I, N),
    ( L2 is L+1 ; L2 is L-1 ),
    L2 >= 1, L2 =< N, C >= 1, C =< N,
    Lmin is min(L, L2),
    \+ parede_h(I, Lmin, C).

sucessor(I, pos(L,C), pos(L,C2)) :-
    grid_size(I, N),
    ( C2 is C+1 ; C2 is C-1 ),
    C2 >= 1, C2 =< N, L >= 1, L =< N,
    Cmin is min(C, C2),
    \+ parede_v(I, L, Cmin).

h(I, pos(L,C), H) :-
    objetivo(I, pos(OL,OC)), !,
    H is abs(L-OL) + abs(C-OC).

% BFS
:- discontiguous(bfs_fila/3).

bfs(I, Caminho) :-
    zerar_contador,
    inicio(I, Ini),
    bfs_fila(I, [[Ini]], Caminho).

bfs_fila(I, [[Obj|Resto]|_], Caminho) :-
    objetivo(I, Obj), !,
    reverse([Obj|Resto], Caminho).

bfs_fila(I, [[Atual|Caminho]|Fila], Sol) :-
    incrementar,
    findall([Prox, Atual|Caminho],
            (sucessor(I, Atual, Prox), \+ member(Prox, Caminho)),
            Novos),
    length(Novos, K), adicionar_gerados(K),
    append(Fila, Novos, NovaFila),
    length(NovaFila, LF), atualizar_fila(LF),
    bfs_fila(I, NovaFila, Sol).

resultado_bfs(I, Mov, Exp, Ger, Max) :-
    ( bfs(I, C) -> true ; C = falhou ),
    ler_contador(Exp, Ger, Max),
    ( C == falhou -> Mov = falhou ; length(C, Len), Mov is Len - 1 ).
