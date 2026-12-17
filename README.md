# Proyek 13: Peringkasan Berita Bahasa Jawa ke Bahasa Indonesia

Eksperimen peringkasan teks berita berbahasa Jawa (D01-D20) dengan hasil ringkasan bahasa Indonesia.

Tiga metode yang dibandingkan:
- E0: ekstraktif (TextRank) pada teks Jawa lalu diterjemahkan ke bahasa Indonesia.
- E1: peringkasan abstraktif langsung ke bahasa Indonesia.
- E2: peringkasan abstraktif dengan ekstraksi fakta (PERSON, PLACE, ORG, DATE, NUMBER).

## Lingkungan dan Kebutuhan Perangkat
- Bahasa dan environment: Python 3.15.2 (virtual environment .venv).
- Pustaka utama: pandas, matplotlib, scikit-learn, networkx, requests, python-dotenv (daftar lengkap di requirements.txt).
- Perangkat dan estimasi komputasi: berjalan di CPU lokal tanpa GPU khusus.
  - Mode cache (default): selesai sekitar 10-15 detik di CPU lokal tanpa memanggil API eksternal.
  - Mode inferensi ulang API: butuh koneksi internet dan GEMINI_API_KEY di file .env, estimasi waktu sekitar 5-8 menit karena jeda rate limit API.
- Seed dan reproduksibilitas: tidak menggunakan split acak (evaluasi tetap pada D01-D10 dan uji tambahan pada D11-D20). Secara default notebook memakai hasil tersimpan di outputs/hasil_E1.csv dan outputs/hasil_E2.csv agar Run All konsisten.

## Sumber Dataset
- Korpus terdiri dari 20 teks berita/artikel berbahasa Jawa (data/berita1.txt sampai data/berita20.txt) yang dikumpulkan dari portal publik (panjebarsemangat.id, kumparan, scribd, dan pawartabahasajawa.blogspot.com).
- Rincian tautan sumber, jumlah kata, jumlah kalimat, dan pembagian data (D01-D10 Anotasi Manual + Uji, D11-D20 Uji Tambahan) tercatat di data_sources.csv.
- Anotasi manual untuk D01-D10 (ringkasan referensi dan 165 entitas PERSON, PLACE, ORG, DATE, NUMBER) disimpan di data/processed/template_anotasi_10dok.csv.

## Hasil Evaluasi (20 dokumen, 10 dokumen beranotasi / 165 fakta)
- E0: ROUGE-1 0.2705, ROUGE-L 0.1929, fakta cocok 28/165 (16.97%).
- E1: ROUGE-1 0.4233, ROUGE-L 0.3039, fakta cocok 33/165 (20.00%).
- E2: ROUGE-1 0.5680, ROUGE-L 0.3836, fakta cocok 132/165 (80.00%).

Audit tambahan:
- Dari 33 entitas di D01-D10 yang terdeteksi terlewat pada E2: 15 sebenarnya muncul di ringkasan E2 (beda bentuk terbilang, ejaan, atau masih bahasa Jawa) dan 18 benar-benar tidak ada, sehingga cakupan riil setelah audit mencapai 147/165 (89.09%).
- Audit tahap ekstraksi fakta E2 terhadap anotasi manual menghasilkan 178 item ekstraksi dibanding 165 gold entitas (cenderung over-extraction pada kategori PERSON: 55 dibanding 44).

## Instalasi dan Cara Menjalankan
1. Pasang dependensi Python:
   pip install -r requirements.txt
2. (Opsional) Jika ingin mengulang inferensi API dari awal, buat file .env berisi GEMINI_API_KEY dan aktifkan ulang proses API di notebook. Untuk pengecekan biasa, biarkan mode cache default agar langsung bisa dijalankan tanpa API key.
3. Buka eksperimen_utama_EXECUTED.ipynb lalu jalankan Run All dari awal sampai akhir (EDA, preprocessing, E0, E1, E2, evaluasi, audit ekstraksi, tabel claim-evidence, dan rekap factual-support).
4. Periksa seluruh file output di folder outputs/.

## Struktur Berkas
- eksperimen_utama_EXECUTED.ipynb: notebook utama yang sudah dieksekusi penuh (Run All).
- data/: teks sumber berita1.txt sampai berita20.txt dan subfolder data/processed/ (dataset_clean.csv, stopword_jawa.txt, template_anotasi_10dok.csv, factual_support_10dok.csv).
- data_sources.csv: daftar sumber asli, tautan URL, jumlah kata, dan pembagian data.
- outputs/:
  - predictions.csv, hasil_eksperimen.csv, hasil_E1.csv, hasil_E2.csv
  - ringkasan_evaluasi.csv, evaluasi_per_dokumen.csv, evaluasi_per_kategori.csv, grafik_evaluasi.png
  - audit_ekstraksi_fakta_E2.csv, audit_error_ekstraksi_E2.csv, audit_33_terlewat_E2.csv
  - tabel_claim_evidence.csv, error_analysis.csv, error_analysis_10kasus.csv, bahan_error_analysis.csv
- ai_use_log.md: catatan penggunaan AI dan verifikasinya.
- references.txt: daftar pustaka.
- requirements.txt: daftar dependensi Python.
- laporan_singkat.pdf: laporan ringkas penelitian.

## Batasan
- Jumlah data masih terbatas (20 dokumen, 10 beranotasi) sehingga hasilnya bersifat studi eksploratif awal, bukan generalisasi untuk seluruh variasi bahasa Jawa.
- Ekstraksi fakta masih berupa daftar entitas datar tanpa relasi, sehingga masih bisa terjadi pertukaran peran atau entitas (entity swap), salah atribusi lokasi/tanggal, halusinasi angka, serta kebocoran kata bahasa Jawa yang belum diterjemahkan.
- Beberapa naskah sumber memiliki keterbatasan bawaan seperti kalimat akhir terpotong (D02, D04) dan frasa pembuka/penutup blog (D07, D09).