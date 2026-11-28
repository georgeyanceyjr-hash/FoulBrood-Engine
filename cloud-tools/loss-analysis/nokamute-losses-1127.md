# The 7 losses to Nokamute (27 Nov, 393/400)

User goal: **100% against Nokamute before the release.**

Match: installed v220 (net q19, no book) v Nokamute, 2 s a move, 1 thread, first 2 plies random (MATCH_RANDPLIES=2).
Replay: each position searched again for 3 s with 4 threads (`replay_losses.py`, output in
`nokamute-losses-1127-replay.txt`; evals on the viewer scale, +100 = White wins).

| # | We | Plies | What happened |
|---|----|-------|---------------|
| 1 | White | 38 | Even to slightly better until ply 25, then **ply 27 wG1 wB1-** drops +41 → −47; lost quickly. One-move collapse. |
| 2 | Black | 41 | Slow slide from 0 to about −50 by ply 18 (our queen side boxed in), then White's attack converts. |
| 3 | Black | 27 | Slow slide to −50 by ply 12; **ply 18 bL bB1\** (engine with more time prefers bB2 bB1-) and it flips to +83 for White. |
| 4 | Black | 35 | Even until ply 13, then gradually worse; **ply 22 bA2 bS1\** (prefers bL bS1\) and it flips to lost. |
| 5 | Black | 55 | Slow slide to −90 by ply 26 (White's beetles on our queen); we nearly saved it (+30 at ply 40) but **ply 44 bL bS1-** loses. |
| 6 | White | 46 | **We were winning +98 for 20 plies** and blundered at **ply 39 wL /wA2**: with more time the engine plays the pillbug throw bG1 wS1\ and stays winning. A mate for Black followed at once. |
| 7 | Black | 33 | Slow slide to −51 by ply 22; **ply 24 bS1 bB2/** (prefers bA3 bB2-) and White's ladybug finishes. |

## Patterns
1. **5 of 7 losses as Black**, mostly a slow positional slide in plies 8-20: Black's queen gets boxed in by early
   White beetles / mosquito while we develop ants. The opening from odd first moves (random plies) matters; the
   book will hide some of it, but the eval itself misjudges these structures.
2. **Late one-move collapses at 2 s / 1 thread** (games 1, 3, 4, 6, 7): each time a deeper search (3 s, 4 threads)
   finds a different move. Typical theme: a defensive resource with the pillbug or ladybug we did not see, or
   the opponent's mate threat around our queen that appears just beyond the horizon.
3. Game 6 is the worst: a won game lost in one move. Search should never let a +98 position become a forced loss;
   look at mate-threat detection near our queen (check extensions / threat search when the queen has 4-5 neighbours).

## Next (after the release-week book work)
- Turn each loss position before the collapse into a test: the engine at match speed must find the saving move.
- Threat detection around our own queen at low depth (pillbug/ladybug/beetle drops), and when winning.
- Black-side eval: positions from plies 8-20 of these games with the queen boxed in; add to training.
- Re-run v Nokamute (1,000 games) as the release gate: target 100%.

## Batches of 96 v Nokamute, 28 Nov (same 96 openings each time; 2 random plies)
| Batch | Setting | Score | Non-wins |
|---|---|---|---|
| A1 | as installed | 93.5/96 | 2 L, 1 D |
| B1 | whole 2 s (TR_SOFT=100) | 83/87 (one shard stopped: Nokamute crashed, rc=101) | 4 L |
| C1 | whole 2 s + partial iteration | 89/96 | 7 L |

Using the whole time does not help (if anything worse); default kept.
**11 of the 14 non-wins are as Black**, and the same openings lose across batches: White starting with the
mosquito (wM first, 6 of 14), wG1;bL, wL;bG1, wP;bM, wM;bA1. So it is systematic, not luck: the random first
moves put us in openings our nets have rarely seen (they are trained on normal openings).
Next: A2 (A1 repeated, to measure noise), D1 caution (TR_CAUTION=30), D2 depth-4 extension (TR_EXT4=1);
then self-play from random 2-4 ply openings (both colours) so the nets learn these positions.
