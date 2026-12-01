"""Prints map coordinates of the landmarks that the Delhi no-entry notifications use as start and end points."""
import sqlite3, sys
con = sqlite3.connect(sys.argv[1]); cur = con.cursor()
KEYS = ["kasturba", "dakhni", "daryaganj", "pataudi", "kalindi", "faridabad", "sarita vihar", "badarpur", "jaitpur", "mitraon", "kair", "jharoda", "dichaon", "dichaun", "kakrola", "tikri", "peeragarhi", "pira garhi",
        "nangloi chowk", "nangloi", "rishal", "sarai kale khan", "ring road ina", "ina", "vikas puri", "district centre", "najafgarh drain", "krishan", "krishna mandir", "methodist", "furniture", "rural health", "health training", "delhi gate", "chhawla", "chawla", "bus stand", "rohtak road", "outer ring road"]
for k in KEYS:
    rows = cur.execute("SELECT name,kind,lat,lon FROM place WHERE lname LIKE ? AND lat BETWEEN 28.40 AND 28.90 AND lon BETWEEN 76.80 AND 77.40 ORDER BY CASE kind WHEN 'chowk' THEN 0 WHEN 'station' THEN 1 WHEN 'bus_station' THEN 1 ELSE 2 END LIMIT 8", (f"%{k}%",)).fetchall()
    for r in rows: print(f"::notice::LM [{k}] {r[0]} | {r[1]} | {r[2]:.5f},{r[3]:.5f}")

# Daryaganj roads (Pataudi House Road is not named on the map): every named road with its end points
q = """SELECT COALESCE(s.name,'(unnamed)'), s.cls, a.lat, a.lon, b.lat, b.lon FROM seg s JOIN node a ON a.id=s.a JOIN node b ON b.id=s.b
WHERE (a.lat+b.lat)/2 BETWEEN 28.6405 AND 28.6495 AND (a.lon+b.lon)/2 BETWEEN 77.2340 AND 77.2450 AND s.cls<=3 ORDER BY 1"""
for r in cur.execute(q): print(f"::notice::DG {r[0]} | cls {r[1]} | {r[2]:.5f},{r[3]:.5f} -> {r[4]:.5f},{r[5]:.5f}")
for k in ("kasturba hospital", "hospital marg", "lnjp", "jawaharlal nehru marg", "dakhni rai"):
    for r in cur.execute("SELECT name,kind,lat,lon FROM place WHERE lname LIKE ? AND lat BETWEEN 28.63 AND 28.66 AND lon BETWEEN 77.22 AND 77.26 LIMIT 8", (f"%{k}%",)): print(f"::notice::DGP [{k}] {r[0]} | {r[1]} | {r[2]:.5f},{r[3]:.5f}")
