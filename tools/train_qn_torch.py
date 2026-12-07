"""Eval-net trainer on the GPU (PyTorch: Apple MPS, CUDA, else CPU). Same inputs, network and
output file as train_qn.py, so nets it writes load in the engine unchanged:
  python3 train_qn_torch.py NF files out [H1 H2 LAM EPOCHS]
Rows from `thoraxrex dumpfeat`: NF own features, NF opponent features, CSVX extra cols,
search score (side to move, may be empty), result. Target = LAM*sigmoid(score/K)+(1-LAM)*result.
Env: WD weight decay, EXTRA extra inputs, CSVX, BATCH (4096), LR (2e-3).
LAM_END: Stockfish-style lambda schedule, LAM at the first epoch moving linearly to LAM_END at the last
(e.g. LAM 1.0 -> LAM_END 0.75); validation always uses the final mix, so epochs stay comparable.
Keeps the epoch with the best validation loss.
TEACHER=<net file>, TEACHER_W (0.5): distillation; the target becomes TEACHER_W*teacher prediction + (1-TEACHER_W)*the usual
mix (the teacher is any net of the same inputs, e.g. a bigger, slower one).
INIT=<net file>: fine-tune that net (same sizes; its input scaling is kept) instead of starting from random weights;
then a net is written only if it beats the starting net's validation loss. Use a lower LR (e.g. 5e-4)."""
import os, sys, time, numpy as np, torch, torch.nn as nn

NF = int(sys.argv[1]); files = sys.argv[2].split(','); out = sys.argv[3]
VAL = {f[4:] for f in files if f.startswith('val:')}; files = [f[4:] if f.startswith('val:') else f for f in files]
H1 = int(sys.argv[4]) if len(sys.argv) > 4 else 32; H2 = int(sys.argv[5]) if len(sys.argv) > 5 else 32
LAM = float(sys.argv[6]) if len(sys.argv) > 6 else 0.5; LAM_END = float(os.environ.get('LAM_END', '') or LAM); EPOCHS = int(sys.argv[7]) if len(sys.argv) > 7 else 20
K = 333.0
WD = float(os.environ.get('WD', '0')); EXTRA = int(os.environ.get('EXTRA', '0')); CSVX = int(os.environ.get('CSVX', '288'))
B = int(os.environ.get('BATCH', '4096')); LR = float(os.environ.get('LR', '2e-3'))
dev = 'mps' if torch.backends.mps.is_available() else ('cuda' if torch.cuda.is_available() else 'cpu')
ncols = 2 * (NF - 1) + EXTRA
t0 = time.time()

# Rows are written straight into one preallocated float32 array (4M rows x 408 inputs is about 6.6 GB).
counts = [sum(1 for _ in open(f)) for f in files]; total = sum(counts)
X = np.empty((total, ncols), np.float32); S = np.empty(total, np.float32); R = np.empty(total, np.float32); isval = np.zeros(total, bool)
r = 0
for f, n in zip(files, counts):
    isval[r:r + n] = f in VAL
    for line in open(f):
        p = line.rstrip('\n').split(',')
        X[r, :NF - 1] = p[:NF - 1]; X[r, NF - 1:2 * (NF - 1)] = p[NF:2 * NF - 1]
        if EXTRA: X[r, 2 * (NF - 1):] = p[2 * NF:2 * NF + EXTRA]
        sc, res = p[2 * NF + CSVX], float(p[2 * NF + CSVX + 1])
        S[r] = 1 / (1 + np.exp(-float(sc) / K)) if sc != '' else np.nan; R[r] = res
        r += 1
