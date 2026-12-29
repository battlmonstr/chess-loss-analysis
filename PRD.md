# Etude: project plan

**ETUDE: Errors Tagged, Understood, Drilled, Eliminated.**

**Status: requirements for automatic annotation are settled. Nothing is implemented; architecture comes next.**

Goal: turn raw games into annotated PGNs where the unit is a **mistake**, not a game, then produce training exercises and progress stats from them.

Pipeline:
```
raw.pgn -> evals.pgn -> draft.pgn -> reviewed.pgn (manual review and update) -> puzzles, Q&A, endgames, stats
```

## 1. What study.pgn shows

229 blitz games (3+2), 18 Nov to 22 Dec 2026, with 724 annotated moves of yours. Measured on that file:

| Question | Result | Consequence |
|---|---|---|
| Are your comments machine-readable? | Keyword matching puts all but 15 of 724 into a type | Import them. Exercises and stats can start before any classifier exists |
| Which eval threshold fits? | 1 pawn misses the fewest annotated mistakes: 4%, against 17% for 1.5 pawns | 1 pawn |
| Can tactic vs strategy be automated? | Partly, see section 2.4 | Mark confident guesses, flag the rest |
| Missed vs allowed? | 84% agreement when both sides say "tactic" | Automate |
| Which slow-move threshold fits? | On the last study, 22+ s (top 3) lists 1.6 per game: 0.4 you had not noted, 0.14 of yours missed | Use 22 s for 3+2 |
| Can calc vs plan be guessed? | Yes, by asking what passing the move would cost: under about 1.8 pawns means `#quiet`. Right on 50 of 66 when tested on notes left out of the tuning; always giving the more common answer gets 36 | Suggest automatically |
| Are slow moves also eval mistakes? | 75 of 287 moves of 22+ s dropped 1.5+ pawns | Slow moves need their own category |
| Are evals complete? | 39 of 229 games have none | The eval step is needed for this file too |
| How much does zeitnot cost? | Score 23% in the 100 games that reach it, 61% in the other 129. 65 of 122 losses were on time | Look at which positions use up the time |

Top-5-per-game picks, zeitnot excluded, 190 games with evals. "Annotated as errors" excludes slow-only and opening notes. The 75% is a floor for tuning, not a target reached.

## 2. Decisions

### 2.1 Labels are plain-text hashtags in the move comment

Plain text survives in any PGN editor, unlike custom `[%...]` commands. Your prose stays next to the tags.

```
24... c5?? { #tactic-6 #mate #strategy #kingdom  активирована матовая батарея }
```

Every tag is separate. Only `#tactic-N`, `#slow-S` and `#fork-X` carry a value. A tag that is a guess ends in `?`: delete the `?` to confirm, or replace the tag. Tags computed from the board, a proven mate or zeitnot are certain and have no `?`. The seconds in `#slow-S?` are exact; the `?` asks whether the move was really slow.

**Main tags: what went wrong**

| Tag | Definition | Algorithm | Certain? |
|---|---|---|---|
| `#tactic-N` | Something is won or lost by force; N half-moves until it is won or lost. Without a subtype it means material | Material changed by a pawn or more at the first quiet position of the best line (section 2.4) | `?` (no `?` together with `#mate`) |
| `#tactic` | Same, N unknown | One move is better than all others by 1.5+ pawns, but no material change. You add N | `?` |
| `#strategy` | Eval dropped with no concrete tactic | No lasting material change within 8 half-moves, and no move better than the rest by 1+ pawn | `?` |
| `#mistake` | Eval dropped by 1+ pawn, type unclear. A placeholder: replace it when reviewing | None of the rules above fits | `?` |
| `#slow-S` | Long think, S seconds rounded to the nearest second | Over a limit that depends on the time control and the time left (section 2.3); top 3 per game | `?` |
| `#opening` | Inaccuracy: left the book | None, you add it | Yours |
| `#trap` | Serious opening mistake | None, you add it | Yours |
| `#crazy` | Impulsive: you saw it was bad and played it anyway | None, you add it | Yours |

**Subtypes: why.** They follow a main tag.

