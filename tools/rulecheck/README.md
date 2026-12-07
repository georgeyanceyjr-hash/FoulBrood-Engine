# Rules check against hivegame.com's engine (7 Dec)

`rulecheck.rs` is built against hivegame.com's own engine crate (hiveboardgame/hive, `engine/src`, copied beside
this Cargo.toml as `src/`). `drive.py ENGINE N [shuffle [START]]` asks a FoulBrood build for its legal moves and game
state after every move of: HotFrass's hivegame.com games, the test-match games, and N random (or "shuffle", built to
repeat positions) games; `rulecheck < out.jsonl` replays each with hivegame's engine and prints every difference.

7 Dec result (board_rules.rs): 0 differences in 123,228 positions (legal moves, wins, draws) and 0 in 238,000
positions of shuffle games (1,300+ repetition draws).
