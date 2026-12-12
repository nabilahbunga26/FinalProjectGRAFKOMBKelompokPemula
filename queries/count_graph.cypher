// Jalankan setelah data lengkap diimpor ke Neo4j.
MATCH (node)
WITH count(node) AS jumlahNode
MATCH ()-[relasi]->()
RETURN jumlahNode, count(relasi) AS jumlahRelasi;
