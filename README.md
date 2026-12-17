# Proyek 13: Peringkasan Berita Bahasa Jawa ke Bahasa Indonesia

Eksperimen peringkasan teks berita berbahasa Jawa (D01-D20) dengan hasil ringkasan bahasa Indonesia.

Tiga metode yang dibandingkan:
- E0: ekstraktif (TextRank) pada teks Jawa lalu diterjemahkan ke bahasa Indonesia.
- E1: peringkasan abstraktif langsung ke bahasa Indonesia.
- E2: peringkasan abstraktif dengan ekstraksi fakta (PERSON, PLACE, ORG, DATE, NUMBER).

## Hasil Evaluasi (20 dokumen, 10 dokumen beranotasi / 165 fakta)
- E0: ROUGE-1 0.2705, ROUGE-L 0.1929, fakta cocok 28/165 (16.97%).
- E1: ROUGE-1 0.4233, ROUGE-L 0.3039, fakta cocok 33/165 (20.00%).
- E2: ROUGE-1 0.5680, ROUGE-L 0.3836, fakta cocok 132/165 (80.00%).

Audit 33 entitas di D01-D10 yang terdeteksi terlewat pada E2: 15 sebenarnya muncul di ringkasan E2 (beda bentuk, ejaan, atau masih bahasa Jawa) dan 18 benar-benar tidak ada.

## Struktur Berkas
- data_sources.csv: daftar 20 teks, jumlah kata dan kalimat, status anotasi, serta kolom metadata sumber (sumber asli, tanggal unduh, dan lisensi perlu diisi manual).
- outputs/ringkasan_evaluasi.csv, outputs/evaluasi_per_dokumen.csv, outputs/evaluasi_per_kategori.csv: rekap skor evaluasi.
- outputs/error_analysis_10kasus.csv: 10 kasus kesalahan dan kesulitan yang diverifikasi ke teks sumber.
- outputs/audit_33_terlewat_E2.csv: rincian 33 entitas yang terdeteksi terlewat di E2.
- ai_use_log.md: catatan penggunaan AI.

## Cara Menjalankan
1. Pasang dependensi Python yang dipakai di notebook dan siapkan akses model atau API bila digunakan (pastikan file .env atau API key tidak ikut di-push).
2. Jalankan notebook utama (Run All) hingga seluruh output tersimpan.
3. Periksa berkas hasil di folder outputs/.

## Batasan
- Jumlah data masih terbatas (20 dokumen, 10 beranotasi) sehingga hasilnya bersifat eksploratif awal.
- Ekstraksi fakta masih berupa daftar tanpa relasi, sehingga bisa terjadi pertukaran peran atau entitas, serta masih ada kata bahasa Jawa yang belum diterjemahkan.