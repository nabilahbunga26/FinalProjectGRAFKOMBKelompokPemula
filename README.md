# EduGraph Jatim

Aplikasi web sistem pendukung analisis pemerataan kapasitas SMA/SMK per kabupaten/kota. Backend menggunakan Python, Flask, Pandas, dan Jinja2; visualisasi menggunakan Chart.js; integrasi graph menggunakan Neo4j Python Driver dan Cypher.

## Status dataset

Dashboard memuat CSV profil bawaan di `data/profil_layanan.csv`, berisi 76 profil (38 wilayah × SMA/SMK). Jumlah sekolah dan murid diagregasikan dari GeoPortal Pendidikan Jawa Timur (snapshot 6 Desember 2026); jumlah guru negeri/swasta diambil dari Data Induk PTK Kemendikdasmen (snapshot 7 Desember 2026). Data antarsumber memiliki tanggal snapshot berbeda dan ditandai pada dashboard.

GeoJSON GeoPortal Pendidikan Jawa Timur berisi titik SMA, SMK, dan SLB. Aplikasi menyimpan **3.683 titik SMA/SMK di 38 kabupaten/kota** beserta seluruh 34 atribut sumber di `data/sekolah_jatim.geojson`. Popup menampilkan identitas, alamat, status, akreditasi, mutu, jumlah murid, tanggal sinkronisasi, koordinat, dan kontak yang dipublikasikan GeoPortal. Jenjang, NPSN, nama, status, wilayah, dan koordinat diperiksa saat ekstraksi. Pencocokan silang NPSN dengan daftar induk Kemendikdasmen masih perlu dilakukan.

Untuk memperbarui salinan peta dari sumber, jalankan `python scripts/build_map_data.py` saat koneksi internet tersedia.

Jumlah guru pada CSV terdiri dari empat tabel Data Induk PTK: SMA/SMK, masing-masing dipisahkan Negeri dan Swasta. Keempat tabel mencakup 38 wilayah; penjumlahan negeri+swasta cocok dengan total resmi masing-masing jenjang (SMA 34.878; SMK 50.622 guru). Data induk menampilkan pembaruan 7 Desember 2026. Rasio murid/guru membagi murid GeoPortal dengan guru Data Induk PTK, sehingga rasio ini merupakan gabungan dua snapshot dan bukan statistik resmi satu tabel tunggal.

## Menjalankan lokal

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Buka `http://127.0.0.1:5000`. Untuk deployment gunakan `gunicorn app:app` pada platform Linux seperti Render.

## Neo4j

Buat database Neo4j AuraDB Free atau lokal, lalu isi variabel lingkungan berikut. Jangan commit rahasia.

```powershell
$env:NEO4J_URI="neo4j+s://<instance>.databases.neo4j.io"
$env:NEO4J_USERNAME="neo4j"
$env:NEO4J_PASSWORD="<password>"
$env:FLASK_SECRET_KEY="<random-secret>"
python app.py
```

Saat profil CSV disinkronkan dengan Neo4j, aplikasi menjalankan constraint, menyinkronkan node/relasi, dan menghitung kategori reasoning. Delapan halaman kueri menjalankan Cypher pada graph aktif; bila graph belum berisi profil atau Neo4j offline, hasil dihitung dari Pandas lokal. Berkas `queries/vital_queries.cypher` berisi kueri untuk demo dan pembahasan; `queries/count_graph.cypher` menghitung bukti ukuran graph. Target tugas adalah minimal 80 node dan 100 relasi; angka aktual harus diperiksa setelah data resmi diimpor.

## Fitur

- Ringkasan dengan filter jenjang/status/wilayah yang tersinkron ke tabel dan peta, ranking berdasarkan rasio atau jumlah, selisih terhadap rerata tertimbang, perbandingan dua wilayah, profil wilayah/sekolah, sorotan komposisi, dan ekspor CSV. Pengelompokan "sekitar rerata" menggunakan rentang deskriptif ±10%, bukan ambang resmi.
- Delapan pertanyaan kebijakan vital (dua per anggota) yang dijalankan pada data aktif.
- Penalaran rule-based: dua rasio di atas rasio agregat provinsi menghasilkan `Prioritas tinjauan`; satu rasio menghasilkan `Perlu ditinjau`; selain itu `Pemantauan`.
- Skema graph, indikator status Neo4j, dan atribusi GeoPortal langsung pada peta.
- Peta Leaflet dengan cluster marker, filter jenjang/status/kabupaten, pencarian parsial/fuzzy berdasarkan nama atau lokasi, zoom dekat untuk hasil tunggal, popup semua atribut GeoPortal, dan tautan sumber.
- Agregasi dashboard bawaan menghitung lokasi sekolah, murid, dan komposisi negeri/swasta.
- Kueri murid/guru, benchmark guru, dan klasifikasi dua indikator aktif melalui data guru negeri/swasta dari Data Induk PTK.
- Peta menunjukkan lokasi fasilitas, bukan jangkauan perjalanan atau rekomendasi kebutuhan sekolah baru.

## Definisi dan batas interpretasi

- Murid per sekolah = jumlah murid total / jumlah sekolah total.
- Murid per guru = jumlah murid total / jumlah guru total.
- Acuan provinsi dihitung sebagai total murid dibagi total sekolah/guru untuk jenjang yang sama; SMA dan SMK tidak dicampur.
- Kategori adalah penyaring awal kandidat wilayah untuk verifikasi, bukan standar resmi, ukuran mutu pengajaran, atau rekomendasi pembangunan.
- Akses perjalanan memerlukan data asal penduduk, jaringan jalan/moda, dan ambang jarak atau waktu yang dinyatakan.

## Sumber data yang dirujuk

Data guru: [Data Induk PTK Kemendikdasmen](https://data.kemendikdasmen.go.id/data-induk/ptk/050000/jumlah-per-wilayah), snapshot 7 Desember 2026. GeoJSON peta diakses 6 Desember 2026. Popup mempertahankan atribut sumber termasuk kontak sekolah yang dipublikasikan GeoPortal. Data sekolah/murid dan data guru memiliki sumber serta waktu snapshot yang berbeda.

## Deklarasi penggunaan AI

GitHub Copilot digunakan untuk membantu penyusunan struktur kode, antarmuka, dan pengujian awal. Dataset GeoPortal bawaan merupakan snapshot sumber publik; cakupan, pemetaan kolom, pencocokan NPSN, interpretasi kebijakan, dan penjelasan akhir wajib diperiksa serta disetujui oleh anggota kelompok.

## Lisensi dan publikasi

Ikuti syarat penggunaan dari setiap penyedia data. Jangan mengunggah kredensial Neo4j atau data yang tidak diizinkan untuk disebarluaskan.
