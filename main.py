# Shortest Path Blitz — fastest solver
#
# Reads one case from /input/<id>.in, writes answers to /output/<id>.out.
# (stdin is closed and stdout is not read by the grader, so files are used.)
# The directories come from MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR when set
# (the harness sets them to its mount stand-ins under the process driver),
# defaulting to /input and /output (the real mounts under Docker).
#
# Method: grouped Dijkstra, once per distinct query source, with early stop
# as soon as that source's targets are all settled, plus a (source, target)
# pair cache (repeated query pairs are answered from the first run).
# Exact integer arithmetic throughout; answers can pass 2**53, so no floats
# are used anywhere.
#
# Speed notes:
# - Parsing uses the C scanner in _json (no `import json`, which costs
#   ~9 ms of import time) over a comma-translated copy of the file, with a
#   plain map(int, data.split()) fallback if the scanner is unavailable or
#   the result fails a length sanity check.
# - The graph is a list of per-node lists of (neighbour, weight) tuples,
#   built in one linear pass.
# - The heap stores one packed integer per entry, dist * N + node, instead
#   of (dist, node) tuples, which avoids tuple allocation and comparison.
# - dist/seen use a version stamp so no O(N) array is cleared per source.
# - Leaf-skip: a settled node with no outgoing edges that is not a target
#   is never pushed; it cannot lead anywhere.
# - When every edge weight is <= 64, Dijkstra runs on Dial buckets (a
#   circular array of C+1 lists with a bitmask of non-empty buckets) instead
#   of the heap; the queued distances then span at most C, so the buckets
#   are exact. Weights here reach 10**12, so this path is off by default.
# - M == 0 is answered directly (0 when s == t, else -1) with no search.
# - Output is written with a single os.write and the process exits with
#   os._exit to skip interpreter teardown; nothing is buffered.

import os
from heapq import heappush, heappop

_TR = str.maketrans(" \n", ",,")


def _fast_parse(data):
    """Parse all ints in data with the _json C scanner; None on failure."""
    try:
        import _json

        class _Dec:
            object_hook = None
            object_pairs_hook = None
            parse_float = float
            parse_int = int
            parse_constant = None
            strict = True

        s = data.decode().translate(_TR)
        if s.endswith(","):
            s = s[:-1]
        return _json.make_scanner(_Dec())("[" + s + "]", 0)[0]
    except Exception:
        return None


def _run_heap(adj, n, s, tg, ans, dist, seen, stamp, push, pop):
    """Heap Dijkstra from source s; tg maps target -> [query indices]."""
    dist[s] = 0
    seen[s] = stamp
    heap = [s]
    rem = len(tg)
    tget = tg.get
    while heap:
        key = pop(heap)
        d, u = divmod(key, n)
        if d != dist[u]:
            continue
        lst = tget(u)
        if lst is not None:
            for qi in lst:
                ans[qi] = d
            rem -= 1
            if rem == 0:
                return
        for v, wv in adj[u]:
            nd = d + wv
            if seen[v] != stamp or nd < dist[v]:
                dist[v] = nd
                seen[v] = stamp
                if adj[v] or tget(v) is not None:
                    push(heap, nd * n + v)


def _run_dial(adj, s, tg, ans, dist, seen, stamp, nb):
    """Dial-bucket Dijkstra from source s; valid only if max weight < nb.

    Queued distances span at most C = nb - 1 (a node is queued from a popped
    node at distance <= the current minimum, plus an edge of at most C), so
    bucket index dist % nb is unambiguous and buckets are visited in order.
    A bitmask tracks non-empty buckets; the next bucket is the lowest set
    bit at or after the current position, wrapping around once.
    """
    dist[s] = 0
    seen[s] = stamp
    tget = tg.get
    rem = len(tg)
    buckets = [[] for _ in range(nb)]
    buckets[0].append(s)
    mask = 1
    cur = 0
    while mask:
        pos = cur % nb
        mm = mask >> pos
        if mm:
            k = (mm & -mm).bit_length() - 1
            cur += k
            pos += k
        else:
            k = (mask & -mask).bit_length() - 1
            cur += nb - pos + k
            pos = k
        buck = buckets[pos]
        while buck:
            u = buck.pop()
            if dist[u] != cur:
                continue
            lst = tget(u)
            if lst is not None:
                for qi in lst:
                    ans[qi] = cur
                rem -= 1
                if rem == 0:
                    return
            for v, wv in adj[u]:
                nd = cur + wv
                if seen[v] != stamp or nd < dist[v]:
                    dist[v] = nd
                    seen[v] = stamp
                    b = nd % nb
                    if not buckets[b]:
                        mask |= 1 << b
                    buckets[b].append(v)
        mask &= ~(1 << pos)


def solve(n, m, q, nums):
    """nums is the flat parsed input; returns the list of Q answers."""
    # Group queries by source, then by target (this dedupes repeated pairs).
    bysrc = {}
    qb = 3 + 3 * m
    for qi, (s, t) in enumerate(zip(nums[qb::2], nums[qb + 1::2])):
        d = bysrc.get(s)
        if d is None:
            bysrc[s] = {t: [qi]}
        else:
            lst = d.get(t)
            if lst is None:
                d[t] = [qi]
            else:
                lst.append(qi)

    ans = [-1] * q

    if m == 0:
        # No edges: only s == t is reachable, at distance 0.
        for s, d in bysrc.items():
            lst = d.get(s)
            if lst is not None:
                for qi in lst:
                    ans[qi] = 0
        return ans

    # Per-node adjacency: adj[u] = [(v, w), ...]. Also track max weight.
    adj = [[] for _ in range(n)]
    maxw = 0
    idx = 3
    for _ in range(m):
        u = nums[idx]
        v = nums[idx + 1]
        w = nums[idx + 2]
        idx += 3
        adj[u].append((v, w))
        if w > maxw:
            maxw = w

    dist = [0] * n
    seen = [0] * n
    stamp = 0
    dial = maxw <= 64
    nb = maxw + 1
    for s, tg in bysrc.items():
        lst0 = tg.get(s)
        if len(tg) == 1 and lst0 is not None:
            for qi in lst0:
                ans[qi] = 0
            continue
        stamp += 1
        if dial:
            _run_dial(adj, s, tg, ans, dist, seen, stamp, nb)
        else:
            _run_heap(adj, n, s, tg, ans, dist, seen, stamp,
                      heappush, heappop)
    return ans


def main():
    inp = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    outd = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = os.listdir(inp)
    name = None
    for n in names:
        if n.endswith(".in"):
            name = n
            break
    if name is None:
        name = names[0]
    cid = name[:-3] if name.endswith(".in") else name

    with open(os.path.join(inp, name), "rb") as f:
        data = f.read()
    if data[:3] == b"\xef\xbb\xbf":
        data = data[3:]

    nums = _fast_parse(data)
    if not nums or len(nums) < 3:
        nums = list(map(int, data.split()))
    n, m, q = nums[0], nums[1], nums[2]
    if len(nums) != 3 + 3 * m + 2 * q:
        nums = list(map(int, data.split()))
        n, m, q = nums[0], nums[1], nums[2]

    ans = solve(n, m, q, nums)

    out = "\n".join(map(str, ans))
    if out:
        out += "\n"
    fd = os.open(os.path.join(outd, cid + ".out"),
                 os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    mv = memoryview(out.encode())
    while mv:
        w = os.write(fd, mv)
        mv = mv[w:]
    os.close(fd)
    os._exit(0)


main()
