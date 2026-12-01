"""Prints map coordinates of the landmarks that the Delhi no-entry notifications use as start and end points."""
import sqlite3, sys
con = sqlite3.connect(sys.argv[1]); cur = con.cursor()
KEYS = ["kasturba", "dakhni", "daryaganj", "pataudi", "kalindi", "faridabad", "sarita vihar", "badarpur", "jaitpur", "mitraon", "kair", "jharoda", "dichaon", "dichaun", "kakrola", "tikri", "peeragarhi", "pira garhi",
        "nangloi chowk", "nangloi", "rishal", "sarai kale khan", "ring road ina", "ina", "vikas puri", "district centre", "najafgarh drain", "krishan", "krishna mandir", "methodist", "furniture", "rural health", "health training", "delhi gate", "chhawla", "chawla", "bus stand", "rohtak road", "outer ring road"]
for k in KEYS:
    rows = cur.execute("SELECT name,kind,lat,lon FROM place WHERE lname LIKE ? AND lat BETWEEN 28.40 AND 28.90 AND lon BETWEEN 76.80 AND 77.40 ORDER BY CASE kind WHEN 'chowk' THEN 0 WHEN 'station' THEN 1 WHEN 'bus_station' THEN 1 ELSE 2 END LIMIT 8", (f"%{k}%",)).fetchall()
    for r in rows: print(f"::notice::LM [{k}] {r[0]} | {r[1]} | {r[2]:.5f},{r[3]:.5f}")
