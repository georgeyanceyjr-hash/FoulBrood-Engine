Test-only fix for Nokamute 1.0.3 (github.com/edre/nokamute, tag v1.0.3): its search can return no move in long
repetition loops and player.rs:168 then panics. Apply nokamute-fix.patch, cargo build --release. crash-test.txt
reproduces the panic on the original (pipe it into the binary).
