#!/usr/bin/env python3
"""Sinkronkan label GitHub dari .github/labels.json.

Label yang tercantum dibuat, atau diperbarui warna dan deskripsinya bila sudah ada.
Label lain di repo tidak dihapus. Butuh gh CLI yang sudah login dengan izin
menulis issue (di workflow: GH_TOKEN dengan permissions issues: write).

Pakai:
    python3 scripts/sinkron_label.py --dry-run   # hanya tampilkan perintah
    python3 scripts/sinkron_label.py             # jalankan
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

BERKAS = Path(__file__).resolve().parent.parent / ".github" / "labels.json"
WARNA = re.compile(r"^[0-9a-fA-F]{6}$")


def baca_label(berkas: Path) -> list[dict]:
    data = json.loads(berkas.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("labels.json harus berupa daftar")
    nama_terpakai = set()
    for i, label in enumerate(data, start=1):
        nama = label.get("name", "")
        if not nama:
            raise ValueError(f"label ke-{i}: nama kosong")
        if nama.lower() in nama_terpakai:
            raise ValueError(f"label {nama!r} tercantum dua kali")
        nama_terpakai.add(nama.lower())
        if not WARNA.match(label.get("color", "")):
            raise ValueError(f"label {nama!r}: warna harus 6 digit heksadesimal tanpa #")
        if len(label.get("description", "")) > 100:
            raise ValueError(f"label {nama!r}: deskripsi lebih dari 100 karakter")
    return data


def perintah(label: dict) -> list[str]:
    return [
        "gh", "label", "create", label["name"],
        "--color", label["color"],
        "--description", label.get("description", ""),
        "--force",
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="tampilkan perintah tanpa menjalankan")
    parser.add_argument("--berkas", type=Path, default=BERKAS)
    args = parser.parse_args(argv)

    try:
        daftar = baca_label(args.berkas)
    except (OSError, ValueError) as galat:
        print(f"Gagal membaca label: {galat}", file=sys.stderr)
        return 1

    for label in daftar:
        cmd = perintah(label)
        if args.dry_run:
            print(" ".join(cmd))
            continue
        hasil = subprocess.run(cmd, capture_output=True, text=True)
        if hasil.returncode != 0:
            print(f"Gagal: {label['name']}: {hasil.stderr.strip()}", file=sys.stderr)
            return 1
        print(f"OK: {label['name']}")

    print(f"{len(daftar)} label diproses.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
