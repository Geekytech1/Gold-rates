#!/usr/bin/env python3
"""Build the daily Guntur Mirchi Yard red chilli price image (1080x1350 JPEG) and caption.

Usage: python3 make_chilli_post.py prices.json OUTPUT_DIR [PREVIOUS_prices.json]

Prices are entered exactly as the source publishes them, in INR per metric ton
(1 metric ton = 10 quintals = 1000 kg). The script converts them to per quintal
and per kg. Do all maths through this script.

prices.json example:
{
  "date_label": "07 Dec 2026",        # date the SOURCE list is for
  "file_date": "2026-12-07",
  "stock": "AC",                      # AC (cold storage) or Non-AC, as the source says
  "teja": {"best": 200000, "mbest": 190000, "medium": 180000},
  "others": [                         # optional, 0-6 rows, same units
    {"name": "334 / S4", "best": 260000, "medium": 240000},
    {"name": "341", "best": 245000, "medium": 225000}
  ],
  "source": "pramoda.co.in (Guntur market farmer price list)",
  "brand": ""                         # optional footer line, e.g. "@yourhandle"
}

If PREVIOUS_prices.json is given, the Teja change vs that list is shown.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

W, H = 1080, 1350
BG = (22, 10, 10)
RED = (200, 30, 35)
RED_DARK = (120, 16, 20)
CHILLI = (235, 64, 52)
CREAM = (255, 236, 214)
WHITE = (245, 240, 236)
MUTED = (190, 165, 160)
ROW_A = (40, 18, 18)
ROW_B = (32, 14, 14)
GREEN = (120, 210, 140)
DOWN = (255, 140, 120)


def inr(x):
    """Indian digit grouping, no decimals."""
    n = int(round(x))
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if n < 0 else "") + "₹" + s


def per_qtl(mt):
    return mt / 10.0


def per_kg(mt):
    return mt / 1000.0


def f(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def centre(d, y, text, font, fill):
    w = d.textlength(text, font=font)
    d.text(((W - w) / 2, y), text, font=font, fill=fill)


def teja_change(p, prev):
    if not prev or "teja" not in prev:
        return None
    a = p["teja"].get("best")
    b = prev["teja"].get("best")
    if a is None or b is None:
        return None
    return per_qtl(a) - per_qtl(b), prev.get("date_label", "previous list")


def build(p, prev, out_dir):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # Header band
    d.rectangle([0, 0, W, 210], fill=RED)
    d.rectangle([0, 210, W, 222], fill=RED_DARK)
    centre(d, 34, "GUNTUR MIRCHI YARD", f(64, True), WHITE)
    centre(d, 112, "Red Chilli Prices", f(40), CREAM)
    centre(d, 160, p["date_label"], f(34, True), CREAM)

    # Teja hero card
    y0 = 262
    d.rounded_rectangle([60, y0, W - 60, y0 + 430], radius=28, fill=ROW_A, outline=CHILLI, width=4)
    centre(d, y0 + 26, f"TEJA (S17)  ·  {p.get('stock', 'AC')} stock", f(42, True), CHILLI)
    centre(d, y0 + 82, "Farmer price per quintal", f(28), MUTED)

    t = p["teja"]
    cols = [("Best", t.get("best")), ("Medium Best", t.get("mbest")), ("Medium", t.get("medium"))]
    cols = [(n, v) for n, v in cols if v is not None]
    cw = (W - 120) / len(cols)
    for i, (name, v) in enumerate(cols):
        cx = 60 + cw * i + cw / 2
        q = inr(per_qtl(v))
        k = inr(per_kg(v)) + "/kg"
        for text, font, fill, dy in [(name, f(30), MUTED, 130), (q, f(52, True), WHITE, 176), (k, f(30), CREAM, 246)]:
            w = d.textlength(text, font=font)
            d.text((cx - w / 2, y0 + dy), text, font=font, fill=fill)

    ch = teja_change(p, prev)
    if ch:
        diff, since = ch
        if abs(diff) < 0.5:
            txt, col = f"No change in Best grade vs {since}", MUTED
        else:
            arrow = "▲" if diff > 0 else "▼"
            txt = f"{arrow} {inr(abs(diff))}/qtl in Best grade vs {since}"
            col = GREEN if diff > 0 else DOWN
        centre(d, y0 + 320, txt, f(32, True), col)
    lo = per_qtl(min(v for _, v in cols))
    hi = per_qtl(max(v for _, v in cols))
    centre(d, y0 + 370, f"Range {inr(lo)} – {inr(hi)} per quintal", f(30), CREAM)

    # Other varieties table
    others = p.get("others", [])[:6]
    y = y0 + 470
    if others:
        d.text((70, y), "Other varieties (per quintal)", font=f(32, True), fill=CREAM)
        y += 52
        d.text((90, y), "Variety", font=f(26, True), fill=MUTED)
        d.text((520, y), "Best", font=f(26, True), fill=MUTED)
        d.text((790, y), "Medium", font=f(26, True), fill=MUTED)
        y += 42
        for i, o in enumerate(others):
            d.rectangle([60, y - 6, W - 60, y + 50], fill=ROW_A if i % 2 == 0 else ROW_B)
            d.text((90, y + 4), o["name"], font=f(32, True), fill=WHITE)
            if o.get("best") is not None:
                d.text((520, y + 4), inr(per_qtl(o["best"])), font=f(32), fill=WHITE)
            if o.get("medium") is not None:
                d.text((790, y + 4), inr(per_qtl(o["medium"])), font=f(32), fill=WHITE)
            y += 56

    # Footer
    d.rectangle([0, H - 120, W, H], fill=RED_DARK)
    centre(d, H - 108, f"Source: {p['source']}", f(24), CREAM)
    centre(d, H - 76, "Indicative farmer prices · 1 quintal = 100 kg · prices change daily", f(22), MUTED)
    if p.get("brand"):
        centre(d, H - 44, p["brand"], f(26, True), WHITE)

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    jpg = out_dir / f"chilli-{p['file_date']}.jpg"
    img.save(jpg, "JPEG", quality=92)

    # Caption
    lines = [
        f"🌶️ Guntur Mirchi Yard – Red Chilli Prices | {p['date_label']}",
        "",
        f"🔥 TEJA (S17) – {p.get('stock', 'AC')} stock, farmer price per quintal:",
    ]
    for name, v in cols:
        lines.append(f"• {name}: {inr(per_qtl(v))} ({inr(per_kg(v))}/kg)")
    if ch:
        lines.append("")
        lines.append(txt)
    if others:
        lines.append("")
        lines.append("Other varieties (Best / Medium per quintal):")
        for o in others:
            b = inr(per_qtl(o["best"])) if o.get("best") is not None else "–"
            m = inr(per_qtl(o["medium"])) if o.get("medium") is not None else "–"
            lines.append(f"• {o['name']}: {b} / {m}")
    lines += [
        "",
        f"Source: {p['source']}. Indicative prices; actual yard rates vary by quality, moisture and lot. Not trading advice.",
    ]
    if p.get("brand"):
        lines += ["", p["brand"]]
    lines += [
        "",
        "#GunturChilli #TejaChilli #RedChilli #MirchiYard #Guntur #ChilliPrice #MandiBhav #SpiceExport #IndianSpices #AgriMarket",
    ]
    cap = "\n".join(lines)
    (out_dir / f"chilli-{p['file_date']}.txt").write_text(cap, encoding="utf-8")
    return jpg, cap


if __name__ == "__main__":
    p = json.loads(Path(sys.argv[1]).read_text())
    prev = json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv) > 3 and Path(sys.argv[3]).exists() else None
    jpg, cap = build(p, prev, sys.argv[2])
    print(jpg)
    print(cap)
