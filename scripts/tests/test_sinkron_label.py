"""Tes skrip sinkron label. Tidak memanggil GitHub.

Jalankan dari akar repo:
    python3 -m unittest discover -s scripts/tests -v
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import sinkron_label  # noqa: E402


def tulis(data):
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
    json.dump(data, f)
    f.close()
    return Path(f.name)


class BacaLabel(unittest.TestCase):
    def test_berkas_repo_valid(self):
        daftar = sinkron_label.baca_label(sinkron_label.BERKAS)
        nama = {label["name"] for label in daftar}
        self.assertIn("agent:siap", nama)
        self.assertIn("pii", nama)

    def test_nama_ganda_gagal(self):
        berkas = tulis([
            {"name": "pii", "color": "b60205", "description": "a"},
            {"name": "PII", "color": "b60205", "description": "b"},
        ])
        with self.assertRaises(ValueError):
            sinkron_label.baca_label(berkas)

    def test_warna_salah_gagal(self):
        berkas = tulis([{"name": "x", "color": "#b60205", "description": "a"}])
        with self.assertRaises(ValueError):
            sinkron_label.baca_label(berkas)

    def test_deskripsi_terlalu_panjang_gagal(self):
        berkas = tulis([{"name": "x", "color": "b60205", "description": "a" * 101}])
        with self.assertRaises(ValueError):
            sinkron_label.baca_label(berkas)


class Perintah(unittest.TestCase):
    def test_perintah_memakai_force(self):
        cmd = sinkron_label.perintah({"name": "pii", "color": "b60205", "description": "Data pribadi"})
        self.assertEqual(cmd[:4], ["gh", "label", "create", "pii"])
        self.assertIn("--force", cmd)

    def test_dry_run_tidak_menjalankan_gh(self):
        berkas = tulis([{"name": "x", "color": "b60205", "description": "a"}])
        self.assertEqual(sinkron_label.main(["--dry-run", "--berkas", str(berkas)]), 0)


if __name__ == "__main__":
    unittest.main()