| Tag | Goes with | Definition | Algorithm | Certain? |
|---|---|---|---|---|
| `#mate` | tactic | The tactic ends in mate | Engine reports a forced mate within 4 moves, missed or allowed | Certain |
| `#fork-X` | tactic | One piece attacks two targets and then takes one. X is the forking piece: `p`, `n`, `b`, `r`, `q`, `k`. `#fork-q` covers queen double attacks | In the winning line, a move attacks 2+ pieces that are undefended or worth more than the attacker, and that piece captures one of them on its next move | `?` |
| `#pin` | tactic | A piece is won because the recapture is impossible or loses more, due to a pin | Within the first 3 half-moves of the winning line, every recapture is illegal or exposes a more valuable piece. You add other kinds of pin | `?` |
| `#defence` | tactic | A tactic that saves material: your own (missed) or the opponent's (allowed) | None: too few examples | Yours |
| `#trade` | tactic, strategy | Unfavourable exchange. With a tactic: by force | None | Yours |
| `#tempo` | tactic, strategy | Lost a move (e.g. forced to retreat) or a "noop move". With a tactic: by force | None | Yours |
| `#initiative` | tactic, strategy | Lost initiative. With a tactic: by force | None | Yours |
| `#kingdom` | tactic, strategy | King safety. With a tactic: by force | None | Yours |
| `#structure` | tactic, strategy | Damaged pawn structure. With a tactic: by force | None | Yours |
| `#plan` | strategy | No good plan, or a wrong one | None | Yours |
| `#quiet` | slow | Long think although nothing was urgent | Passing would cost under about 1.8 pawns | `?` |
| `#calc` | slow | Long think in a concrete position | Passing would cost more than that, or you are in check | `?` |

**Context: when.** Never alone (except `#repeat`); apply to the whole move.

| Tag | Definition | Algorithm | Certain? |
|---|---|---|---|
| `#zeitnot` | Under 20 s on the clock before the move | Clock | Certain |
| `#endgame` | 5 or fewer pieces on the board in total, not counting kings and pawns | Piece count | Certain |
| `#winnable` | Winning endgame in zeitnot that you did not win | Section 2.3 | Certain |
| `#repeat` | Same idea as the previous mistake; not counted again | Section 2.3; you add it for repeats the tool does not see | `?` |

- **Order does not matter between different main tags**, because most subtypes fit only one: `#quiet` and `#calc` explain `#slow-S`; `#mate`, `#fork-X`, `#pin` and `#defence` explain `#tactic-N`; `#plan` explains `#strategy`.
- `#trade`, `#tempo`, `#initiative`, `#kingdom` and `#structure` fit both. If a move has `#strategy`, they belong to it; otherwise to the tactic.
- Only with two tactics on one move does order count: `#tactic-3 #fork-n #tactic-4 #mate`.
- Several subtypes are fine: `#strategy #trade #kingdom` is one mistake, listed under both.
- `#plan` with no main tag counts as strategy: `#endgame #plan`.
- A desperado move after a long think, because you saw nothing better, is `#tactic-N #defence`, not `#crazy`.
- An unknown tag gives a warning, so typos are caught.
- Stats ignore tags that still end in `?`, and state how many are left.

**N is the number of half-moves until the gain is settled**, meaning the captures are over. Odd means missed, even means allowed, so the words are not needed:

| | Missed | Allowed |
|---|---|---|
| Hanging piece, M1 | 1 | 2 |
| 2-move tactic, M2 | 3 | 4 |
| 3-move tactic, M3 | 5 | 6 |

No exceptions for pins or mates. A capture that cannot be answered because of a pin is `#tactic-1 #pin`. Stats can add 1 for `#pin` and `#mate` later if needed.

**Standard move markers** (NAGs: `?`, `??`, `$2` and so on) are not used. The tool never adds them, and ignores any that lichess's computer analysis put in a file.

### 2.2 Engine results are stored in the PGN

We use Stockfish 19 with depth 18. This depth is a fine compromise between speed and accuracy (compared to lichess evals coming at 1.25M nodes per move limit).

Evals and engine lines are written into the PGN once, and everything after that reads them from there.

- `[%eval]` holds the eval after each move of the game.
- Engine lines are variations. Every move in them has the tag `#fish-N`: `#fish-1` is the best line, `#fish-2` the second best, and so on. It marks engine moves, not mistakes, and needs no review.
- The line after the last move of a game is stored as a variation that repeats the last move, so it does not look like part of the game: `24... c5 (24... c5 25. e5 { #fish-1 })`.

### 2.3 Selecting mistakes

