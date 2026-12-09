# Final real-clock check of the release engine v Nokamute (9 Dec, George: "schedule 1 and 2").
# usage (from a queue job): tools/finalnk.sh CLOCK GAMES SEED
# The installed engine and book (v13a), the bot's time per move (match.py), FoulBrood 8 threads, Nokamute 4 threads,
# no forced openings (Nokamute varies its own), one game at a time. TR_EXT=1 if the 9 Dec thinking-longer test won (>= 36/64).
export PATH="$HOME/.cargo/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
[ -f queue/NO-TESTS ] && exit 0
unset TR_BOOK TR_POLICY TR_NET TR_EXT
CLK=$1; N=$2; SEED=$3
E=$HOME/Documents/Codex/FoulBroodData/Engines; LOG=results/bignet.log; NK=$E/Nokamute/nokamute; IB=$E/ThoraxRex/thoraxrex
EXT=$(grep " ext: TR_EXT=1 v TR_EXT=0 (8 threads each, 1+2 bot time)" $LOG | tail -1 | sed -n 's/.*: \([0-9]*\) games, \([0-9]*\) won, \([0-9]*\) drawn.*/\2 \3/p')
X=""; if [ -n "$EXT" ] && awk -v w="${EXT% *}" -v d="${EXT#* }" 'BEGIN{exit !(w+d/2>=36)}'; then X=1; IB=$PWD/h2h/ext/thoraxrex; cp $E/ThoraxRex/thoraxrex-book.txt h2h/ext/; export TR_BOOK=$E/ThoraxRex/thoraxrex-book.txt TR_EXT=1; fi
TAG=final$(echo $CLK | tr -d '+')-$(date +%m%d-%H%M)
MATCH_CLOCK=$CLK MATCH_NOOPEN=1 MATCH_RANDOMOPEN_B=1 MATCH_ERRDIR=results/err MATCH_THREADS_A=8 MATCH_THREADS_B=4 MATCH_GAMES=results/games-$TAG-1.txt \
  python3 -u tools/match.py $IB "$NK" $N 2 Base+MLP $SEED > results/par-$TAG-1.log 2>&1
echo "$(date +%H:%M) FINAL REAL GAME ($CLK bot time, FoulBrood 8 threads${X:+ + TR_EXT}, book v13a; Nokamute 4 threads) v Nokamute: $(cat results/par-$TAG-*.log | awk '/^game [0-9]+:/{n++; c=($0~/as White/)?"W":"B"; if($0~/Draw/){d++;dd[c]++} else if(($0~/as White: WhiteWins/)||($0~/as Black: BlackWins/)){w++;ww[c]++} else {l++;ll[c]++}} END{printf "%d games: %d won, %d drawn, %d lost (as White %d-%d-%d, as Black %d-%d-%d)", n,w,d,l,ww["W"],dd["W"],ll["W"],ww["B"],dd["B"],ll["B"]}')" | tee -a $LOG
exit 0
