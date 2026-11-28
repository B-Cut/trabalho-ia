

% A* ponderado


% Base comum a todos
:- dynamic(expansoes/1).
:- dynamic(gerados/1).
:- dynamic(tamanho_max/1).


zerar_contador :- 
    retractall(expansoes(_)), assert(expansoes(0)),
    retractall(gerados(_)), assert(gerados(0)),
    retractall(tamanho_max(_)), assert(tamanho_max(0)).

incrementar    :- retract(expansoes(N)), N1 is N+1, assert(expansoes(N1)).

adicionar_gerados(K) :- K > 0, !, 
                        retract(gerados(N)), N1 is N+K, assert(gerados(N1)).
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

% A* ponderado
:- discontiguous(astar_busca_p/4).
:- discontiguous(adicionar_sucessores_p/8).
:- discontiguous(inserir_f/3).

astar_ponderado(I, Caminho) :-
    W = 1.9,
    zerar_contador,
    inicio(I, Ini), h(I, Ini, H0),
    F0 is W * H0,
    astar_busca_p(I, [n(Ini, [], 0, F0)], Caminho, W).

astar_busca_p(I, [n(Estado, Caminho, _, _)|_], CaminhoFinal, _) :-
    objetivo(I, Estado), !,
    reverse([Estado|Caminho], CaminhoFinal).
astar_busca_p(_, [], falhou, _) :- !.
astar_busca_p(I, [n(Estado, Caminho, G, _)|Fila], Sol, W) :-
    incrementar,
    findall(Prox, (sucessor(I, Estado, Prox), \+ member(Prox, Caminho)), Sucessores),
    length(Sucessores, K), adicionar_gerados(K), 
    adicionar_sucessores_p(I, Sucessores, Estado, Caminho, G, Fila, FilaNova, W),
    length(FilaNova, LF), atualizar_fila(LF), 
    astar_busca_p(I, FilaNova, Sol, W).

adicionar_sucessores_p(_, [], _, _, _, Fila, Fila, _) :- !.
adicionar_sucessores_p(I, [Prox|Resto], Estado, Caminho, G, Fila, FilaFinal, W) :-
    G2 is G + 1, h(I, Prox, H2), F2 is G2 + W * H2,
    inserir_f(n(Prox, [Estado|Caminho], G2, F2), Fila, Fila1),
    adicionar_sucessores_p(I, Resto, Estado, Caminho, G, Fila1, FilaFinal, W).

inserir_f(n(E,C,G,F), [], [n(E,C,G,F)]) :- !.
inserir_f(n(E,C,G,F), [n(E2,C2,G2,F2)|Resto], [n(E,C,G,F), n(E2,C2,G2,F2)|Resto]) :-
    F =< F2, !.
inserir_f(N, [H|T], [H|T2]) :- inserir_f(N, T, T2).

resultado_astar_p(I, Mov, Exp, Ger, Max) :-
    ( catch(astar_ponderado(I, C), _, fail) -> true ; C = falhou ),
    ler_contador(Exp, Ger, Max),
    ( C == falhou -> Mov = falhou ; length(C, Len), Mov is Len - 1 ).
