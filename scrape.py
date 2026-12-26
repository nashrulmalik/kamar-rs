"""Ambil ketersediaan tempat tidur dari SIRANAP ke satu berkas JSON. Hanya pustaka standar."""
import html, json, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://keslan.kemkes.go.id/app/siranap/"
QUERY = "jenis=2&propinsi=33prop&kabkota=3302"


def fetch(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; kamar-rs)"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except OSError as e:
            print(f"percobaan {attempt + 1} gagal: {e}", file=sys.stderr)
            if attempt == 2:
                raise
            time.sleep(3 * (attempt + 1))


def text(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s)).split())


def find(pattern, s):
    m = re.search(pattern, s, re.S)
    return text(m[1]) if m else ""


def parse_list(page):
    out = []
    for c in page.split('class="cardRS')[1:]:
        kode = find(r"kode_rs=(\w+)", c)
        if not kode:
            raise ValueError("Kartu RS tanpa kode_rs: format SIRANAP mungkin berubah")
        wards = []
        for row in re.findall(r"<tr>(.*?)</tr>", c, re.S):
            td = [text(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
            n = re.search(r"(\d+) bed kosong", " ".join(td))
            if len(td) == 4 and n:
                wards.append({"kelas": td[0], "nama": re.sub(r"^Ruang\s+", "", td[1]), "kosong": int(n[1])})
        out.append({"kode": kode, "nama": find(r"<h5[^>]*>(.*?)</h5>", c), "alamat": find(r"<p[^>]*>(.*?)</p>", c),
                    "telp": find(r"fa-phone.*?<span[^>]*>(.*?)</span>", c),
                    "url": f"{BASE}tempat_tidur?kode_rs={kode}&{QUERY}", "wards": wards})
    return out


def parse_detail(page):
    rooms = [{"nama": text(n), "update": datetime.strptime(u, "%d-%m-%Y %H:%M:%S").isoformat() + "+07:00",
              "total": int(t), "kosong": int(k)}
             for n, u, t, k in re.findall(
                 r'<p class="mb-0">\s*([^<]+?)\s*<br>\s*<small>Update ([\d-]+ [\d:]+)</small>'
                 r'.*?Tempat Tidur</b></div>\s*<div[^>]*>\s*(\d+)\s*</div>'
                 r'.*?Kosong</b></div>\s*<div[^>]*>\s*(\d+)\s*</div>', page, re.S)]
    if len(rooms) != page.count("<small>Update "):
        raise ValueError("Sebagian kamar tidak terbaca: format SIRANAP mungkin berubah")
    return rooms


def add_rooms(h):
    try:
        h["rooms"] = parse_detail(fetch(h["url"]))
    except (OSError, ValueError) as e:
        print(f"{h['nama']}: {e}", file=sys.stderr)
        h.update(rooms=[], error=True)
    return h


def main(out):
    hospitals = parse_list(fetch(f"{BASE}rumah_sakit?{QUERY}"))
    with ThreadPoolExecutor(3) as pool:
        hospitals = list(pool.map(add_rooms, hospitals))
    if not any(h["rooms"] for h in hospitals):
        sys.exit("Tidak ada data kamar yang terbaca")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                               "hospitals": hospitals}, ensure_ascii=False))
    print(len(hospitals), "RS,", sum(len(h["rooms"]) for h in hospitals), "jenis kamar")


if __name__ == "__main__":
    main(sys.argv[1])
