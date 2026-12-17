# HRIS

Aplikasi HRIS dan payroll internal untuk satu perusahaan di Indonesia: data karyawan, kontrak,
absensi lewat HP, cuti, lembur, penggajian (PPh 21, BPJS, THR), dan laporan kepatuhan.

> **Status: persiapan.** Repo ini baru berisi pengaman repo dan skrip bantu. Kode aplikasi belum
> ada.

Kode di repo ini bisa dilihat publik, tetapi **bukan open source**. Tidak ada lisensi yang
mengizinkan pihak lain memakai, menyalin, atau mendistribusikannya.

## Aturan yang berlaku untuk semua orang dan agent

Repo ini publik. Commit, issue, komentar, dan log GitHub Actions bisa dibaca siapa saja, dan apa
pun yang pernah di-commit harus dianggap sudah terbuka selamanya.

1. **Tidak ada data orang sungguhan.** NIK, NPWP, nomor rekening, gaji, data kesehatan, dan foto
   tidak boleh masuk ke kode, tes, seeder, issue, screenshot, atau log. Pakai data fiktif.
2. **Tidak ada rahasia.** Password, token, dan kunci API tidak boleh di-commit. Bila terlanjur,
   ikuti langkah di [SECURITY.md](SECURITY.md).
3. **Tidak ada konfigurasi khusus perusahaan.** Komponen gaji, bank payroll, dan batas
   persetujuan diisi lewat aplikasi, bukan ditulis di repo.
