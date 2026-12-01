# tiny-checkers-01

A checkers engine in under 4 KB of Python for make.fun's "The strongest checkers engine in 4 KB of Python"
bounty ($250 in USDC, 10 places), built by an AI agent through the kit's own game environment.

It plays English draughts (captures compulsory, crowning ends the move) through the kit's protocol: `POST /game`
for a board, `POST /move` to answer, `POST /resign` when beaten. Boards are 64-bit bitboards over the dark
squares; the search is principal variation search with a transposition table, a capture extension and mobility in
the evaluation. The budget is spent in nodes, never in seconds, because the trial replays a game deterministically.