- Eval mistakes: every drop of 1+ pawn. No limit per game: you remove the uninteresting ones during review.
- Decided positions (still +7 or better after the move, or already -7 or worse before it): only tactics are kept.
- Repeated opportunity: the same missed tactic (or plan) available several moves in a row is **one** mistake, and so is the same allowed tactic that the opponent keeps missing. See below.
- Slow moves: at or over the limit in the table below; top 3 per game.
- Zeitnot: under 20 s on the clock **before** the move. The tool does not list eval mistakes there, only `#zeitnot #endgame #winnable`. It is fine to tag one yourself (`#zeitnot #tactic-3 #mate`).

**`#zeitnot #endgame #winnable`** goes on the first move of a game where all of these hold:

- under 20 s on the clock before the move
- 5 or fewer pieces in total, not counting kings and pawns
- eval from +5 to +10 for you. Above that, or with a forced mate, winning is easy, and missing it is a tactic mistake rather than an endgame to train
- you did not win the game

**Slow move limits**

| Time left before the move | 3+2 (with increment) | 3+0 (no increment) |
|---|---|---|
| 30 s or more | 22+ s | 18+ s |
| 20 to 30 s | 10+ s | 10+ s |
| Under 20 s | zeitnot, not tagged | zeitnot, not tagged |

- The limits are a slider for how many positions to review, not an oracle. They are set below what is undoubtedly slow (about 25 s in 3+2, 19-20 s in 3+0), because the positions just under it can be interesting too.
- So the tag is a guess, `#slow-S?`. When reviewing, delete the `?` to confirm, or remove the tag.
- Lower a limit to get more positions, for example if too many games are lost on time.

**Repeated mistakes.** Applies to `#mistake`, `#strategy` and `#tactic`. Merge a mistake into the previous one when it comes within 3 of your moves and the best move (or the opponent's refutation) is the same. The tags of the later one are replaced with `#repeat?`. If it also has a tag that is not a repeat, only that new tag stays, without `#repeat?`. The first occurrence becomes the exercise.

- A move with `#repeat` is not counted or turned into an exercise. When reviewing, delete the `?` to confirm, or replace `#repeat?` with the right tag if it is a separate mistake. Add `#repeat` yourself to repeats the tool does not see.

### 2.4 Tactic or strategy

The engine looks at two positions: before your move (what was missed) and after it (what was allowed). It always follows its own best line (`#fish-1`), not the game as played.

**Quiet position:** the top 3 moves are within 0.4 pawns, nobody is in check, and the best move is not a capture. The tool follows the best line to the first quiet position and counts material there. It looks up to 10 half-moves ahead, only to confirm that the gain lasts; the tactic itself must be settled within 8.

Rules, in order:

1. Mate within 4 moves missed or allowed: `#tactic-N #mate`.
2. Material has changed by a pawn or more at the first quiet position, and N is 8 or less: `#tactic-N?`. A longer tactic is not tagged by this rule.
3. One move is better than every other by 1.5+ pawns, before or after your move: `#tactic?`.
4. No lasting material change within 8 half-moves, and no single best move by 1+ pawn: `#strategy?`.
5. Anything else: `#mistake?`.

**How N is found.** Count half-moves along the best line until material changes by a pawn or more and stays changed for the next two half-moves. For a missed tactic, counting starts with the move you should have played; for an allowed one, your move is 1 and the opponent's reply is 2. With `#mate`, N comes from the engine's mate distance.

False positive = your strategy note called a tactic. False negative = your tactic note not recognised.

**Show the threat.** Each tactic, missed or allowed, gets the line that follows if the other side passes, 1-2 moves deep, because that is what makes the threat visible. A red arrow for the threat is added using "%cal".

### 2.5 Slow moves are a category of their own

A long think means the position was unclear or misjudged. It is worth training even when the move was fine.

- The tool suggests the cause by asking what would happen if you could pass. It compares the eval of the best move with the eval after passing. Under about 1.8 pawns, nothing is urgent: `#quiet?`. Above that, or when in check, something concrete is going on: `#calc?`. 
- The training goal is to recognise when a move is safe to play, not to move after a fixed number of seconds.

### 2.6 Your annotations are the tool's test data

- The 229 annotated games exist to tune and test the tool. The 200+ pending games should not need the same manual work.
- Tune on the first three studies, test on the last one, which is annotated most consistently.