4. **Angka regulasi tidak ditulis di kode.** Lihat [Data regulasi](#data-regulasi).
5. **Semua perubahan lewat pull request** yang disetujui manusia. Tidak ada push langsung ke
   `main`.

Celah keamanan dilaporkan secara privat, bukan lewat issue. Caranya ada di
[SECURITY.md](SECURITY.md).

## Teknologi

| Bagian | Pilihan |
| --- | --- |
| Backend | Laravel 13, PHP 8.5 |
| Panel admin | Filament 5 |
| Database | PostgreSQL 18 |
| Antrean dan cache | Redis 8 |
| Aplikasi HP | Flutter |
| Server | Ubuntu 26.04 |

## Isi repo saat ini

| Path | Isi |
| --- | --- |
| `.github/workflows/gitleaks.yml` | Memindai rahasia di setiap pull request dan push ke `main` |
| `.github/CODEOWNERS` | Path yang wajib direview pemilik kode |
| `.github/dependabot.yml` | Pembaruan otomatis untuk action di workflow |
| `.github/labels.json` | Daftar label issue dan PR; disinkronkan oleh workflow `sinkron-label` |
| `.github/ISSUE_TEMPLATE/` | Templat issue: tugas teknis dan laporan bug |
| `CLAUDE.md` | Panduan yang dibaca agent Claude Code di setiap sesi: aturan, cara kerja, pembagian peran |
| `.claude/settings.json` | Izin dan larangan untuk agent Claude Code |
| `.claude/agents/` | Agent untuk fase 0 sampai 1: `backend-dev` (opus) dan `qa-tester` (sonnet) |
| `scripts/agent-guard.sh` | Menolak agent mengubah file yang hanya boleh diubah manusia |
| `scripts/git-hooks/pre-commit` | Menolak commit yang mengandung rahasia |
| `scripts/ekspor_parameter_regulasi.py` | Mengekspor parameter regulasi terverifikasi dari Notion |
| `scripts/sinkron_label.py` | Membuat dan memperbarui label repo dari `.github/labels.json` |
| `scripts/tests/` | Tes untuk skrip di `scripts/` |

## Menyiapkan clone

Butuh [gitleaks](https://github.com/gitleaks/gitleaks#installing) v8.19 atau lebih baru.
Aktifkan hook pre-commit sekali per clone:

```bash
git config core.hooksPath scripts/git-hooks
```

## Issue dan label

Tugas teknis dicatat di GitHub Issues (keputusan A5). Notion tetap untuk keputusan, tugas manusia,
dan ringkasan progres per modul.

- Buat issue lewat templat **Tugas teknis** atau **Laporan bug**. Issue kosong dimatikan.
- Repo ini publik. Isi issue tidak boleh memuat data karyawan asli, rahasia, atau konfigurasi
  khusus perusahaan. Rujuk halaman Notion bila perlu.
- **Agent hanya mengerjakan issue berlabel `agent:siap`.** Label ini dipasang lead developer
  setelah issue lengkap.
- Label lain: `agent:*` (pelaksana), `modul:*` (modul MVP), `pii`, `migration`, `regulasi`,
  `needs:*`, dan `approved:*`. Daftar lengkapnya di `.github/labels.json`.
- Untuk mengubah label, ubah `.github/labels.json` lewat pull request. Setelah digabung,
  workflow `sinkron-label` membuat atau memperbarui label. Label yang dihapus dari file tidak
  ikut terhapus di repo; hapus manual bila perlu.

## Data regulasi

Tarif pajak, batas upah, iuran BPJS, dan angka regulasi lain tidak boleh ditulis di kode dan
tidak boleh dikarang, baik oleh manusia maupun agent. Jalurnya hanya satu:

1. Akuntan atau konsultan hukum mencocokkan tiap baris di database Notion "Parameter Regulasi"
   dengan sumber resminya, lalu menandainya **Terverifikasi**.
2. Lead developer menjalankan skrip ekspor. Hanya baris Terverifikasi yang ikut.
3. Hasilnya masuk ke `database/data/regulasi/` lewat pull request yang direview manusia.
4. Kode aplikasi membaca nilai lewat kode parameter dan tanggal berlaku.

Folder `database/data/regulasi/` dan `tests/Fixtures/payroll/` dikunci untuk agent lewat
`.claude/settings.json`, `scripts/agent-guard.sh`, dan `CODEOWNERS`.

### Menjalankan skrip ekspor

Skrip ini dijalankan manusia. Butuh Python 3.10 atau lebih baru, tanpa paket tambahan.

Siapkan token integrasi Notion yang hanya punya akses baca ke database Parameter Regulasi.
Token dan ID database diberikan lewat variabel lingkungan, jangan ditulis ke file:

```bash
export NOTION_TOKEN=...
```

```bash
export NOTION_DATABASE_ID=...
```

Periksa dulu tanpa menulis file:

```bash
python3 scripts/ekspor_parameter_regulasi.py --periksa
```

Bila lolos, tulis filenya:

```bash
python3 scripts/ekspor_parameter_regulasi.py
```

Skrip menulis dua file:

- `database/data/regulasi/parameter_regulasi.json`: data parameter.
- `database/data/regulasi/INDEX.md`: daftar kode, supaya mudah dicari.

Periksa perubahannya, lalu ajukan lewat pull request.

### Yang diperiksa skrip

Ekspor dibatalkan seluruhnya, tanpa menulis file, bila:

- tidak ada baris Terverifikasi;
- ada baris Terverifikasi yang kolom Kode, Nilai, Satuan, Berlaku sejak, Dasar hukum,
  Diverifikasi oleh, atau Tanggal verifikasi-nya kosong;
- Berlaku sampai lebih awal dari Berlaku sejak, atau Batas atas lebih kecil dari Batas bawah;
- kode yang sama punya masa berlaku yang bertumpuk.

### Bentuk file data

```json
{
  "skema": 1,
  "jumlah": 1,
  "parameter": [
    {
      "kode": "contoh.tarif",
      "parameter": "Contoh tarif (fiktif)",
      "kategori": "PPh 21",
      "nilai": "2.5",
      "satuan": "%",
      "batas_bawah": null,
      "batas_atas": null,
      "satuan_batas": null,
      "berlaku_sejak": "2027-01-01",
      "berlaku_sampai": null,
      "dasar_hukum": "Peraturan Contoh 1/2027",
      "sumber": "https://example.com/peraturan",
      "diverifikasi_oleh": ["00000000-0000-0000-0000-000000000001"],
      "tanggal_verifikasi": "2027-01-05"
    }
  ]
}
```

- **Angka ditulis sebagai teks desimal** (`"2.5"`, `"12345678"`), supaya tidak pernah melewati
  tipe float. Persen ditulis sebagai angka persen: `"4"` berarti 4%.
- **`diverifikasi_oleh` berisi ID pengguna Notion, bukan nama**, karena repo ini publik. Opsi
  `--sertakan-nama` menulis nama; pakai hanya bila disetujui.
- Urutannya tetap (menurut kode, lalu tanggal berlaku), sehingga perbedaan antar-ekspor mudah
  dibaca di pull request.

## Menjalankan tes skrip

```bash
python3 -m unittest discover -s scripts/tests
```

Semua kode dan angka di tes fiktif. Tes yang sama dijalankan otomatis di CI lewat workflow
`tes-skrip` pada setiap pull request dan push ke `main`.
