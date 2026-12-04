#!/usr/bin/env python3
"""ดาวน์โหลด Enroute Chart - ICAO (PDF) ของรอบ AIRAC จาก eAIP Thailand (CAAT) หน้า ENR 6
ใช้: python3 fetch_enr.py [YYYY-MM-DD] [--out work/enr.pdf]   (ไม่ระบุวันที่ = อ่านจาก airac.txt)
หาแถวที่ชื่อชาร์ตมีคำว่า "Enroute Chart" แล้วเอาลิงก์ PDF แรกในแถวนั้น — ไม่พบ/ไฟล์ไม่ใช่ PDF = หยุด (exit 1)
"""
import os, re, sys, html, urllib.request, urllib.parse

args = [a for a in sys.argv[1:]]
out = "work/enr.pdf"
if "--out" in args:
    i = args.index("--out"); out = args[i + 1]; del args[i:i + 2]
AIRAC = (args[0] if args else open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "airac.txt")).read()).strip()
if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", AIRAC):
    sys.exit(f"airac.txt ต้องเป็นรูปแบบ YYYY-MM-DD (ได้ '{AIRAC}')")
PAGE = f"https://aip.caat.or.th/{AIRAC}-AIRAC/html/eAIP/VT-ENR-6-en-GB.html"
UA = {"User-Agent": "Mozilla/5.0 (TpadHelicopterPlanner ENR chart)"}

def get(u, tries=3):
    last = None
    for _ in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120) as r:
                return r.read(), r.headers.get("content-type", "")
        except Exception as e:
            last = e
    sys.exit(f"โหลดไม่สำเร็จ: {u} ({last})")

page = get(PAGE)[0].decode("utf-8", "replace")
pick = None
for row in re.findall(r"<tr\b.*?</tr>", page, re.S | re.I):
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", row)))
    if re.search(r"en\s*-?\s*route\s+chart", text, re.I) and not re.search(r"WAC|WORLD", text, re.I):
        hrefs = [h for h in re.findall(r'href="([^"]+)"', row) if h.lower().split("?")[0].endswith(".pdf")]
        if hrefs:
            pick = urllib.parse.urljoin(PAGE, html.unescape(hrefs[0])); break
if not pick:
    sys.exit(f"ไม่พบลิงก์ Enroute Chart ในหน้า {PAGE}")

data, ct = get(pick)
if not data.startswith(b"%PDF") or len(data) < 500_000:
    sys.exit(f"ไฟล์ที่ได้ไม่ใช่ PDF ชาร์ต ({len(data)} ไบต์, {ct}): {pick}")
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
open(out, "wb").write(data)
print(f"AIRAC {AIRAC}: {pick} → {out} ({len(data):,} ไบต์)")
gh = os.environ.get("GITHUB_OUTPUT")
if gh:
    with open(gh, "a") as f:
        f.write(f"f={out}\nsrc={pick}\n")
