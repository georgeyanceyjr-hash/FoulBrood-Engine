<p align="center"><img src="docs/foulbrood-bee.png" alt="FoulBrood bee" width="140"></p>

# FoulBrood Engine: a free Hive AI

**Swarm Global. Hive Local.**

> **Just want to play it?** Get the **[FoulBrood app](https://github.com/georgeyanceyjr-hash/Foulbrood/releases/latest)**
> for Mac and Windows. The engine comes built in, so there's nothing else to install, and it can also analyse your
> games and run your own bot on hivegame.com. The downloads below are the engine on its own, for people who
> already use a Hive viewer such as MzingaViewer.

FoulBrood Engine is a free, open-source AI for the board game **Hive** (base game plus the Mosquito, Ladybug and
Pillbug expansions), with its own opening book. It speaks the **Universal Hive Protocol (UHP)**, so it plugs into any
UHP viewer: the [FoulBrood app](https://github.com/georgeyanceyjr-hash/Foulbrood), **MzingaViewer** and others,
just like Mzinga and Nokamute. You can also play it online on [hivegame.com](https://hivegame.com) as the bot
**HotFrass**.

## Download

**[FoulBrood Engine v1.0](https://github.com/georgeyanceyjr-hash/FoulBrood-Engine/releases/latest)**: Mac (Apple Silicon)
and Windows 10/11 (64-bit). Unzip, keep the four files together, and point your Hive viewer at `foulbrood-engine`.
Each zip has a README with first-run steps.

## How strong is it?

Before release it played **Nokamute** (a well-known open-source Hive engine) with real game clocks, both
engines on 8 threads, Nokamute choosing its own openings:

| Time control | Won | Drawn | Lost |
|---|---|---|---|
| 1 min + 2 s | 128 | 0 | 0 |
| 3 min + 3 s | 64 | 0 | 0 |
| 5 min + 4 s | 32 | 0 | 0 |

## Build from source

    cargo build --release

The program is `target/release/thoraxrex` (the engine's development name was ThoraxRex). Put
`foulbrood-net.txt`, `foulbrood-policy.txt` and `foulbrood-book.txt` from a release zip beside it.
Options: `Threads`, `HashMB`. Set `TR_BOOK=none` to play without the book.

## What it is

- Rules core checked against reference move counts (perft depth 6 = 192,353,904) and random positions.
- Search: iterative-deepening alpha-beta with a transposition table, threads, null move, late-move reductions
  and a queen-pressure quiescence search.
- Evaluation: a small neural net (64x32) over hand-built features plus queen-neighbourhood and pillbug inputs,
  trained on the engine's own games.
- Opening book looked up in all 12 orientations of the board.
- Analyses positions that have no move history (the viewer's "Set up position").
- Reports its score to the viewer (`FoulBroodScore` lines) and supports `Threads`, `HashMB`.

## What is in this repository (it is also the project's backup)

| Folder | Contents |
|---|---|
| `src/`, `Cargo.toml` | the engine |
| `h2h/` | every tested version as built for Apple Silicon, each with its net (`v213` = version 1.0; `v214` = the same with a faster net evaluation, installed 24 Nov 2026 after 54.5/96 against v213; `v215` = v214 with net q15, trained with 4,000 added depth-6 self-play games, installed 25 Nov 2026 after 117.5/200 and 108/200 against q12; `v216` = the same with net q17, a second round of 4,000 depth-6 games played by q15, installed 25 Nov 2026 after 115.5/200 and 113/200 against q15) |
| `tools/` | match runner, training script (`train_qn.py`), nets (`net_*.txt`), weight sets, test and book tools |
| `queue/` | the job files that produced each result, in order: they are the record of how every net was made |
| `results/datagen/` | the self-play games each net was trained on (`sp2` to `sp11`) |
| `results/summary-*.txt` | the score of every test match |
| `*.rs` in the top folder | earlier variants of the evaluation and search that were tested and set aside |
| `cloud-tools/` | scripts used off the Mac: book building and checking, loss analysis, symmetry and set-up tests |
| `run_queue.command`, `tools/par.command` | the queue runner and the parallel match script |

To retrain a net from the games here: build the engine, turn each `results/datagen/spN_train.jsonl` into
features with `thoraxrex dumpfeat <games> <out.csv> extra`, then run `tools/train_qn.py` as the newest
`queue/*loop*.job` shows.

## Game records and opening sources

- `tools/bots_arch*.jsonl`, `tools/arch_mv.jsonl`, `tools/top_mv.jsonl`, `tools/hg_*.jsonl` and
  `game-records/hivegame-top1900-7289.jsonl.gz`: public game records from hivegame.com, which the opening book and
  some training starts were built from.
- `hivegame-bot/games.jsonl`: HotFrass's own games played through the viewer, with the engine's score at each move.
- `cloud-tools/fbook/formi-opening-reference.json` and `formi-check.in`: opening lines taken from the published
  opening book of the bot Formi (hive-bugs.fly.dev/book), used as a reference for the next book. They are Formi's
  author's work, included here only so the book can be rebuilt.

## What is not here

- The feature tables in `data/` (about 2 GB, with single files too large for GitHub). They are regenerated from the
  self-play games as above.
- Nokamute, used as a test opponent (`ref/`), which has its own home.
- Match logs move by move (`results/par-*`, `results/games-*`); the summaries are kept.

## Licence

MIT. See `LICENSE`.
