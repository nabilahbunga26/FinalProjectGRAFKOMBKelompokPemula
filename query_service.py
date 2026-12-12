QUERY_CODE = {
    1: """MATCH (w:Wilayah)-[:MEMILIKI_PROFIL]->(p:ProfilLayanan)-[:UNTUK_JENJANG]->(:Jenjang {kode: $level})
MATCH (p)-[:UNTUK_PERIODE]->(:PeriodeData {periode: $period})
WHERE p.jumlahSekolahTotal > 0
RETURN w.nama AS nama_wilayah, p.jumlahMuridTotal AS jumlah_murid_total, p.jumlahSekolahTotal AS jumlah_sekolah_total,
       toFloat(p.jumlahMuridTotal) / p.jumlahSekolahTotal AS murid_per_sekolah, p.sumber AS sumber, p.urlSumber AS url_sumber
ORDER BY murid_per_sekolah DESC LIMIT 10""",
    2: """MATCH (w:Wilayah)-[:MEMILIKI_PROFIL]->(p:ProfilLayanan)-[:UNTUK_JENJANG]->(:Jenjang {kode: $level})
MATCH (p)-[:UNTUK_PERIODE]->(:PeriodeData {periode: $period})
WHERE p.jumlahSekolahTotal > 0
RETURN w.nama AS nama_wilayah, p.jumlahMuridTotal AS jumlah_murid_total, p.jumlahSekolahTotal AS jumlah_sekolah_total,
       toFloat(p.jumlahMuridTotal) / p.jumlahSekolahTotal AS murid_per_sekolah, p.sumber AS sumber, p.urlSumber AS url_sumber
ORDER BY murid_per_sekolah DESC LIMIT 10""",
    3: """MATCH (w:Wilayah)-[:MEMILIKI_PROFIL]->(p:ProfilLayanan)-[:UNTUK_JENJANG]->(:Jenjang {kode: $level})
MATCH (p)-[:UNTUK_PERIODE]->(:PeriodeData {periode: $period})
WHERE p.jumlahGuruTotal > 0
RETURN w.nama AS nama_wilayah, p.jumlahMuridTotal AS jumlah_murid_total, p.jumlahGuruTotal AS jumlah_guru_total,
       toFloat(p.jumlahMuridTotal) / p.jumlahGuruTotal AS murid_per_guru, p.sumber AS sumber, p.urlSumber AS url_sumber
ORDER BY murid_per_guru DESC LIMIT 10""",
    4: """MATCH (w:Wilayah)-[:MEMILIKI_PROFIL]->(p:ProfilLayanan)-[:UNTUK_JENJANG]->(:Jenjang {kode: $level})
MATCH (p)-[:UNTUK_PERIODE]->(:PeriodeData {periode: $period})
WHERE p.jumlahGuruTotal > 0
RETURN w.nama AS nama_wilayah, p.jumlahMuridTotal AS jumlah_murid_total, p.jumlahGuruTotal AS jumlah_guru_total,
       toFloat(p.jumlahMuridTotal) / p.jumlahGuruTotal AS murid_per_guru, p.sumber AS sumber, p.urlSumber AS url_sumber
ORDER BY murid_per_guru DESC LIMIT 10""",
    5: """MATCH (p:ProfilLayanan)-[:UNTUK_JENJANG]->(:Jenjang {kode: $level})
MATCH (p)-[:UNTUK_PERIODE]->(:PeriodeData {periode: $period})
WHERE p.jumlahSekolahTotal > 0 AND p.jumlahGuruTotal > 0
WITH collect(p) AS profiles, sum(p.jumlahMuridTotal) AS totalMurid,
     sum(p.jumlahSekolahTotal) AS totalSekolah, sum(p.jumlahGuruTotal) AS totalGuru
WITH profiles, toFloat(totalMurid) / totalSekolah AS acuanSekolah,
     toFloat(totalMurid) / totalGuru AS acuanGuru
UNWIND profiles AS p
MATCH (w:Wilayah)-[:MEMILIKI_PROFIL]->(p)
WITH w, p, acuanSekolah, acuanGuru,
     toFloat(p.jumlahMuridTotal) / p.jumlahSekolahTotal AS rasioSekolah,
     toFloat(p.jumlahMuridTotal) / p.jumlahGuruTotal AS rasioGuru
RETURN w.nama AS nama_wilayah, rasioSekolah AS murid_per_sekolah, acuanSekolah AS nilai_acuan_murid_per_sekolah,
       rasioGuru AS murid_per_guru, acuanGuru AS nilai_acuan_murid_per_guru,
      CASE WHEN rasioSekolah > acuanSekolah AND rasioGuru > acuanGuru THEN 'Kedua rasio di atas pembanding'
          WHEN rasioSekolah > acuanSekolah THEN 'Murid per sekolah di atas pembanding'
          WHEN rasioGuru > acuanGuru THEN 'Murid per guru di atas pembanding'
          ELSE 'Kedua indikator tidak melampaui pembanding' END AS alasan,
       CASE WHEN rasioSekolah > acuanSekolah AND rasioGuru > acuanGuru THEN 'Prioritas tinjauan'
            WHEN rasioSekolah > acuanSekolah OR rasioGuru > acuanGuru THEN 'Perlu ditinjau'
            ELSE 'Pemantauan' END AS kategori, p.sumber AS sumber, p.urlSumber AS url_sumber
ORDER BY rasioSekolah DESC""",
    6: """MATCH (p:ProfilLayanan)-[:UNTUK_JENJANG]->(:Jenjang {kode: $level})
MATCH (p)-[:UNTUK_PERIODE]->(:PeriodeData {periode: $period})
WHERE p.jumlahSekolahTotal > 0 AND p.jumlahGuruTotal > 0
WITH collect(p) AS profiles, sum(p.jumlahMuridTotal) AS totalMurid,
     sum(p.jumlahSekolahTotal) AS totalSekolah, sum(p.jumlahGuruTotal) AS totalGuru
WITH profiles, toFloat(totalMurid) / totalSekolah AS acuanSekolah,
     toFloat(totalMurid) / totalGuru AS acuanGuru
UNWIND profiles AS p
MATCH (w:Wilayah)-[:MEMILIKI_PROFIL]->(p)
WITH w, p, acuanSekolah, acuanGuru,
     toFloat(p.jumlahMuridTotal) / p.jumlahSekolahTotal AS rasioSekolah,
     toFloat(p.jumlahMuridTotal) / p.jumlahGuruTotal AS rasioGuru
RETURN w.nama AS nama_wilayah, rasioSekolah AS murid_per_sekolah, acuanSekolah AS nilai_acuan_murid_per_sekolah,
       rasioGuru AS murid_per_guru, acuanGuru AS nilai_acuan_murid_per_guru,
      CASE WHEN rasioSekolah > acuanSekolah AND rasioGuru > acuanGuru THEN 'Kedua rasio di atas pembanding'
          WHEN rasioSekolah > acuanSekolah THEN 'Murid per sekolah di atas pembanding'
          WHEN rasioGuru > acuanGuru THEN 'Murid per guru di atas pembanding'
          ELSE 'Kedua indikator tidak melampaui pembanding' END AS alasan,
       CASE WHEN rasioSekolah > acuanSekolah AND rasioGuru > acuanGuru THEN 'Prioritas tinjauan'
            WHEN rasioSekolah > acuanSekolah OR rasioGuru > acuanGuru THEN 'Perlu ditinjau'
            ELSE 'Pemantauan' END AS kategori, p.sumber AS sumber, p.urlSumber AS url_sumber
ORDER BY rasioSekolah DESC""",
    7: """MATCH (w:Wilayah)-[:MEMILIKI_PROFIL]->(p:ProfilLayanan)-[:UNTUK_JENJANG]->(:Jenjang {kode: $level})
MATCH (p)-[:UNTUK_PERIODE]->(:PeriodeData {periode: $period})
RETURN w.nama AS nama_wilayah, p.jumlahSekolahNegeri AS jumlah_sekolah_negeri,
       p.jumlahSekolahSwasta AS jumlah_sekolah_swasta,
       100.0 * p.jumlahSekolahNegeri / CASE WHEN p.jumlahSekolahTotal = 0 THEN 1 ELSE p.jumlahSekolahTotal END AS porsi_sekolah_negeri_pct,
       p.jumlahMuridNegeri AS jumlah_murid_negeri, p.jumlahMuridSwasta AS jumlah_murid_swasta,
       100.0 * p.jumlahMuridNegeri / CASE WHEN p.jumlahMuridTotal = 0 THEN 1 ELSE p.jumlahMuridTotal END AS porsi_murid_negeri_pct,
       p.sumber AS sumber, p.urlSumber AS url_sumber
ORDER BY porsi_murid_negeri_pct DESC""",
    8: """MATCH (w:Wilayah)-[:MEMILIKI_PROFIL]->(p:ProfilLayanan)-[:UNTUK_JENJANG]->(:Jenjang {kode: $level})
MATCH (p)-[:UNTUK_PERIODE]->(:PeriodeData {periode: $period})
RETURN w.nama AS nama_wilayah, p.jumlahSekolahNegeri AS jumlah_sekolah_negeri,
       p.jumlahSekolahSwasta AS jumlah_sekolah_swasta,
       100.0 * p.jumlahSekolahNegeri / CASE WHEN p.jumlahSekolahTotal = 0 THEN 1 ELSE p.jumlahSekolahTotal END AS porsi_sekolah_negeri_pct,
       p.jumlahMuridNegeri AS jumlah_murid_negeri, p.jumlahMuridSwasta AS jumlah_murid_swasta,
       100.0 * p.jumlahMuridNegeri / CASE WHEN p.jumlahMuridTotal = 0 THEN 1 ELSE p.jumlahMuridTotal END AS porsi_murid_negeri_pct,
       p.sumber AS sumber, p.urlSumber AS url_sumber
ORDER BY porsi_murid_negeri_pct DESC""",
}
