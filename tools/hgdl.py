"""Download recent finished hivegame.com games (both players 1900+, or HotFrass in it) through the site's archive search.
usage: hgdl.py OUT.jsonl SINCE(YYYY-MM-DD) [KNOWN_IDS.json]
Rows: {id,w,b,status,conclusion,gt,rated,tb,inc,wr,br,fin,hist}. Same search the hivegame.com Archive page makes."""
import sys, json, struct, urllib.request, http.cookiejar, time

URL = 'https://hivegame.com/api/get_batch_from_options5269246679537133725'


def enc(v, out):
    def head(mt, n):
        if n < 24: out.append(mt << 5 | n)
        elif n < 256: out.extend([mt << 5 | 24, n])
        elif n < 65536: out.extend([mt << 5 | 25]); out.extend(struct.pack('>H', n))
        else: out.extend([mt << 5 | 26]); out.extend(struct.pack('>I', n))
    if v is None: out.append(0xf6)
    elif v is True: out.append(0xf5)
    elif v is False: out.append(0xf4)
    elif isinstance(v, int): head(0, v) if v >= 0 else head(1, -1 - v)
    elif isinstance(v, str): b = v.encode(); head(3, len(b)); out.extend(b)
    elif isinstance(v, list): head(4, len(v)); [enc(x, out) for x in v]
    elif isinstance(v, dict):
        head(5, len(v))
        for k, x in v.items(): enc(k, out); enc(x, out)


def dec(buf):
    p = [0]
    BRK = object()

    def ln(ai):
        if ai < 24: return ai
        n = {24: 1, 25: 2, 26: 4, 27: 8}.get(ai)
        if n is None: return -1
        r = int.from_bytes(buf[p[0]:p[0] + n], 'big'); p[0] += n; return r

    def item():
        b = buf[p[0]]; p[0] += 1; mt, ai = b >> 5, b & 31
        if mt == 7:
            if ai == 20: return False
            if ai == 21: return True
            if ai in (22, 23): return None
            if ai == 25: r = struct.unpack('>e', buf[p[0]:p[0] + 2])[0]; p[0] += 2; return r
            if ai == 26: r = struct.unpack('>f', buf[p[0]:p[0] + 4])[0]; p[0] += 4; return r
            if ai == 27: r = struct.unpack('>d', buf[p[0]:p[0] + 8])[0]; p[0] += 8; return r
            if ai == 31: return BRK
            return None
        n = ln(ai)
        if mt == 0: return n
        if mt == 1: return -1 - n
        if mt in (2, 3):
            if n < 0:
                parts = []
                while True:
                    x = item()
                    if x is BRK: break
                    parts.append(x)
                return 'bytes' if mt == 2 else ''.join(parts)
            s = bytes(buf[p[0]:p[0] + n]); p[0] += n
            return 'bytes' if mt == 2 else s.decode('utf-8', 'replace')
        if mt == 4:
            a = []
            if n < 0:
                while True:
                    x = item()
                    if x is BRK: break
                    a.append(x)
            else:
                for _ in range(n): a.append(item())
            return a
        if mt == 5:
            o = {}
            cnt = n
            while True:
                if cnt == 0: break
                k = item()
                if k is BRK: break
                o[k if isinstance(k, (str, int)) else json.dumps(k)] = item()
                cnt -= 1
            return o
        if mt == 6: return item()
    return item()


def main():
    out, since = sys.argv[1], sys.argv[2]
    known = set(json.load(open(sys.argv[3]))) if len(sys.argv) > 3 else set()
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    op.addheaders = [('User-Agent', 'FoulBrood-book-builder/1.0')]
    op.open('https://hivegame.com/archive', timeout=30).read()
    csrf = next((c.value for c in cj if c.name == '__Host-hive_csrf'), '')
    keep = {}; page = 1; oldest = '9999'
    while oldest >= since:
        opts = dict(player1=None, player2=None, fixed_colors=False, exclude_bots=False, only_tournament=False, rated=None, expansions=None,
                    speeds=["Bullet", "Blitz", "Rapid", "Classic", "Correspondence", "Untimed"], rating_min=None, rating_max=None, turn_min=None,
                    turn_max=None, date_start=None, date_end=None, result_filter="Any", batch_token=None, batch_size=50, page=page,
                    sort=dict(key="Date", ascending=False), game_progress="Finished", include_total=True, position_hash=None)
        body = bytearray(); enc(dict(options=opts), body)
        req = urllib.request.Request(URL, data=bytes(body), method='POST', headers={
            'Content-Type': 'application/cbor', 'Accept': 'application/cbor', 'X-CSRF-Token': csrf,
            'Origin': 'https://hivegame.com', 'Referer': 'https://hivegame.com/archive'})
        for attempt in range(5):
            try:
                x = dec(op.open(req, timeout=60).read()); break
            except Exception as e:
                print('retry', page, e, flush=True); time.sleep(5)
        else:
            sys.exit('download failed at page %d' % page)
        gs = x.get('games') or []
        if not gs: break
        for g in gs:
            s = dict(id=g.get('game_id'), w=(g.get('white_player') or {}).get('username'), b=(g.get('black_player') or {}).get('username'),
                     status=g.get('game_status'), conclusion=g.get('conclusion'), gt=g.get('game_type'), rated=g.get('rated'),
                     tb=g.get('time_base'), inc=g.get('time_increment'), wr=g.get('white_rating'), br=g.get('black_rating'),
                     fin=g.get('updated_at'), hist=g.get('history'))
            oldest = min(oldest, str(s['fin']))
            if s['id'] in known or not s['hist']: continue
            if ((s['wr'] or 0) >= 1900 and (s['br'] or 0) >= 1900) or 'HotFrass' in (s['w'], s['b']):
                keep[s['id']] = s
        print('page', page, 'oldest', oldest, 'kept', len(keep), flush=True)
        page += 1; time.sleep(0.3)
    with open(out, 'w') as f:
        for s in keep.values(): f.write(json.dumps(s) + '\n')
    print('saved', len(keep), 'games to', out)


main()
