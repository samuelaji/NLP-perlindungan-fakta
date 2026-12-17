import json
from pathlib import Path

URUTAN_NOTEBOOK = [
    ("EDA", "EDA.ipynb"),
    ("Preprocessing", "preprocessing.ipynb"),
    ("Eksperimen E0 (Baseline)", "E0.ipynb"),
    ("Eksperimen E1 (Abstractive)", "E1.ipynb"),
    ("Eksperimen E2 (Fact-Aware)", "E2.ipynb"),
    ("Evaluasi", "evaluasi.ipynb"),
]


def buat_sel(ctype, source_str):
    lines = source_str.strip("\n").splitlines(keepends=True) if source_str.strip("\n") else []
    cell = {
        "cell_type": ctype,
        "metadata": {},
        "source": lines,
    }
    if ctype == "code":
        cell["execution_count"] = None
        cell["outputs"] = []
    return cell


def patch_e0_cell_terakhir(orig_src):
    indented = "\n".join("    " + line if line.strip() else "" for line in orig_src.splitlines())
    return f"""JALANKAN_API_E0 = False  # Ubah ke True jika ingin jalankan ulang TextRank + Google Translate
path_e0 = Path("outputs/hasil_eksperimen.csv")
path_e2_cache = Path("outputs/hasil_E2.csv")

if not JALANKAN_API_E0 and path_e2_cache.exists():
    df_cache = pd.read_csv(path_e2_cache, keep_default_na=False)
    kolom_simpan = [
        "doc_id", "nama_file", "jumlah_kalimat", "jumlah_kata",
        "teks_bersih", "e0_extractive_jw", "e0_ringkasan_id"
    ]
    df = df_cache[kolom_simpan].copy()
    Path("outputs").mkdir(parents=True, exist_ok=True)
    df.to_csv(path_e0, index=False, encoding="utf-8")
    print("Memuat E0 dari cache yang sinkron dengan hasil_E2.csv:", path_e0)
    display(df[["doc_id", "nama_file", "e0_extractive_jw", "e0_ringkasan_id"]].head(3))
elif not JALANKAN_API_E0 and path_e0.exists():
    df = pd.read_csv(path_e0, keep_default_na=False)
    print("Memuat E0 dari cache:", path_e0)
    display(df[["doc_id", "nama_file", "e0_extractive_jw", "e0_ringkasan_id"]].head(3))
else:
{indented}"""


E1_CELL_SETUP = r"""import os
import time
from getpass import getpass
from pathlib import Path
import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()
MODEL = "gemini-3.5-flash-lite"

path_e0 = Path("outputs/hasil_eksperimen.csv")
path_e1 = Path("outputs/hasil_E1.csv")

if path_e1.exists():
    df = pd.read_csv(path_e1, keep_default_na=False)
    print("Melanjutkan/memuat dari:", path_e1)
else:
    df = pd.read_csv(path_e0, keep_default_na=False)
    df["e1_ringkasan_id"] = ""
    print("Mulai baru dari:", path_e0)

print("Jumlah dokumen:", len(df), "| Model:", MODEL)"""


E1_CELL_PROSES = r'''def ringkas_e1(teks):
    prompt = f"""Ringkas berita berbahasa Jawa berikut dalam bahasa Indonesia.
Tulis 3 kalimat dengan susunan kalimatmu sendiri.
Jawab hanya dengan ringkasannya.

Berita:
{teks}"""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    headers = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}
    payload = {"contents": [{"parts": [{"text": prompt}]}]}

    for percobaan in range(1, 4):
        try:
            respon = requests.post(url, headers=headers, json=payload, timeout=(10, 30))
            respon.raise_for_status()
            data = respon.json()
            parts = data["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
        except (requests.RequestException, KeyError, IndexError) as err:
            if percobaan == 3:
                raise
            print(f"  Gagal ({err}), coba ulang {percobaan}/3 dalam 15 detik...", flush=True)
            time.sleep(15)

masih_kosong_e1 = df["e1_ringkasan_id"].astype(str).str.strip().eq("").any()
if masih_kosong_e1 and not os.getenv("GEMINI_API_KEY"):
    os.environ["GEMINI_API_KEY"] = getpass("Masukkan API key Gemini: ")

path_e1.parent.mkdir(parents=True, exist_ok=True)
for i in range(len(df)):
    doc_id = df.at[i, "doc_id"]
    if str(df.at[i, "e1_ringkasan_id"]).strip():
        print(f"{doc_id} sudah ada, dilewati", flush=True)
        continue
    print(f"Memproses {doc_id}...", flush=True)
    df.at[i, "e1_ringkasan_id"] = ringkas_e1(df.at[i, "teks_bersih"])
    df.to_csv(path_e1, index=False, encoding="utf-8")
    print(f"{doc_id} selesai", flush=True)
    if i < len(df) - 1:
        time.sleep(15)'''


