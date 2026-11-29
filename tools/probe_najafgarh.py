import sqlite3, sys
con = sqlite3.connect(sys.argv[1]); cur = con.cursor()
box = (28.596, 76.960, 28.628, 77.005)     # lat0, lon0, lat1, lon1 around Najafgarh town
print("::notice::PROBE places")
for k in ("dhansa", "chawla", "delhi gate", "church", "primary health", "phirni", "fitni", "circular", "bus stand", "stand", "gate", "chowk", "chauraha"):
    rows = cur.execute("SELECT name,kind,lat,lon FROM place WHERE lname LIKE ? AND lat BETWEEN ? AND ? AND lon BETWEEN ? AND ? LIMIT 12", (f"%{k}%", box[0], box[2], box[1], box[3])).fetchall()
    for r in rows: print(f"::notice::PLACE [{k}] {r[0]} | {r[1]} | {r[2]:.5f},{r[3]:.5f}")
print("::notice::PROBE roads (name, class, segments, centre)")
q = """SELECT COALESCE(NULLIF(s.name,''),'(unnamed)'), s.cls, COUNT(*), AVG((a.lat+b.lat)/2), AVG((a.lon+b.lon)/2)
FROM seg s JOIN node a ON a.id=s.a JOIN node b ON b.id=s.b
WHERE (a.lat+b.lat)/2 BETWEEN ? AND ? AND (a.lon+b.lon)/2 BETWEEN ? AND ? AND s.cls<=6
GROUP BY 1,2 ORDER BY 3 DESC LIMIT 60"""
for r in cur.execute(q, (box[0], box[2], box[1], box[3])): print(f"::notice::ROAD {r[0]} | cls {r[1]} | {r[2]} segs | {r[3]:.5f},{r[4]:.5f}")
