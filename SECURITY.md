# Kebijakan keamanan

Repo ini berisi kode aplikasi HRIS dan payroll internal. Kodenya bisa dilihat publik, tetapi
**bukan open source**: tidak ada lisensi yang mengizinkan pihak lain memakai, menyalin, atau
mendistribusikannya.

## Melaporkan celah keamanan

**Jangan laporkan celah keamanan lewat issue, pull request, atau diskusi publik.**

Pakai fitur pelaporan privat GitHub:

1. Buka tab **Security** di repo ini.
2. Pilih **Report a vulnerability**.
3. Jelaskan celahnya: bagian yang terdampak, langkah untuk mereproduksi, dan dampak yang mungkin terjadi.

Laporan hanya bisa dibaca pengelola repo. Kami akan mengonfirmasi laporan yang masuk dan
memberi kabar perkembangan penanganannya lewat utas laporan yang sama.

## Yang tidak boleh dikirim

Jangan sertakan data pribadi orang sungguhan dalam laporan, issue, pull request, komentar,
screenshot, atau log. Contohnya NIK, NPWP, nomor rekening, gaji, data kesehatan, dan foto.
Jangan sertakan juga password, token, atau kunci API. Bila perlu contoh data, pakai data fiktif.

## Rahasia yang terlanjur ter-commit

Repo ini publik. Apa pun yang pernah di-commit harus dianggap sudah terbuka, walaupun commit-nya
dihapus kemudian. Bila sebuah rahasia (password, token, kunci API) terlanjur ter-commit:

1. Cabut atau ganti rahasia itu **segera** di layanan asalnya.
2. Laporkan ke pengelola repo lewat jalur pelaporan privat di atas.
3. Baru setelah itu bersihkan dari kode.

Commit dan pull request diperiksa otomatis oleh gitleaks dan push protection GitHub. Pemeriksaan
itu membantu, tetapi tidak menjamin semua rahasia tertangkap.