TAMBAHAN_CELLS = [
    (
        "markdown",
        r"""### Tambahan: Audit Ekstraksi Fakta, Claim -> Evidence, & Factual-Support Rating""",
    ),
    (
        "markdown",
        r"""#### 5. Ekspor file standar (`predictions.csv`, `error_analysis.csv`) & rekap audit 33 entitas""",
    ),
    (
        "code",
        r"""kol_pred = ["doc_id", "nama_file", "e0_ringkasan_id", "e1_ringkasan_id", "e2_fakta_ekstrak", "e2_ringkasan_id"]
df_e2[kol_pred].to_csv(out_dir / "predictions.csv", index=False, encoding="utf-8")
print("Tersimpan:", out_dir / "predictions.csv")

path_audit33 = out_dir / "audit_33_terlewat_E2.csv"
if path_audit33.exists():
    df_a33 = pd.read_csv(path_audit33, keep_default_na=False)
    print("\nRekap Audit 33 Entitas Terlewat E2:")
    display(df_a33["status"].value_counts().to_frame("jumlah"))

path_err10 = out_dir / "error_analysis_10kasus.csv"
if path_err10.exists():
    df_err10 = pd.read_csv(path_err10, keep_default_na=False)
    kol_na = ["E0_rouge1_f1", "E1_rouge1_f1", "E2_rouge1_f1", "E0_fakta_terlewat", "E1_fakta_terlewat", "E2_fakta_terlewat"]
    for kol in kol_na:
        df_err10[kol] = df_err10[kol].replace("", "N/A (di luar subset D01-D10)")
    df_err10.to_csv(out_dir / "error_analysis.csv", index=False, encoding="utf-8")
    print("\n10 Kasus Error Analysis (tersimpan pula di outputs/error_analysis.csv):")
    display(df_err10[["no_kasus", "doc_id", "jenis_error", "metode_terdampak", "kutipan_masalah", "bukti_sumber"]])""",
    ),
    (
        "markdown",
        r"""#### 6. Audit tahap ekstraksi fakta E2 (`e2_fakta_ekstrak`) vs anotasi manual (D01–D10)""",
    ),
    (
        "code",
        r"""def parse_fakta_ekstrak(teks_fakta):
    hasil = {k: [] for k in KATEGORI}
    for baris in str(teks_fakta).splitlines():
        m = re.match(r"^\s*-?\s*(PERSON|PLACE|ORG|DATE|NUMBER)\s*:\s*(.*)$", baris.strip(), flags=re.I)
        if m:
            kat = m.group(1).upper()
            isi = m.group(2).strip()
            if isi:
                hasil[kat] = [x.strip() for x in re.split(r",(?!\d)\s*", isi) if x.strip()]
    return hasil

def cocok_item_ekstrak(pred_item, gold_item):
    if entitas_ada(gold_item, pred_item):
        return True
    if len(normalisasi(pred_item)) >= 3 and entitas_ada(pred_item, gold_item):
        return True
    return False

stat_ekstrak = {k: {"gold": 0, "pred": 0, "recall_cocok": 0, "prec_cocok": 0} for k in KATEGORI}
daftar_err_ekstrak = []

for _, row in df_eval.iterrows():
    pred_dict = parse_fakta_ekstrak(row["e2_fakta_ekstrak"])
    for kat in KATEGORI:
        gold_list = pisah_entitas(row[kat])
        pred_list = pred_dict[kat]
        stat_ekstrak[kat]["gold"] += len(gold_list)
        stat_ekstrak[kat]["pred"] += len(pred_list)

        teks_pred_gabung = " | ".join(pred_list)
        g_miss = []
        for g in gold_list:
            if entitas_ada(g, teks_pred_gabung) or any(cocok_item_ekstrak(p, g) for p in pred_list):
                stat_ekstrak[kat]["recall_cocok"] += 1
            else:
                g_miss.append(g)

        p_fp = []
        for p in pred_list:
            if any(cocok_item_ekstrak(p, g) for g in gold_list):
                stat_ekstrak[kat]["prec_cocok"] += 1
            else:
                p_fp.append(p)

        if g_miss or p_fp:
            daftar_err_ekstrak.append({
                "doc_id": row["doc_id"],
                "kategori": kat,
                "missed_gold": "; ".join(g_miss),
                "extra_atau_salah_ekstrak": "; ".join(p_fp),
            })

rows_ner = []
tot_g = tot_p = tot_rc = tot_pc = 0
for kat in KATEGORI:
    s = stat_ekstrak[kat]
    tot_g += s["gold"]; tot_p += s["pred"]; tot_rc += s["recall_cocok"]; tot_pc += s["prec_cocok"]
    rec = s["recall_cocok"] / s["gold"] if s["gold"] else 0.0
    prec = s["prec_cocok"] / s["pred"] if s["pred"] else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    rows_ner.append({
        "kategori": kat,
        "gold_total": s["gold"],
        "ekstrak_total": s["pred"],
        "recall_ekstrak": round(rec, 4),
        "approx_precision": round(prec, 4),
        "f1_ekstrak": round(f1, 4),
    })

rec_all = tot_rc / tot_g if tot_g else 0.0
prec_all = tot_pc / tot_p if tot_p else 0.0
f1_all = (2 * prec_all * rec_all / (prec_all + rec_all)) if (prec_all + rec_all) else 0.0
rows_ner.append({
    "kategori": "TOTAL (MICRO)",
    "gold_total": tot_g,
    "ekstrak_total": tot_p,
    "recall_ekstrak": round(rec_all, 4),
    "approx_precision": round(prec_all, 4),
    "f1_ekstrak": round(f1_all, 4),
})

df_audit_ner = pd.DataFrame(rows_ner)
df_err_ner = pd.DataFrame(daftar_err_ekstrak)
df_audit_ner.to_csv(out_dir / "audit_ekstraksi_fakta_E2.csv", index=False, encoding="utf-8")
df_err_ner.to_csv(out_dir / "audit_error_ekstraksi_E2.csv", index=False, encoding="utf-8")

print("Performa Tahap Ekstraksi Fakta E2 vs Anotasi Manual (D01–D10):")
display(df_audit_ner)
print("\nContoh Error Ekstraksi (Error Propagation ke E2):")
display(df_err_ner.head(10))""",
    ),
    (
        "markdown",
        r"""#### 7. Tabel `claim -> evidence` (minimal 10 klaim terverifikasi)""",
    ),
    (
        "code",
        r"""data_claim_evidence = [
    ("K01", "D01", "E0", "kedua mahasiswa tersebut mendapat dukungan dari Pemkot Surabaya dan Baznas", "menehi beasiswa marang siswa loro... minangka siswa SMA Maryam Surabaya", "Mistranslation", "Siswa SMA salah diterjemahkan menjadi mahasiswa oleh MT.", "Sudah diverifikasi"),
    ("K02", "D01", "E2", "Sebelum keberangkatannya pada Senin (30/11/2026), kedua siswa ... sempat diundang oleh Wali Kota Eri Cahyadi", "kandhane Hamzah, nalika ditemoni ing Balai Kota, Senen (30/11/2026)", "Misattributed", "Tanggal 30/11/2026 adalah waktu wawancara Ketua Baznas, bukan jadwal berangkat ke Rusia.", "Sudah diverifikasi"),
    ("K03", "D01", "E2", "mencakup tiket pesawat ke Bali untuk melanjutkan perjalanan ke Rusia guna mengambil program studi Pedagogical Education", "entuk bantuan tiket pesawat menyang Bali kanggo nerusake menyang Rusia ... kuliah Pedagogical Education ing Tomsk State University", "Supported", "Seluruh entitas dan relasi tujuan perjalanan serta prodi tepat.", "Sudah diverifikasi"),
    ("K04", "D02", "E2", "mengandalkan bakat alam dan proses otodidak seperti yang dialami oleh ... Suripan Sadi Hutomo, Atikunratap, Mas Har, Mas Ton, Mas Bin", "Mbokmenawa mung panggurit Suripan Sadi Hutomo sing akeh nyinau buku-buku sastra ... [Geguritan] Atikunratap ... mas har, mas ton, lan mas bin", "Contradicted / False Entity", "Suripan justru pengecualian (dosen sastra); Atikunratap adalah frasa puisi dan Mas Har/Ton/Bin tokoh puisi.", "Sudah diverifikasi"),
    ("K05", "D03", "E1", "Ludrug Surabaya merupakan seni pertunjukan tradisional yang berakar dari tradisi Lerok dan berkembang menjadi sarana kritik sosial serta perjuangan kemerdekaan berkat tokoh Cak Durasim", "Sajarah tuwuhe ludrug ing Surabaya ora bisa dipisahake saka pangaribawa tradhisi Lerok ... Ing astane Cak Durasim ... malih dadi piranti kanggo nglawan penjajah", "Supported", "Ringkasan akurat menangkap akar sejarah dan peran Cak Durasim.", "Sudah diverifikasi"),
    ("K06", "D04", "E2", "bencana longsor yang terjadi di desa Cimareme, Kecamatan Sumedang kidul, Kabupaten Sumedang, Provinsi Jawa kulon pada Selasa (20/9/2016) pukul 22.00 menimbun dua unit rumah serta menyebabkan dua orang tewas", "kedadean longsor neng desa Cimareme, Kecamatan Sumedang kidul, Kabupaten Sumedang, Provinsi Jawa kulon nang Selasa (20/9/2016) gebug 22.00 WIB. Longsor menimbun loro unit omah. Loro wong ditemokake tewas", "Supported", "Fakta lokasi, waktu, dan dampak utama akurat (menyisakan frasa Jawa 'Jawa kulon' dan tidak menyebut 2 korban diduga tertimbun).", "Sudah diverifikasi"),
    ("K07", "D05", "E2", "Yayasan Lembaga Bantuan Hukum Indonesia mencatat setidaknya terdapat 21 kasus intimidasi dan pembubaran pemutaran film sepanjang Mei 2026, termasuk insiden di Universitas Mataram pada 7 Mei 2026 dan Universitas Khairun pada 12 Mei 2026", "Miturut lapurane Yayasan Lembaga Bantuan Hukum Indonesia, saorane ana 21 kasus intimidasi ... sadawane wulan Mei 2026 ... Universitas Mataram, nalika malem Jemuwah, 7 Mei 2026 ... Universitas Khairun rikala malem Rebo, 12 Mei 2026", "Supported", "Seluruh entitas lembaga, tanggal, dan angka kasus terjaga akurat.", "Sudah diverifikasi"),
    ("K08", "D06", "E2", "mengadakan acara peringatan Hari Basa Isyarat Internasional yang ke-5 dari jam 10 pagi hingga jam 3 sore di Royal Plaza Surabaya", "WIS 5 taun iki saben tanggal 23 September dipengeti minangka Hari Basa Isyarat Internasional ... jam 10 esuk nganti jam 3 sore ing mal Royal Plaza Surabaya", "Distorted", "Durasi peringatan ('sudah 5 tahun ini') bergeser maknanya menjadi urutan ('yang ke-5').", "Sudah diverifikasi"),
    ("K09", "D09", "E2", "Korban kritis bernama Hanafi yang membonceng Damar Eko Prasetya dirawat di RS Roemani akibat luka rahang setelah peristiwa di dalan Lobak RT06, Tlogobayem, Tembalang", "kecelakaan maut neng dalan Sriwijaya, ngarep TBRS ... Hanafi warga dalan Lobak RT06, Tlogobayem, Tembalang isih ndalani perawatan neng RS Roemani", "Misattributed", "Jalan Lobak RT06 adalah alamat tempat tinggal Hanafi, bukan TKP kecelakaan.", "Sudah diverifikasi"),
    ("K10", "D10", "E2", "berhasil menciptakan robot pengendali smartphone untuk mengolak-alik gabah ... dengan biaya Rp 500 ewunan", "kasil nggawe robot orak arik gabah kang dikendhalekake saka hp smartphone ... ngentekake ragat Rp 500 ewunan", "Reversed Relation", "Arah relasi terbalik: robot dikendalikan oleh smartphone, bukan mengendalikan smartphone.", "Sudah diverifikasi"),
    ("K11", "D11", "E2", "dibintangi oleh Lukman Sardi sebagai Rama Rendra ... Freya JKT48 sebagai Cilla, dan penulis Ahmad Rizky Wahyudi", "(Ahmad Rizky Wahyudi) [di akhir teks berita]", "Misattributed", "Ahmad Rizky Wahyudi adalah penulis artikel berita, bukan kru/penulis skenario film.", "Sudah diverifikasi"),
    ("K12", "D15", "E0", "Wayah Ketigo Gunungkidul Harga BBM Turun Cara ketiga yang tidak meluas berdampak pada turunnya harga BBM di Gunungkidul", "Wayah Ketigo Rega Mbako Gunungkidul Anjlog. Wayah ketiga sing ora buyar nduwe akibat anjlokne rega mbako neng Gunungkidul", "Mistranslation", "Topik utama 'harga tembakau anjlok' berubah total menjadi 'harga BBM turun'.", "Sudah diverifikasi"),
    ("K13", "D16", "E2", "Helarius Daru Indrajaya atau yang dikenal sebagai Ndarboy Genk ... dari Daru yang lahir di Madiun dan kini tinggal di Yogyakarta", "lagu Mendhung Tanpa Udan karya Kukuh Prasetya, salah sijine lan musisi klairan Madiun kang saiki manggon ing kutha gudheg Yogyakarta", "Entity Swap", "Asal Madiun dan domisili Yogyakarta milik Kukuh Prasetya tertukar ke Helarius Daru Indrajaya.", "Sudah diverifikasi"),
    ("K14", "D18", "E2", "Kraton Ngayogyakarta menghadirkan kembali delapan brigade prajurit yang sudah lama tidak muncul sejak masa pendudukan Jepang pada tahun 1942", "ana bregada perjurit Miji Sumaatmaja, Jager, Suranata, Priyantaka, lan Langenkusuma ... wiwit jaman Jepang nguwasani Yogyakarta, taun 1942", "Contradicted", "Sumber menyebut 5 bregada, bukan 8 (diduga terbawa kata 'wolung taun' = 8 tahun sekali untuk Gunungan Brama).", "Sudah diverifikasi"),
]

df_ce = pd.DataFrame(data_claim_evidence, columns=[
    "id_klaim", "doc_id", "metode", "klaim_ringkasan", "evidence_sumber",
    "status_faktual", "catatan_audit", "verifikasi_manusia"
])
df_ce.to_csv(out_dir / "tabel_claim_evidence.csv", index=False, encoding="utf-8")
print("Tersimpan:", out_dir / "tabel_claim_evidence.csv")
display(df_ce[["id_klaim", "doc_id", "metode", "status_faktual", "klaim_ringkasan", "evidence_sumber"]])""",
    ),
    (
        "markdown",
        r"""#### 8. Factual-support rating pada 10 dokumen (D01–D10)

Skala penilaian manusia (`1-5`):
- `5`: Seluruh klaim & relasi fakta 100% akurat sesuai sumber.
- `4`: Mayoritas klaim akurat, hanya kurang detail minor / sedikit kata Jawa tanpa mengubah fakta.
- `3`: Inti benar, ada 1 kesalahan atribusi/peran atau salah terjemah minor.
- `2`: Banyak fakta hilang atau ada kesalahan atribusi besar / relasi terbalik.
- `1`: Gagal bahasa target, topik berubah total, atau mengandung halusinasi berat.""",
    ),
    (
        "code",
        r"""path_fs = Path("data/processed/factual_support_10dok.csv")
if not path_fs.exists():
    df_fs = df_eval[["doc_id", "teks_bersih", "e0_ringkasan_id", "e1_ringkasan_id", "e2_ringkasan_id"]].copy()
    for m in ["E0", "E1", "E2"]:
        df_fs[f"{m}_support_1_5"] = ""
        df_fs[f"{m}_klaim_didukung"] = ""
        df_fs[f"{m}_klaim_total"] = ""
    df_fs["catatan_validator"] = ""
    df_fs.to_csv(path_fs, index=False, encoding="utf-8")
    print("Template rating dibuat di:", path_fs)
    print("Silakan isi kolom E0/E1/E2_support_1_5 dan klaim pada 10 dokumen, lalu Run All lagi untuk rekap otomatis.")
else:
    df_fs = pd.read_csv(path_fs, keep_default_na=False)
    terisi_fs = df_fs[["E0_support_1_5", "E1_support_1_5", "E2_support_1_5"]].apply(
        lambda c: pd.to_numeric(c, errors="coerce").notna().sum()
    )
    if (terisi_fs == len(df_fs)).all():
        rekap_fs = []
        for m in ["E0", "E1", "E2"]:
            skor = pd.to_numeric(df_fs[f"{m}_support_1_5"])
            kd = pd.to_numeric(df_fs[f"{m}_klaim_didukung"], errors="coerce")
            kt = pd.to_numeric(df_fs[f"{m}_klaim_total"], errors="coerce")
            rasio_klaim = (kd.sum() / kt.sum()) if kt.sum() > 0 else float("nan")
            rekap_fs.append({
                "metode": m,
                "rata_factual_support_1_5": round(skor.mean(), 2),
                "klaim_didukung": int(kd.sum()) if kd.notna().all() else "-",
                "klaim_total": int(kt.sum()) if kt.notna().all() else "-",
                "rasio_klaim_didukung": round(rasio_klaim, 4) if pd.notna(rasio_klaim) else "-",
            })
        df_rekap_fs = pd.DataFrame(rekap_fs)
        df_rekap_fs.to_csv(out_dir / "ringkasan_factual_support_10dok.csv", index=False, encoding="utf-8")
        print("Rekap Factual-Support Rating Manusia (D01-D10):")
        display(df_rekap_fs)
    else:
        print(f"File {path_fs} masih belum terisi penuh (terisi: {terisi_fs.to_dict()}). Lengkapi dulu lalu Run All ulang.")""",
    ),
]


def main():
    semua_sel = []

    for judul_bagian, nama_file in URUTAN_NOTEBOOK:
        nb = json.loads(Path(nama_file).read_text(encoding="utf-8"))
        semua_sel.append(buat_sel("markdown", f"### {judul_bagian} (`{nama_file}`)"))

        for idx, cell in enumerate(nb.get("cells", [])):
            ctype = cell.get("cell_type", "code")
            src = "".join(cell.get("source", []))

            if nama_file == "E0.ipynb" and idx == 5:
                src = patch_e0_cell_terakhir(src)
            elif nama_file == "E1.ipynb" and idx == 1:
                src = E1_CELL_SETUP
            elif nama_file == "E1.ipynb" and idx == 3:
                src = E1_CELL_PROSES

            semua_sel.append(buat_sel(ctype, src))

    for ctype, src in TAMBAHAN_CELLS:
        semua_sel.append(buat_sel(ctype, src))

    notebook_akhir = {
        "cells": semua_sel,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.15",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }

    out_path = Path("eksperimen_utama_EXECUTED.ipynb")
    out_path.write_text(json.dumps(notebook_akhir, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Berhasil membuat {out_path} dari 6 notebook aslimu ({len(semua_sel)} sel)")


if __name__ == "__main__":
    main()