#!/usr/bin/env python3
"""Validate rules.json and report how many map segments each road rule matches in delhi.db.
usage: check_rules.py rules.json delhi.db
Exit 1 on schema errors. Unmatched road rules only produce warnings (the app will not enforce them)."""
import json, re, sqlite3, sys

rules_path, db_path = sys.argv[1], sys.argv[2]
d = json.load(open(rules_path, encoding="utf-8"))
errors = []
VEH = {"lcv", "mcv", "hcv"}
TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$|^24:00$")

nids = set()
for n in d.get("notifications", []):
    for k in ("id", "kind", "title", "authority", "ref", "summary"):
        if not n.get(k) and k != "ref":
            errors.append(f"notification {n.get('id')}: missing {k}")
    if n.get("kind") not in ("timing", "entry", "advisory"):
        errors.append(f"notification {n.get('id')}: bad kind")
    nids.add(n.get("id"))

def bbox_ok(b):
    return isinstance(b, list) and len(b) == 4 and b[0] < b[2] and b[1] < b[3] and 76.8 < b[0] < 77.4 and 28.3 < b[1] < 28.95

extents = {}
con = sqlite3.connect(db_path)
cur = con.cursor()
ids = set()
for r in d.get("rules", []):
    rid = r.get("id")
    if rid in ids: errors.append(f"duplicate rule id {rid}")
    ids.add(rid)
    if r.get("notification") not in nids: errors.append(f"{rid}: unknown notification")
    if not set(r.get("vehicles", [])) <= VEH or not r.get("vehicles"): errors.append(f"{rid}: bad vehicles")
    for w in r.get("windows", []):
        if len(w) != 2 or not all(TIME.match(x) for x in w): errors.append(f"{rid}: bad window {w}")
    if not r.get("windows"): errors.append(f"{rid}: no windows")
    if r.get("kind") == "road":
        if not r.get("names") or not bbox_ok(r.get("bbox")):
            errors.append(f"{rid}: road rule needs names and a valid bbox"); continue
        lon0, lat0, lon1, lat1 = r["bbox"]
        n = 0
        pts = []                                   # end points of every matched segment, for the start/end report
        for nm in r["names"]:
            for sid, a, b in cur.execute("SELECT id,a,b FROM seg WHERE name LIKE ?", (f"%{nm}%",)).fetchall():
                pa = cur.execute("SELECT lat,lon FROM node WHERE id=?", (a,)).fetchone()
                pb = cur.execute("SELECT lat,lon FROM node WHERE id=?", (b,)).fetchone()
                if not pa or not pb: continue
                la, lo = (pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2
                if r.get("from") and r.get("to"):
                    import math
                    fa, ta = r["from"], r["to"]; cl = math.cos(math.radians(fa[0]))
                    ddx, ddy = (ta[1] - fa[1]) * cl, ta[0] - fa[0]; l2 = ddx * ddx + ddy * ddy
                    px, py = (lo - fa[1]) * cl, la - fa[0]
                    t = (px * ddx + py * ddy) / l2 if l2 else 0.5
                    perp = abs(px * ddy - py * ddx) / math.sqrt(l2) if l2 else 0
                    if not (-0.02 <= t <= 1.02 and perp <= 0.5 * math.sqrt(l2) + 0.003): continue
                if lat0 <= la <= lat1 and lon0 <= lo <= lon1:
                    n += 1
                    pts.append((pa[0], pa[1])); pts.append((pb[0], pb[1]))
        if pts:
            pts = list(set(pts))
            best = (0, pts[0], pts[0])
            for i in range(len(pts)):
                for j in range(i + 1, len(pts)):
                    dd = (pts[i][0] - pts[j][0]) ** 2 + ((pts[i][1] - pts[j][1]) * 0.88) ** 2
                    if dd > best[0]: best = (dd, pts[i], pts[j])
            e1, e2 = sorted([best[1], best[2]], key=lambda q: q[1])           # west end first
            extents[rid] = {"name": r["name"], "segments": n, "end_a": [round(e1[0], 6), round(e1[1], 6)], "end_b": [round(e2[0], 6), round(e2[1], 6)],
                            "km_between_ends": round(best[0] ** 0.5 * 111.0, 2)}
            print(f"::notice::EXTENT {rid} {r['name']}: end A {e1[0]:.5f},{e1[1]:.5f}  end B {e2[0]:.5f},{e2[1]:.5f}  ({extents[rid]['km_between_ends']} km apart, {n} segments)")
        if not n:
            near = {}
            for nm, la, lo in cur.execute("SELECT s.name, (a.lat+b.lat)/2, (a.lon+b.lon)/2 FROM seg s JOIN node a ON a.id=s.a JOIN node b ON b.id=s.b WHERE s.name IS NOT NULL AND s.name<>''"):
                if lat0 <= la <= lat1 and lon0 <= lo <= lon1: near[nm] = near.get(nm, 0) + 1
            print(f"::notice::NAMES-IN-BOX {rid}: " + "; ".join(f"{k} ({v})" for k, v in sorted(near.items(), key=lambda kv: -kv[1])[:40]))
        tag = "notice" if n else "warning"
        print(f"::{tag}::{rid} {r['name']}: {n} road segments matched on the map" + ("" if n else " - rule will NOT be enforced; fix names/bbox"))
    elif r.get("kind") == "area":
        for a in r.get("areas", []):
            if not bbox_ok(a.get("bbox")): errors.append(f"{rid}: bad area bbox {a.get('name')}")
        print(f"::notice::{rid} {r['name']}: {len(r.get('areas', []))} areas")
    elif r.get("kind") == "path":
        wp = r.get("waypoints") or []
        if not (2 <= len(wp) <= 20) or not all(76.5 < q[1] < 77.8 and 28.0 < q[0] < 29.2 for q in wp):
            errors.append(f"{rid}: path rule needs 2-20 waypoints [lat, lon] inside Delhi")
        else:
            print(f"::notice::{rid} {r['name']}: path through {len(wp)} landmarks (the app finds the road between each pair)")
    else:
        errors.append(f"{rid}: kind must be road, area or path")

json.dump(extents, open('rule_extents.json', 'w'), indent=1)
for e in errors: print(f"::error::{e}")
sys.exit(1 if errors else 0)
