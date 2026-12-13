# Paste this whole file into one Kaggle notebook cell (add the input dansbecker/food-101 first)
split_py = r'''"""Per-student Food-101 split (students and instructor run the SAME script).
Usage: python split.py config/<roll>.json /path/to/food-101 [out_dir]
Writes train.txt (70%) and test.txt (20%) as lines 'class/image_id'.
The remaining 10% is reserved by the instructor and must not be used."""
import sys, json, random
from pathlib import Path


def split(seed, food_dir, tr=0.70, te=0.20):
    meta = Path(food_dir) / "meta"
    classes = [l.strip() for l in open(meta / "classes.txt") if l.strip()]
    per = {c: [] for c in classes}
    for name in ("train.txt", "test.txt"):  # all 1000 images per class
        for l in open(meta / name):
            if l.strip(): per[l.strip().split("/")[0]].append(l.strip())
    train, test, reserved = [], [], []
    for ci, c in enumerate(sorted(classes)):
        ids = sorted(per[c])
        random.Random(seed * 1000 + ci).shuffle(ids)  # stratified, deterministic
        a, b = round(len(ids) * tr), round(len(ids) * (tr + te))
        train += ids[:a]; test += ids[a:b]; reserved += ids[b:]
    return train, test, reserved


if __name__ == "__main__":
    cfg = json.load(open(sys.argv[1]))
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(".")
    train, test, _ = split(cfg["seed"], sys.argv[2], cfg["train_frac"], cfg["test_frac"])
    (out / "train.txt").write_text("\n".join(train))
    (out / "test.txt").write_text("\n".join(test))
    print(f"train={len(train)} test={len(test)}")
'''
open('split.py', 'w').write(split_py)
open('FA23-BCS-142.json', 'w').write(
    '{"seed": 2054211031, "train_frac": 0.7, "test_frac": 0.2}')

import glob, os, struct, subprocess, zipfile, zlib

inner = '/tmp/food/food-101.zip'
if not os.path.exists(inner):
    outer = glob.glob('/kaggle/input/**/food-101.zip', recursive=True)[0]
    subprocess.run(['unzip', '-q', '-o', outer, '-d', '/tmp/food'], check=True)

size = os.path.getsize(inner)
infos = zipfile.ZipFile(inner).infolist()
print(len(infos), 'entries, extracting (a few minutes)...')
with open(inner, 'rb') as f:
    for info in infos:
        if info.is_dir() or info.filename.startswith('__MACOSX'):
            continue
        name = info.orig_filename.encode('utf-8' if info.flag_bits & 0x800 else 'cp437')
        # file positions wrap around at 4 GB, so try each possible one
        for pos in range(info.header_offset % 2**32, size, 2**32):
            f.seek(pos)
            head = f.read(30)
            if head[:4] == b'PK\x03\x04':
                n, extra = struct.unpack('<HH', head[26:30])
                if f.read(n) == name:
                    break
        else:
            raise RuntimeError('cannot locate ' + info.filename)
        f.seek(extra, 1)
        data = f.read(info.compress_size)
        if info.compress_type == 8:
            data = zlib.decompress(data, -15)
        assert zlib.crc32(data) == info.CRC, 'corrupt ' + info.filename
        path = os.path.join('/tmp/food/inner', info.filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as out:
            out.write(data)

hits = glob.glob('/tmp/food/inner/**/meta/classes.txt', recursive=True)
FOOD = os.path.dirname(os.path.dirname(hits[0]))
print(FOOD)
!python split.py FA23-BCS-142.json {FOOD} .
