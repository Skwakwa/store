#!/usr/bin/env python3
"""Turns zip files dropped in /incoming into store products.

Zip layout (any mix works):
  Air Runner__1899.jpg            one photo: name and price in the file name
  Air Runner__1899__2.jpg         extra photo of the same shoe (number sets the order)
  Court Classic__1299/front.jpg   or one folder per shoe, with its photos inside
  products.csv                    optional: name,price,sale_price,brand,sizes,description,status

Uploading a shoe that already exists updates it (new photos replace the old ones).
"""
import csv, io, json, os, re, shutil, zipfile
from datetime import date
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
INCOMING, FAILED = ROOT / "incoming", ROOT / "incoming" / "failed"
IMG_DIR = ROOT / "images" / "products"
DB = ROOT / "data" / "products.json"
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
EXTS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_SIDE, MAX_FILE = 1200, 30 * 1024 * 1024


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def parse_price(s):
    s = re.sub(r"[^\d.,]", "", str(s or "")).replace(",", "")
    try:
        return float(s) if "." in s else int(s)
    except ValueError:
        return None


def parse_sizes(s):
    out = []
    for tok in re.split(r"[,;/\s]+", s.strip()):
        m = re.fullmatch(r"(\d+)-(\d+)", tok)
        if m:
            out += [str(n) for n in range(int(m[1]), int(m[2]) + 1)]
        elif tok:
            out.append(tok)
    return out


def split_stem(stem):
    parts = [p.strip() for p in stem.split("__")]
    price = parse_price(parts[1]) if len(parts) > 1 else None
    order = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
    return parts[0], price, order


def read_zip(path):
    shoes, rows = {}, {}
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            p = Path(info.filename)
            if info.is_dir() or "__MACOSX" in p.parts or any(x.startswith(".") for x in p.parts):
                continue
            if info.file_size > MAX_FILE:
                print(f"  skipped (over 30 MB): {p.name}")
                continue
            if p.name.lower() == "products.csv":
                text = z.read(info).decode("utf-8-sig")
                for r in csv.DictReader(io.StringIO(text)):
                    r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
                    if r.get("name"):
                        rows[slugify(r["name"])] = r
                continue
            if p.suffix.lower() not in EXTS:
                continue
            if len(p.parts) > 1:  # photo inside a folder named after the shoe
                name, price, _ = split_stem(p.parts[0])
                _, _, order = split_stem(p.stem)
            else:
                name, price, order = split_stem(p.stem)
            slug = slugify(name)
            if not slug:
                continue
            s = shoes.setdefault(slug, {"name": name, "price": None, "photos": []})
            s["price"] = s["price"] or price
            s["photos"].append(((order, p.name.lower()), z.read(info)))
    return shoes, rows


def save_images(slug, photos):
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    saved = []
    for i, (_, data) in enumerate(sorted(photos, key=lambda x: x[0]), 1):
        try:
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
            if img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGBA")
                bg = Image.new("RGB", img.size, "white")
                bg.paste(img, mask=img.split()[-1])
                img = bg
            else:
                img = img.convert("RGB")
        except Exception as e:
            print(f"  could not read a photo for {slug}: {e}")
            continue
        img.thumbnail((MAX_SIDE, MAX_SIDE))
        out = IMG_DIR / f"{slug}-{i}.jpg"
        img.save(out, "JPEG", quality=82, optimize=True, progressive=True)
        saved.append(out.relative_to(ROOT).as_posix())
    if saved:  # drop leftover photos from an earlier upload of this shoe
        for old in IMG_DIR.iterdir():
            if re.fullmatch(re.escape(slug) + r"-\d+\.jpg", old.name) and old.relative_to(ROOT).as_posix() not in saved:
                old.unlink()
    return saved


def main():
    db = json.loads(DB.read_text("utf-8")) if DB.exists() else {"products": []}
    by_id = {p["id"]: p for p in db["products"]}
    lines = []
    for zp in sorted(INCOMING.glob("*.zip")):
        print(f"Processing {zp.name}")
        try:
            shoes, rows = read_zip(zp)
            for slug in sorted(set(shoes) | set(rows)):
                shoe, row, prod = shoes.get(slug), rows.get(slug, {}), by_id.get(slug)
                if not prod and not shoe:
                    msg = f"Skipped '{row['name']}': no photos for it in the zip"
                    print("  " + msg); lines.append(msg); continue
                action = "Updated"
                if not prod:
                    action = "Added"
                    prod = {"id": slug, "name": "", "brand": "", "price": None, "sale_price": None,
                            "sizes": [str(s) for s in CONFIG["defaultSizes"]], "description": "",
                            "status": "available", "images": [], "added": date.today().isoformat()}
                    by_id[slug] = prod
                    db["products"].append(prod)
                prod["name"] = row.get("name") or (shoe or {}).get("name") or prod["name"]
                price = parse_price(row.get("price")) or (shoe or {}).get("price")
                if price is not None: prod["price"] = price
                if row.get("sale_price"): prod["sale_price"] = parse_price(row["sale_price"])
                if row.get("brand"): prod["brand"] = row["brand"]
                if row.get("sizes"): prod["sizes"] = parse_sizes(row["sizes"])
                if row.get("description"): prod["description"] = row["description"]
                if row.get("status"):
                    prod["status"] = "sold_out" if re.sub(r"[\s_-]", "", row["status"].lower()) == "soldout" else "available"
                if shoe:
                    imgs = save_images(slug, shoe["photos"])
                    if imgs: prod["images"] = imgs
                note = " (no price yet: add one in products.csv)" if prod["price"] is None else ""
                lines.append(f"{action} {prod['name']}{note}")
                print("  " + lines[-1])
            zp.unlink()
        except Exception as e:
            FAILED.mkdir(exist_ok=True)
            shutil.move(str(zp), FAILED / zp.name)
            lines.append(f"Could not read {zp.name}: {e} (moved to incoming/failed)")
            print("  " + lines[-1])
    DB.parent.mkdir(exist_ok=True)
    DB.write_text(json.dumps(db, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if lines and os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("### Upload results\n" + "\n".join(f"- {l}" for l in lines) + "\n")


if __name__ == "__main__":
    main()