rng = np.random.default_rng(1)
if not isval.any(): isval[rng.permutation(total)[:total // 10]] = True
vi = np.where(isval)[0]; ti = np.where(~isval)[0]
S1 = np.zeros(ncols); S2 = np.zeros(ncols)  # training-row mean and std, in chunks (no 6 GB copy)
for s0 in range(0, total, 200000):
    c = X[s0:s0 + 200000][~isval[s0:s0 + 200000]].astype(np.float64); S1 += c.sum(0); S2 += (c * c).sum(0)
mean = (S1 / len(ti)).astype(np.float32); std = (np.sqrt(np.maximum(S2 / len(ti) - (S1 / len(ti)) ** 2, 0)) + 1e-6).astype(np.float32)
INIT = os.environ.get('INIT')
if INIT:
    L = [l.split() for l in open(INIT)]
    assert [int(v) for v in L[0]] == [ncols, H1, H2], f'INIT net sizes {L[0]} differ from {ncols} {H1} {H2}'
    IW = [np.array(l, np.float32) for l in L[1:9]]
    mean, std = IW[0], IW[1]  # keep the starting net's input scaling, or its weights would mean something else
TEACHER = os.environ.get('TEACHER'); TW = float(os.environ.get('TEACHER_W', '0.5'))
if TEACHER:  # the teacher's win probability for every row, from the raw inputs and the teacher's own scaling
    L = [l.split() for l in open(TEACHER)]; tin, th1, th2 = (int(v) for v in L[0])
    assert tin == ncols, f'teacher inputs {tin} differ from {ncols}'
    TWs = [torch.from_numpy(np.array(l, np.float32)).to(dev) for l in L[1:9]]
    tm, ts, w1, b1, w2, b2, w3, b3 = TWs; w1 = w1.reshape(th1, tin); w2 = w2.reshape(th2, th1); w3 = w3.reshape(1, th2)
    T = np.empty(total, np.float32)
    with torch.no_grad():
        for s0 in range(0, total, 262144):
            x = (torch.from_numpy(X[s0:s0 + 262144]).to(dev) - tm) / ts
            h = torch.clamp(torch.clamp(x @ w1.T + b1, 0, 8) @ w2.T + b2, 0, 8)
            T[s0:s0 + 262144] = torch.sigmoid((h @ w3.T + b3).squeeze(-1)).cpu().numpy()
    print(f'teacher {TEACHER} ({th1}/{th2}) scored {total} rows, weight {TW}, {time.time()-t0:.0f}s', flush=True)
X -= mean; X /= std  # in place: only one copy on the CPU side
# One GPU tensor past 2^31 elements breaks silently on Apple's MPS (the loss stops moving), so the rows go to the
# device in blocks well under that, and each batch is gathered from the blocks.
C = max(1, (2**30) // ncols)  # rows per block
Xs = [torch.from_numpy(X[s0:s0 + C]).to(dev) for s0 in range(0, total, C)]
St = torch.from_numpy(S).to(dev); Rt = torch.from_numpy(R).to(dev); hasS = ~torch.isnan(St); St = torch.nan_to_num(St)
Tt = torch.from_numpy(T).to(dev) if TEACHER else None
def targets(lam):
    y = torch.where(hasS, lam * St + (1 - lam) * Rt, Rt)
    return TW * Tt + (1 - TW) * y if TEACHER else y
Yt = targets(LAM_END); Yval = Yt  # validation always against the final mix
if dev != 'cpu': del X
tit = torch.from_numpy(ti).to(dev); vit = torch.from_numpy(vi).to(dev)
BIG = len(Xs) > 1
def rows(b, Y=None):  # a batch of inputs and targets on the device
    Y = Yval if Y is None else Y
    if not BIG:
        return Xs[0][b], Y[b]
    k = torch.div(b, C, rounding_mode='floor'); out = torch.empty((len(b), ncols), device=dev)
    for j in range(len(Xs)):
        m = k == j
        if bool(m.any()): out[m] = Xs[j][b[m] - j * C]
    return out, Y[b]
print(f'loaded {total} rows, {ncols} inputs in {time.time()-t0:.0f}s, device {dev}' + (f' ({len(Xs)} blocks)' if BIG else ''), flush=True)

torch.manual_seed(1)
class Net(nn.Module):
    def __init__(s):
        super().__init__(); s.l1 = nn.Linear(ncols, H1); s.l2 = nn.Linear(H1, H2); s.l3 = nn.Linear(H2, 1)
        for l in (s.l1, s.l2): nn.init.kaiming_normal_(l.weight, nonlinearity='relu'); nn.init.zeros_(l.bias)
        nn.init.normal_(s.l3.weight, std=0.1); nn.init.zeros_(s.l3.bias)
    def forward(s, x):  # clipped ReLU 0..8, as in the engine
        return s.l3(torch.clamp(s.l2(torch.clamp(s.l1(x), 0, 8)), 0, 8)).squeeze(-1)
net = Net()
if INIT:
    with torch.no_grad():
        net.l1.weight.copy_(torch.from_numpy(IW[2].reshape(H1, ncols))); net.l1.bias.copy_(torch.from_numpy(IW[3]))
        net.l2.weight.copy_(torch.from_numpy(IW[4].reshape(H2, H1))); net.l2.bias.copy_(torch.from_numpy(IW[5]))
        net.l3.weight.copy_(torch.from_numpy(IW[6].reshape(1, H2))); net.l3.bias.copy_(torch.from_numpy(IW[7]))
net = net.to(dev)
opt = torch.optim.AdamW(net.parameters(), lr=LR, weight_decay=WD)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=LR, total_steps=EPOCHS * ((len(ti) + B - 1) // B))

def val_loss(ix):
    net.eval(); tot = 0.0
    with torch.no_grad():
        for s in range(0, len(ix), 65536):
            xb, yb = rows(ix[s:s + 65536]); tot += float(((torch.sigmoid(net(xb)) - yb) ** 2).sum())
    net.train(); return tot / len(ix)

best = (val_loss(vit), None, -1); init_loss = best[0]
print('val loss init', round(best[0], 5), flush=True)
if not np.isfinite(init_loss): sys.exit('the data gives no usable starting loss (nan/inf): no net written')
for ep in range(EPOCHS):
    lam = LAM + (LAM_END - LAM) * (ep / max(1, EPOCHS - 1)); Ytr = targets(lam) if LAM_END != LAM else Yval
    perm = tit[torch.randperm(len(tit), device=tit.device)]
    for s in range(0, len(perm), B):
        xb, yb = rows(perm[s:s + B], Ytr)
        loss = ((torch.sigmoid(net(xb)) - yb) ** 2).mean()
        opt.zero_grad(set_to_none=True); loss.backward(); opt.step(); sched.step()
    v = val_loss(vit)
    print('epoch', ep, 'train', round(val_loss(tit[:200000]), 5), 'val', round(v, 5), f'{time.time()-t0:.0f}s', flush=True)
    if ep == 0 and (not np.isfinite(v) or (v > init_loss + 0.002 if INIT else v > init_loss - 0.001)):
        sys.exit(f'stopped after the first epoch: not learning (val {v} from {init_loss}); no net written')
    if v < best[0]: best = (v, {k: t.detach().cpu().clone() for k, t in net.state_dict().items()}, ep)
if best[1] is None or not np.isfinite(best[0]) or best[0] > init_loss - (0.0001 if INIT else 0.002):
    sys.exit(f'did not learn (val {best[0]} from {init_loss}): no net written')
net.load_state_dict(best[1])
print('best epoch', best[2], 'val', round(best[0], 5), flush=True)
sd = {k: t.detach().cpu().numpy().astype(np.float32) for k, t in net.state_dict().items()}
with open(out, 'w') as f:
    f.write(f'{ncols} {H1} {H2}\n')
    for arr in (mean, std, sd['l1.weight'].ravel(), sd['l1.bias'], sd['l2.weight'].ravel(), sd['l2.bias'],
                sd['l3.weight'].ravel(), sd['l3.bias']):
        f.write(' '.join(f'{v:.6g}' for v in arr) + '\n')
    f.write(f'{K}\n')
print('wrote', out)
