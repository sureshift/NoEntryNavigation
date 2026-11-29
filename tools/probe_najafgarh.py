"""Replays the app's landmark-path rule on the Delhi map: finds the road between each pair of landmarks and prints which roads it uses."""
import heapq, math, sqlite3, sys
con = sqlite3.connect(sys.argv[1]); cur = con.cursor()
WP = [(28.61191, 76.97853, "Dhansa Stand"), (28.61477, 76.98177, "Church"), (28.61493, 76.98611, "Primary Health Centre"),
      (28.61228, 76.98563, "Delhi Gate"), (28.608999, 76.985287, "Chawla Stand"), (28.61191, 76.97853, "Dhansa Stand")]
nodes = {i: (la, lo) for i, la, lo in cur.execute("SELECT id,lat,lon FROM node WHERE lat BETWEEN 28.58 AND 28.64 AND lon BETWEEN 76.94 AND 77.03")}
adj = {}
for sid, a, b, ln, ow, name in cur.execute("SELECT id,a,b,len,oneway,name FROM seg WHERE name IS NOT 'x'"):
    if a in nodes and b in nodes:
        adj.setdefault(a, []).append((b, ln, sid, name or "(unnamed)"))
        if not ow: adj.setdefault(b, []).append((a, ln, sid, name or "(unnamed)"))
def d(p, q): return math.hypot(p[0]-q[0], (p[1]-q[1])*0.88)*111000
def nearest(p):
    best = min(nodes, key=lambda i: d(nodes[i], p)); return best, d(nodes[best], p)
tot = 0
for (la1, lo1, n1), (la2, lo2, n2) in zip(WP, WP[1:]):
    a, da = nearest((la1, lo1)); b, db = nearest((la2, lo2))
    dist = {a: 0}; prev = {}; pq = [(0, a)]
    while pq:
        c, u = heapq.heappop(pq)
        if c > dist.get(u, 1e18): continue
        if u == b: break
        for v, ln, sid, nm in adj.get(u, []):
            if c + ln < dist.get(v, 1e18): dist[v] = c + ln; prev[v] = (u, nm); heapq.heappush(pq, (c + ln, v))
    if b not in dist: print(f"::warning::LEG {n1} -> {n2}: NO PATH (snap {da:.0f} m / {db:.0f} m)"); continue
    names = {}; u = b
    while u != a:
        u, nm = prev[u]; names[nm] = names.get(nm, 0) + 1
    tot += dist[b]
    print(f"::notice::LEG {n1} -> {n2}: {dist[b]:.0f} m road, {d((la1,lo1),(la2,lo2)):.0f} m straight, snap {da:.0f}/{db:.0f} m, roads: " + ", ".join(f"{k} x{v}" for k, v in sorted(names.items(), key=lambda kv: -kv[1])))
print(f"::notice::LOOP total {tot:.0f} m")
