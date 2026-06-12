# Aplikasi Perpustakaan

Aplikasi CRUD berbasis Python untuk manajemen peminjaman buku perpustakaan dengan database MySQL dan sistem autentikasi berbasis peran (role-based).

---

## Pemahaman Bisnis

Proyek ini ditujukan untuk domain pendidikan/layanan perpustakaan, khususnya dalam mengelola data peminjaman buku secara efisien dan terpusat. Pencatatan peminjaman yang akurat sangat penting untuk memastikan kelancaran operasional perpustakaan, melacak ketersediaan buku, serta mencegah kehilangan data yang rentan terjadi pada sistem manual.

**Manfaat:**

- Peningkatan akurasi dan konsistensi data buku serta anggota
- Proses peminjaman dan pengembalian yang lebih cepat dan terstruktur
- Pencarian ketersediaan buku dan riwayat peminjaman yang mudah
- Minimalisasi risiko data duplikat atau data hilang
- Pemantauan aktivitas perpustakaan yang lebih mudah melalui ekspor CSV
- Keamanan data dengan enkripsi password menggunakan algoritma SHA-256

**Target Pengguna:**

Aplikasi ini dirancang untuk dua jenis pengguna:

- **Staff/Admin** → mengelola inventaris buku, data anggota, data peminjaman, dan akun pengguna
- **Member/Anggota** → meminjam dan mengembalikan buku secara mandiri melalui akun pribadi

---

## Fitur

### Create (Tambah Data)
- Menambah data buku baru (judul, penulis, tahun terbit, stok)
- Menambah data anggota baru (nama, alamat, nomor telepon)
- Mendaftarkan akun member baru (username, password, data pribadi)
- Menambahkan akun staff baru (khusus oleh staff yang sudah login)
- Validasi ketat: judul buku unik, username unik, nama anggota unik, tahun terbit dalam rentang valid

### Read (Tampil & Cari)
- Menampilkan seluruh daftar buku beserta status ketersediaan (Tersedia/Habis)
- Mencari buku berdasarkan kata kunci judul (pencarian sebagian/partial)
- Menampilkan seluruh data anggota
- Menampilkan seluruh riwayat peminjaman aktif
- Member dapat melihat daftar buku yang sedang dipinjam sendiri

### Update (Perbarui Data)
- Memperbarui data buku secara selektif per field (judul, penulis, tahun, stok)
- Memperbarui data anggota (nama, alamat, nomor telepon)
- Perubahan langsung tersinkronisasi dengan database MySQL

### Delete (Hapus Data)
- Menghapus data buku (hanya jika tidak sedang dipinjam)
- Menghapus data anggota beserta akun terkait (hanya jika tidak ada peminjaman aktif)
- Dilengkapi konfirmasi sebelum penghapusan untuk menghindari kesalahan

### Peminjaman & Pengembalian
- Peminjaman buku dengan validasi stok dan pemeriksaan duplikasi peminjaman
- Pengembalian buku dengan pemulihan stok otomatis
- Tanggal pinjam dicatat otomatis di database

### Ekspor CSV
- Ekspor data buku ke file CSV
- Ekspor data anggota ke file CSV
- Ekspor seluruh data peminjaman ke file CSV dengan timestamp pada nama file

---

## Instalasi

### Prasyarat
- Python 3.10 atau lebih baru (mendukung `match-case` dan type hint modern)
- MySQL Server 8.0 atau lebih baru
- Library Python: `mysql-connector-python`

### Langkah Instalasi

1. **Clone repositori:**
   ```bash
   git clone https://github.com/username/aplikasi-perpustakaan.git
   cd aplikasi-perpustakaan
   ```

2. **Install dependensi:**
   ```bash
   pip install mysql-connector-python
   ```

3. **Konfigurasi koneksi database:**

   Buka file `aplikasi_perpustakaan_dengan_database_sql.py` dan sesuaikan bagian berikut:
   ```python
   DB_CONFIG = {
       "host":     "localhost",
       "port":     3306,
       "user":     "username_mysql_anda",
       "password": "password_mysql_anda",
       "database": "perpustakaan",
   }
   ```

4. **Jalankan aplikasi:**
   ```bash
   python aplikasi_perpustakaan_dengan_database_sql.py
   ```

   Database dan tabel akan dibuat secara otomatis saat pertama kali dijalankan, beserta data awal (buku, anggota, dan akun).

---

## Cara Penggunaan

Jalankan aplikasi dari terminal:
```bash
python aplikasi_perpustakaan_dengan_database_sql.py
```

**Akun Bawaan (Default):**

| Role  | Username | Password  |
|-------|----------|-----------|
| Staff | `admin`  | `admin123` |

> Akun member awal dibuat otomatis berdasarkan data anggota bawaan (username = nama lowercase, password = nama lowercase).

**Alur Penggunaan:**

1. Pilih **Login** untuk masuk ke sistem
2. Masukkan username dan password
3. Pilih menu sesuai kebutuhan berdasarkan role:
   - **Staff**: kelola buku, anggota, peminjaman, akun, dan ekspor data
   - **Member**: lihat buku, pinjam, kembalikan, dan cek buku yang sedang dipinjam
4. Pilih **0 (Logout)** untuk keluar dari sesi

---

## Model Data

Proyek ini menggunakan database MySQL dengan empat tabel utama:

**Tabel `akun`**
| Field       | Tipe                    | Keterangan                          |
|-------------|-------------------------|-------------------------------------|
| `id`        | INT (Auto Increment PK) | ID unik akun                        |
| `username`  | VARCHAR(50) UNIQUE      | Nama pengguna                       |
| `password`  | VARCHAR(64)             | Password ter-hash (SHA-256)         |
| `role`      | ENUM('staff','member')  | Peran pengguna                      |
| `id_anggota`| INT (nullable)          | Relasi ke tabel anggota (untuk member) |

**Tabel `buku`**
| Field     | Tipe                     | Keterangan              |
|-----------|--------------------------|-------------------------|
| `id`      | INT (Auto Increment PK)  | ID unik buku            |
| `judul`   | VARCHAR(200) UNIQUE      | Judul buku              |
| `penulis` | VARCHAR(100)             | Nama penulis            |
| `tahun`   | INT                      | Tahun terbit            |
| `stok`    | INT                      | Jumlah eksemplar tersedia |

**Tabel `anggota`**
| Field        | Tipe                     | Keterangan              |
|--------------|--------------------------|-------------------------|
| `id_anggota` | INT (Auto Increment PK)  | ID unik anggota         |
| `nama`       | VARCHAR(100) UNIQUE      | Nama lengkap anggota    |
| `alamat`     | VARCHAR(200)             | Alamat anggota          |
| `no_telp`    | VARCHAR(20)              | Nomor telepon           |

**Tabel `peminjaman`**
| Field            | Tipe                    | Keterangan                      |
|------------------|-------------------------|---------------------------------|
| `id_peminjaman`  | INT (Auto Increment PK) | ID unik transaksi               |
| `id_buku`        | INT (FK → buku)         | Referensi ke buku yang dipinjam |
| `id_anggota`     | INT (FK → anggota)      | Referensi ke anggota peminjam   |
| `tanggal_pinjam` | DATE                    | Tanggal peminjaman (otomatis)   |
| `tanggal_kembali`| DATE (nullable)         | Tanggal pengembalian            |

---

## Kontribusi

Kontribusi sangat terbuka untuk proyek ini! Silakan buka *pull request* atau ajukan *issue* jika menemukan bug atau memiliki saran pengembangan.
