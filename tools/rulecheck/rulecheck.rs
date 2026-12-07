// Compare FoulBrood's rules with hivegame.com's engine. stdin: one JSON object per game
// {"id":..,"moves":[...],"tq":bool,"fb":[{"k":ply,"status":"InProgress","valid":[...]}...]}
// For each listed ply: replay moves[..k] with hivegame, compare status and the legal move set.
use hive_lib::{Bug, GameStatus, GameType, Piece, Position, State};
use std::collections::{BTreeSet, HashSet};
use std::io::BufRead;
use std::str::FromStr;

fn legal(state: &State) -> HashSet<(Piece, Position)> {
    let color = state.turn_color;
    let mut set = HashSet::new();
    for ((piece, _), targets) in state.board.moves(color) {
        for t in targets { set.insert((piece, t)); }
    }
    let spawns: Vec<Position> = state.board.spawnable_positions(color).collect();
    for pieces in state.board.reserve(color, state.game_type).values() {
        if let Some(piece) = pieces.first().and_then(|p| Piece::from_str(p).ok()) {
            if piece.bug() == Bug::Queen && !state.queen_allowed() { continue; }
            if piece.bug() != Bug::Queen && state.queen_required_now(color) { continue; }
            for &t in &spawns { set.insert((piece, t)); }
        }
    }
    set
}

fn parse(state: &State, mv: &str) -> Result<(Piece, Position), String> {
    let mut it = mv.splitn(2, ' ');
    let p = it.next().unwrap();
    let pos = it.next().unwrap_or("");
    let piece: Piece = p.parse().map_err(|e| format!("{e:?}"))?;
    let target = if pos.is_empty() {
        Position::from_string("", &state.board).map_err(|e| format!("{e:?}"))?
    } else if !pos.starts_with(['-', '/', '\\']) && !pos.ends_with(['-', '/', '\\']) {
        let d = Piece::from_str(pos).map_err(|e| format!("{e:?}"))?;
        state.board.position_of_piece(d).ok_or("dest not on board")?
    } else {
        Position::from_string(pos, &state.board).map_err(|e| format!("{e:?}"))?
    };
    Ok((piece, target))
}

fn status(state: &State) -> String {
    match &state.game_status {
        GameStatus::Finished(r) => format!("{r:?}"),
        s => format!("{s:?}"),
    }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    let stdin = std::io::stdin();
    let (mut checked, mut bad) = (0u64, 0u64);
    for line in stdin.lock().lines() {
        let line = line.unwrap();
        if line.trim().is_empty() { continue; }
        let v: serde_json::Value = serde_json::from_str(&line).unwrap();
        let id = v["id"].as_str().unwrap_or("?").to_string();
        let moves: Vec<String> = v["moves"].as_array().unwrap().iter().map(|x| x.as_str().unwrap().to_string()).collect();
        let tq = v["tq"].as_bool().unwrap_or(true);
        let gt = GameType::from_str(v["gt"].as_str().unwrap_or("Base+MLP")).unwrap();
        let mut state = State::new(gt, tq);
        let fb = v["fb"].as_array().unwrap();
        let mut fi = 0;
        let mut k = 0usize;
        loop {
            while fi < fb.len() && fb[fi]["k"].as_u64().unwrap() as usize == k {
                let e = &fb[fi]; fi += 1; checked += 1;
                let fst = e["status"].as_str().unwrap();
                let hst = status(&state);
                let hfin = matches!(state.game_status, GameStatus::Finished(_) | GameStatus::Adjudicated);
                let ffin = fst != "InProgress" && fst != "NotStarted";
                if hfin != ffin || (hfin && !hst.contains(match fst { "WhiteWins" => "White", "BlackWins" => "Black", "Draw" => "Draw", _ => "?" })) {
                    bad += 1; println!("STATUS {id} ply {k}: hivegame {hst} foulbrood {fst}");
                }
                if hfin || ffin { continue; }
                let h = legal(&state);
                let shut = state.board.is_shutout(state.turn_color, state.game_type);
                let valid: Vec<String> = e["valid"].as_array().unwrap().iter().map(|x| x.as_str().unwrap().to_string()).collect();
                if shut || h.is_empty() {
                    if !(valid.len() == 1 && valid[0] == "pass") { bad += 1; println!("PASS {id} ply {k}: hivegame pass, foulbrood {} moves", valid.len()); }
                    continue;
                }
                let mut fset = HashSet::new();
                let mut extra = BTreeSet::new();
                for m in &valid {
                    if m == "pass" { extra.insert("pass".to_string()); continue; }
                    match parse(&state, m) {
                        Ok(pt) => { if !h.contains(&pt) { extra.insert(m.clone()); } fset.insert(pt); }
                        Err(er) => { extra.insert(format!("{m} ({er})")); }
                    }
                }
                let missing: BTreeSet<String> = h.iter().filter(|pt| !fset.contains(pt)).map(|(p, t)| { let st = &state; match std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| st.move_notation(*p, *t))) { Ok((a, b)) => format!("{a} {b}"), Err(_) => format!("{p} to {t:?}") } }).collect();
                if !extra.is_empty() || !missing.is_empty() {
                    bad += 1;
                    println!("MOVES {id} ply {k}: foulbrood-only {:?} hivegame-only {:?}", extra, missing);
                }
            }
            if k >= moves.len() { break; }
            let m = &moves[k];
            let r = if m == "pass" { state.play_turn_from_history("pass", "") } else {
                let mut it = m.splitn(2, ' '); let p = it.next().unwrap(); let pos = it.next().unwrap_or("");
                state.play_turn_from_history(p, pos)
            };
            if let Err(e) = r { bad += 1; println!("REPLAY {id} ply {k}: hivegame rejects {m}: {e:?}"); break; }
            k += 1;
        }
    }
    println!("checked {checked} positions, {bad} differences");
}
