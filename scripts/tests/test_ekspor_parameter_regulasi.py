"""Tes skrip ekspor Parameter Regulasi. Semua kode dan angka di sini fiktif.

Jalankan dari akar repo:
    python3 -m unittest discover -s scripts/tests -v
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ekspor_parameter_regulasi as ekspor  # noqa: E402


def halaman(
    kode="contoh.tarif",
    nilai="2.5",
    status="Terverifikasi",
    sejak="2027-01-01",
    sampai=None,
    verifikator=True,
    **lain,
):
    """Bentuk satu halaman seperti jawaban API Notion. `nilai` berupa teks JSON."""
    properti = {
        "Parameter": {"title": [{"plain_text": f"Parameter {kode}"}]},
        "Kode": {"rich_text": [{"plain_text": kode}] if kode else []},
        "Kategori": {"select": {"name": "PPh 21"}},
        "Nilai": {"number": None},
        "Satuan": {"select": {"name": "%"}},
        "Batas bawah": {"number": None},
        "Batas atas": {"number": None},
        "Satuan batas": {"select": None},
        "Berlaku sejak": {"date": {"start": sejak} if sejak else None},
        "Berlaku sampai": {"date": {"start": sampai} if sampai else None},
        "Dasar hukum": {"rich_text": [{"plain_text": "Peraturan Contoh 1/2027"}]},
        "Sumber": {"url": "https://example.com/peraturan"},
        "Status verifikasi": {"status": {"name": status}},
        "Diverifikasi oleh": {
            "people": [{"id": "00000000-0000-0000-0000-000000000001", "name": "Akuntan Contoh"}]
            if verifikator else []
        },
        "Tanggal verifikasi": {"date": {"start": "2027-01-05"}},
    }
    properti.update(lain)
    # Lewat muat_json supaya angka diperlakukan sama seperti jawaban API asli.
    teks = json.dumps({"properties": properti})
    if nilai is not None:
        teks = teks.replace('"Nilai": {"number": null}', f'"Nilai": {{"number": {nilai}}}')
    return ekspor.muat_json(teks)


class UbahBaris(unittest.TestCase):
    def test_kolom_dipetakan(self):
        e = ekspor.ubah_baris(halaman())
        self.assertEqual(e["kode"], "contoh.tarif")
        self.assertEqual(e["kategori"], "PPh 21")
        self.assertEqual(e["satuan"], "%")
        self.assertEqual(e["berlaku_sejak"], "2027-01-01")
        self.assertIsNone(e["berlaku_sampai"])
        self.assertEqual(e["sumber"], "https://example.com/peraturan")
        self.assertEqual(e["tanggal_verifikasi"], "2027-01-05")

    def test_angka_ditulis_sebagai_teks_tanpa_float(self):
        self.assertEqual(ekspor.ubah_baris(halaman(nilai="2.5"))["nilai"], "2.5")
        self.assertEqual(ekspor.ubah_baris(halaman(nilai="0.24"))["nilai"], "0.24")
        self.assertEqual(ekspor.ubah_baris(halaman(nilai="12345678"))["nilai"], "12345678")
        self.assertEqual(ekspor.ubah_baris(halaman(nilai="5.0"))["nilai"], "5")
        self.assertEqual(ekspor.ubah_baris(halaman(nilai="1e7"))["nilai"], "10000000")

    def test_nama_verifikator_tidak_ditulis_kecuali_diminta(self):
        self.assertEqual(
            ekspor.ubah_baris(halaman())["diverifikasi_oleh"],
            ["00000000-0000-0000-0000-000000000001"],
        )
        self.assertEqual(
            ekspor.ubah_baris(halaman(), sertakan_nama=True)["diverifikasi_oleh"],
            ["Akuntan Contoh"],
        )


class Siapkan(unittest.TestCase):
    def test_hanya_baris_terverifikasi(self):
        entri = ekspor.siapkan([
            halaman(kode="contoh.a"),
            halaman(kode="contoh.b", status="Belum diverifikasi"),
            halaman(kode="contoh.c", status="Sedang dicek"),
        ])
        self.assertEqual([e["kode"] for e in entri], ["contoh.a"])

    def test_tanpa_baris_terverifikasi_gagal(self):
        with self.assertRaisesRegex(ekspor.GalatEkspor, "Tidak ada baris"):
            ekspor.siapkan([halaman(status="Belum diverifikasi")])

    def test_kolom_wajib_kosong_gagal(self):
        for argumen, kolom in [
            ({"kode": ""}, "kode"),
            ({"nilai": None}, "nilai"),
            ({"sejak": None}, "berlaku_sejak"),
            ({"verifikator": False}, "diverifikasi_oleh"),
        ]:
            with self.subTest(kolom=kolom):
                with self.assertRaisesRegex(ekspor.GalatEkspor, f"'{kolom}' kosong"):
                    ekspor.siapkan([halaman(**argumen)])

    def test_nilai_nol_bukan_kosong(self):
        self.assertEqual(ekspor.siapkan([halaman(nilai="0")])[0]["nilai"], "0")

    def test_masa_berlaku_bertumpuk_gagal(self):
        with self.assertRaisesRegex(ekspor.GalatEkspor, "bertumpuk"):
            ekspor.siapkan([
                halaman(sejak="2026-03-01"),
                halaman(sejak="2027-03-01"),
            ])

    def test_kode_sama_dengan_masa_berurutan_lolos(self):
        entri = ekspor.siapkan([
            halaman(sejak="2027-03-01", nilai="3"),
            halaman(sejak="2026-03-01", sampai="2027-02-28", nilai="2"),
        ])
        self.assertEqual([e["berlaku_sejak"] for e in entri], ["2026-03-01", "2027-03-01"])

    def test_berlaku_sampai_sebelum_sejak_gagal(self):
        with self.assertRaisesRegex(ekspor.GalatEkspor, "lebih awal"):
            ekspor.siapkan([halaman(sejak="2027-03-01", sampai="2027-01-01")])


class Main(unittest.TestCase):
    def _jalankan(self, halaman_halaman, *argumen):
        with tempfile.TemporaryDirectory() as folder:
            sumber = Path(folder) / "jawaban.json"
            # Decimal ditulis kembali sebagai angka JSON, seperti jawaban API asli.
            teks = json.dumps({"results": halaman_halaman}, default=lambda d: float(d))
            sumber.write_text(teks)
            keluaran = Path(folder) / "keluaran"
            kode = ekspor.main(["--dari-file", str(sumber), "--keluaran", str(keluaran), *argumen])
            berkas = {p.name: p.read_text() for p in keluaran.glob("*")} if keluaran.exists() else {}
            return kode, berkas

    def test_menulis_json_dan_indeks(self):
        kode, berkas = self._jalankan([halaman(kode="contoh.b"), halaman(kode="contoh.a")])
        self.assertEqual(kode, 0)
        data = json.loads(berkas["parameter_regulasi.json"])
        self.assertEqual(data["skema"], 1)
        self.assertEqual(data["jumlah"], 2)
        self.assertEqual([p["kode"] for p in data["parameter"]], ["contoh.a", "contoh.b"])
        self.assertIsInstance(data["parameter"][0]["nilai"], str)
        self.assertIn("`contoh.a`", berkas["INDEX.md"])

    def test_periksa_tidak_menulis(self):
        kode, berkas = self._jalankan([halaman()], "--periksa")
        self.assertEqual((kode, berkas), (0, {}))

    def test_gagal_tidak_menulis(self):
        kode, berkas = self._jalankan([halaman(kode="")])
        self.assertEqual((kode, berkas), (1, {}))


if __name__ == "__main__":
    unittest.main()
