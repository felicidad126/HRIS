#!/usr/bin/env python3
"""Ekspor baris Terverifikasi dari database Notion "Parameter Regulasi" ke file data repo.

Dijalankan MANUSIA (lead developer), bukan agent. Hasilnya ditulis ke
database/data/regulasi/, path yang dikunci untuk agent.

Pemakaian:
    export NOTION_TOKEN=...            # token integrasi Notion, jangan ditulis ke file
    export NOTION_DATABASE_ID=...      # ID database Parameter Regulasi
    python3 scripts/ekspor_parameter_regulasi.py --periksa   # cek saja, tidak menulis
    python3 scripts/ekspor_parameter_regulasi.py             # tulis file

Hanya memakai pustaka standar Python 3.10+.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import date
from decimal import Decimal
from pathlib import Path

NOTION_API = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"
STATUS_TERVERIFIKASI = "Terverifikasi"
VERSI_SKEMA = 1

AKAR_REPO = Path(__file__).resolve().parent.parent
FOLDER_KELUARAN = AKAR_REPO / "database" / "data" / "regulasi"
NAMA_FILE_DATA = "parameter_regulasi.json"
NAMA_FILE_INDEKS = "INDEX.md"


class GalatEkspor(Exception):
    """Kesalahan yang membatalkan ekspor. Tidak ada file yang ditulis."""


# --- Membaca Notion ---------------------------------------------------------


def ambil_baris_notion(token: str, database_id: str) -> list[dict]:
    """Ambil semua baris Terverifikasi dari Notion, halaman demi halaman."""
    baris: list[dict] = []
    kursor = None
    while True:
        badan: dict = {
            "page_size": 100,
            "filter": {
                "property": "Status verifikasi",
                "status": {"equals": STATUS_TERVERIFIKASI},
            },
        }
        if kursor:
            badan["start_cursor"] = kursor
        permintaan = urllib.request.Request(
            f"{NOTION_API}/databases/{database_id}/query",
            data=json.dumps(badan).encode(),
            method="POST",
            headers={
                "Authorization": f"Bearer {token}",
                "Notion-Version": NOTION_VERSION,
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(permintaan, timeout=30) as jawaban:
                hasil = muat_json(jawaban.read().decode())
        except urllib.error.HTTPError as galat:
            # Badan jawaban galat Notion tidak memuat token, aman ditampilkan.
            rincian = galat.read().decode(errors="replace")[:300]
            raise GalatEkspor(f"Notion menolak permintaan (HTTP {galat.code}): {rincian}") from None
        except urllib.error.URLError as galat:
            raise GalatEkspor(f"Tidak bisa menghubungi Notion: {galat.reason}") from None
        baris.extend(hasil.get("results", []))
        if not hasil.get("has_more"):
            return baris
        kursor = hasil.get("next_cursor")


def muat_json(teks: str):
    """Baca JSON tanpa mengubah angka desimal menjadi float."""
    return json.loads(teks, parse_float=Decimal)


# --- Mengubah satu baris ----------------------------------------------------


def _teks(properti: dict | None) -> str | None:
    if not properti:
        return None
    potongan = properti.get("title") or properti.get("rich_text") or []
    teks = "".join(p.get("plain_text", "") for p in potongan).strip()
    return teks or None


def _pilihan(properti: dict | None) -> str | None:
    if not properti:
        return None
    nilai = properti.get("select") or properti.get("status")
    return nilai.get("name") if nilai else None


def _angka(properti: dict | None) -> str | None:
    """Angka sebagai teks desimal, supaya tidak pernah lewat float."""
    if not properti or properti.get("number") is None:
        return None
    nilai = properti["number"]
    if isinstance(nilai, float):
        # Hanya terjadi bila pemanggil tidak memakai muat_json().
        nilai = Decimal(repr(nilai))
    desimal = Decimal(nilai)
    if desimal == desimal.to_integral_value():
        return str(int(desimal))
    return format(desimal.normalize(), "f")


def _tanggal(properti: dict | None) -> str | None:
    if not properti or not properti.get("date"):
        return None
    mulai = properti["date"].get("start")
    return mulai[:10] if mulai else None


def _orang(properti: dict | None, sertakan_nama: bool) -> list[str]:
    if not properti:
        return []
    kunci = "name" if sertakan_nama else "id"
    return [o.get(kunci) or o.get("id", "") for o in properti.get("people", [])]


def ubah_baris(halaman: dict, sertakan_nama: bool = False) -> dict:
    """Ubah satu halaman Notion menjadi satu entri parameter."""
    p = halaman.get("properties", {})
    return {
        "kode": _teks(p.get("Kode")),
        "parameter": _teks(p.get("Parameter")),
        "kategori": _pilihan(p.get("Kategori")),
        "nilai": _angka(p.get("Nilai")),
        "satuan": _pilihan(p.get("Satuan")),
        "batas_bawah": _angka(p.get("Batas bawah")),
        "batas_atas": _angka(p.get("Batas atas")),
        "satuan_batas": _pilihan(p.get("Satuan batas")),
        "berlaku_sejak": _tanggal(p.get("Berlaku sejak")),
        "berlaku_sampai": _tanggal(p.get("Berlaku sampai")),
        "dasar_hukum": _teks(p.get("Dasar hukum")),
        "sumber": (p.get("Sumber") or {}).get("url"),
        "diverifikasi_oleh": _orang(p.get("Diverifikasi oleh"), sertakan_nama),
        "tanggal_verifikasi": _tanggal(p.get("Tanggal verifikasi")),
    }


# --- Memeriksa --------------------------------------------------------------

WAJIB_ADA = ("kode", "nilai", "satuan", "berlaku_sejak", "dasar_hukum", "tanggal_verifikasi")


def periksa(entri: list[dict]) -> list[str]:
    """Kembalikan daftar masalah. Daftar kosong berarti boleh diekspor."""
    masalah: list[str] = []
    for e in entri:
        nama = e["kode"] or e["parameter"] or "(baris tanpa kode)"
        for kolom in WAJIB_ADA:
            if not e[kolom]:
                masalah.append(f"{nama}: kolom '{kolom}' kosong")
        if not e["diverifikasi_oleh"]:
            masalah.append(f"{nama}: kolom 'diverifikasi_oleh' kosong")
        sejak, sampai = e["berlaku_sejak"], e["berlaku_sampai"]
        if sejak and sampai and sampai < sejak:
            masalah.append(f"{nama}: 'berlaku_sampai' ({sampai}) lebih awal dari 'berlaku_sejak' ({sejak})")
        bawah, atas = e["batas_bawah"], e["batas_atas"]
        if bawah and atas and Decimal(atas) < Decimal(bawah):
            masalah.append(f"{nama}: 'batas_atas' lebih kecil dari 'batas_bawah'")

    # Kode yang sama boleh muncul lagi hanya bila masa berlakunya tidak bertumpuk.
    per_kode: dict[str, list[dict]] = {}
    for e in entri:
        if e["kode"] and e["berlaku_sejak"]:
            per_kode.setdefault(e["kode"], []).append(e)
    akhir_zaman = date.max.isoformat()
    for kode, daftar in per_kode.items():
        daftar.sort(key=lambda e: e["berlaku_sejak"])
        for sebelum, sesudah in zip(daftar, daftar[1:]):
            if (sebelum["berlaku_sampai"] or akhir_zaman) >= sesudah["berlaku_sejak"]:
                masalah.append(
                    f"{kode}: masa berlaku bertumpuk "
                    f"({sebelum['berlaku_sejak']} dan {sesudah['berlaku_sejak']}); "
                    "isi 'Berlaku sampai' pada baris yang lama"
                )
    return masalah


# --- Menulis ----------------------------------------------------------------


def urutkan(entri: list[dict]) -> list[dict]:
    return sorted(entri, key=lambda e: (e["kode"] or "", e["berlaku_sejak"] or ""))


def bentuk_json(entri: list[dict]) -> str:
    isi = {"skema": VERSI_SKEMA, "jumlah": len(entri), "parameter": entri}
    return json.dumps(isi, ensure_ascii=False, indent=2) + "\n"


def bentuk_indeks(entri: list[dict]) -> str:
    baris = [
        "# Daftar kode parameter regulasi",
        "",
        "Dibuat oleh `scripts/ekspor_parameter_regulasi.py`. Jangan diedit dengan tangan.",
        "Nilainya ada di `parameter_regulasi.json`.",
        "",
        "| Kode | Parameter | Kategori | Berlaku sejak | Berlaku sampai |",
        "| --- | --- | --- | --- | --- |",
    ]
    for e in entri:
        nama = (e["parameter"] or "").replace("|", "\\|")
        baris.append(
            f"| `{e['kode']}` | {nama} | {e['kategori'] or ''} "
            f"| {e['berlaku_sejak']} | {e['berlaku_sampai'] or ''} |"
        )
    return "\n".join(baris) + "\n"


def tulis_atomik(jalur: Path, isi: str) -> None:
    """Tulis lewat file sementara, supaya file lama tidak rusak bila gagal di tengah."""
    jalur.parent.mkdir(parents=True, exist_ok=True)
    fd, sementara = tempfile.mkstemp(dir=jalur.parent, prefix=".tmp-", suffix=jalur.suffix)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as berkas:
            berkas.write(isi)
        os.replace(sementara, jalur)
    except BaseException:
        os.unlink(sementara)
        raise


# --- Alur utama -------------------------------------------------------------


def siapkan(halaman: list[dict], sertakan_nama: bool = False) -> list[dict]:
    """Saring, ubah, periksa, dan urutkan. Melempar GalatEkspor bila ada masalah."""
    terverifikasi = [
        h for h in halaman
        if _pilihan(h.get("properties", {}).get("Status verifikasi")) == STATUS_TERVERIFIKASI
    ]
    if not terverifikasi:
        raise GalatEkspor(
            f"Tidak ada baris berstatus '{STATUS_TERVERIFIKASI}'. Tidak ada file yang ditulis."
        )
    entri = [ubah_baris(h, sertakan_nama) for h in terverifikasi]
    masalah = periksa(entri)
    if masalah:
        rincian = "\n".join(f"  - {m}" for m in masalah)
        raise GalatEkspor(
            f"{len(masalah)} masalah ditemukan. Perbaiki di Notion, lalu ulangi:\n{rincian}"
        )
    return urutkan(entri)


def main(argv: list[str] | None = None) -> int:
    pengurai = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    pengurai.add_argument("--periksa", action="store_true", help="cek saja, tidak menulis file")
    pengurai.add_argument(
        "--dari-file", type=Path,
        help="baca jawaban API Notion yang sudah disimpan (JSON), bukan dari jaringan",
    )
    pengurai.add_argument(
        "--keluaran", type=Path, default=FOLDER_KELUARAN,
        help=f"folder tujuan (bawaan: {FOLDER_KELUARAN.relative_to(AKAR_REPO)})",
    )
    pengurai.add_argument(
        "--sertakan-nama", action="store_true",
        help="tulis nama verifikator, bukan ID Notion-nya. Repo ini publik: pakai hanya bila disetujui",
    )
    arg = pengurai.parse_args(argv)

    try:
        if arg.dari_file:
            isi = muat_json(arg.dari_file.read_text(encoding="utf-8"))
            halaman = isi["results"] if isinstance(isi, dict) else isi
        else:
            token = os.environ.get("NOTION_TOKEN")
            database_id = os.environ.get("NOTION_DATABASE_ID")
            if not token or not database_id:
                raise GalatEkspor("Isi variabel lingkungan NOTION_TOKEN dan NOTION_DATABASE_ID lebih dulu.")
            halaman = ambil_baris_notion(token, database_id)
        entri = siapkan(halaman, arg.sertakan_nama)
    except GalatEkspor as galat:
        print(f"GAGAL: {galat}", file=sys.stderr)
        return 1

    print(f"{len(entri)} baris terverifikasi lolos pemeriksaan.")
    if arg.periksa:
        print("Mode periksa: tidak ada file yang ditulis.")
        return 0

    tulis_atomik(arg.keluaran / NAMA_FILE_DATA, bentuk_json(entri))
    tulis_atomik(arg.keluaran / NAMA_FILE_INDEKS, bentuk_indeks(entri))
    print(f"Ditulis: {arg.keluaran / NAMA_FILE_DATA}")
    print(f"Ditulis: {arg.keluaran / NAMA_FILE_INDEKS}")
    print("Periksa hasilnya dengan git diff, lalu ajukan lewat pull request.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
