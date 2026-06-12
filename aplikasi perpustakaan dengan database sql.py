# Aplikasi Perpustakaan Peminjaman Buku 
# dengan Database MySQL, Sistem Akun, dan Update Berbasis Menu

import mysql.connector
import hashlib
import csv
import os
from datetime import datetime
from contextlib import contextmanager

# Konfigurasi Database
DB_CONFIG = {
    "host":     "localhost",
    "port":     3306,
    "user":     "masing masing",
    "password": "masing masing",
    "database": "perpustakaan",
}

TAHUN_MIN = 1000
TAHUN_MAX = datetime.now().year
CSV_DIR   = "exports"  # folder output CSV

# Utlitas Umum
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def cetak_garis(panjang: int = 80, karakter: str = "-") -> None:
    print(karakter * panjang)

def cetak_judul(teks: str, lebar: int = 50) -> None:
    print("\n" + "=" * lebar)
    print(f"  {teks}")
    print("=" * lebar)

def konfirmasi(pesan: str = "Lanjutkan?") -> bool:
    return input(f"{pesan} (y/n): ").strip().lower() == "y"

# Validasi input terpusat agar mudah dipakai ulang
class Validator:
    """Kumpulan metode statis untuk validasi input pengguna."""

    @staticmethod
    def teks_wajib(prompt: str, nama_field: str = "Field") -> str | None:
        """Meminta input teks; menolak string kosong."""
        nilai = input(prompt).strip()
        if not nilai:
            print(f"! {nama_field} tidak boleh kosong.")
            return None
        return nilai

    @staticmethod
    def integer(prompt: str, nama_field: str = "Nilai",
                min_val: int | None = None, max_val: int | None = None) -> int | None:
        """Meminta input integer dengan batas opsional."""
        raw = input(prompt).strip()
        try:
            nilai = int(raw)
        except ValueError:
            print(f"! {nama_field} harus berupa angka bulat.")
            return None
        if min_val is not None and nilai < min_val:
            print(f"! {nama_field} minimal {min_val}.")
            return None
        if max_val is not None and nilai > max_val:
            print(f"! {nama_field} maksimal {max_val}.")
            return None
        return nilai

    @staticmethod
    def telepon(prompt: str) -> str:
        """Meminta nomor telepon; boleh kosong, tapi jika diisi harus digit."""
        nilai = input(prompt).strip()
        if nilai and not nilai.replace("+", "").replace("-", "").isdigit():
            print("! Nomor telepon hanya boleh berisi angka, '+', atau '-'.")
            return ""
        return nilai

    @staticmethod
    def pilihan_menu(prompt: str, opsi_valid: list[str]) -> str | None:
        """Memvalidasi pilihan menu dari daftar opsi yang sah."""
        pilihan = input(prompt).strip()
        if pilihan not in opsi_valid:
            print(f"! Pilihan tidak valid. Masukkan salah satu dari: {', '.join(opsi_valid)}")
            return None
        return pilihan


# Koneksi Database
class Database:
    """Mengelola koneksi dan inisialisasi database."""

    @staticmethod
    @contextmanager
    def koneksi():
        """Context manager; otomatis commit/rollback dan tutup koneksi."""
        conn = None
        try:
            conn = mysql.connector.connect(**DB_CONFIG)
            conn.autocommit = False
            yield conn
            conn.commit()
        except mysql.connector.Error as e:
            if conn:
                conn.rollback()
            raise RuntimeError(f"Database error: {e}") from e
        finally:
            if conn and conn.is_connected():
                conn.close()

    @staticmethod
    def buat_database_jika_belum_ada() -> None:
        cfg = {k: v for k, v in DB_CONFIG.items() if k != "database"}
        try:
            conn = mysql.connector.connect(**cfg)
            cur  = conn.cursor()
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{DB_CONFIG['database']}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            conn.commit()
            cur.close()
            conn.close()
        except mysql.connector.Error as e:
            raise RuntimeError(f"Gagal membuat database: {e}") from e

    @staticmethod
    def inisialisasi() -> None:
        Database.buat_database_jika_belum_ada()

        with Database.koneksi() as conn:
            cur = conn.cursor(dictionary=True)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS akun (
                    id         INT AUTO_INCREMENT PRIMARY KEY,
                    username   VARCHAR(50)  NOT NULL UNIQUE,
                    password   VARCHAR(64)  NOT NULL,
                    role       ENUM('staff','member') NOT NULL,
                    id_anggota INT DEFAULT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS buku (
                    id      INT AUTO_INCREMENT PRIMARY KEY,
                    judul   VARCHAR(200) NOT NULL UNIQUE,
                    penulis VARCHAR(100) NOT NULL,
                    tahun   INT          NOT NULL,
                    stok    INT          NOT NULL DEFAULT 0
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS anggota (
                    id_anggota INT AUTO_INCREMENT PRIMARY KEY,
                    nama       VARCHAR(100) NOT NULL UNIQUE,
                    alamat     VARCHAR(200),
                    no_telp    VARCHAR(20)
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS peminjaman (
                    id_peminjaman  INT AUTO_INCREMENT PRIMARY KEY,
                    id_buku        INT  NOT NULL,
                    id_anggota     INT  NOT NULL,
                    tanggal_pinjam DATE DEFAULT (CURRENT_DATE),
                    tanggal_kembali DATE,
                    FOREIGN KEY (id_buku)    REFERENCES buku(id),
                    FOREIGN KEY (id_anggota) REFERENCES anggota(id_anggota)
                )
            """)

            # Data awal — admin
            cur.execute("SELECT COUNT(*) AS c FROM akun WHERE role='staff'")
            if cur.fetchone()["c"] == 0:
                cur.execute(
                    "INSERT INTO akun (username, password, role) VALUES (%s, %s, 'staff')",
                    ("admin", hash_password("admin123"))
                )

            # Data awal — buku
            cur.execute("SELECT COUNT(*) AS c FROM buku")
            if cur.fetchone()["c"] == 0:
                cur.executemany(
                    "INSERT INTO buku (judul, penulis, tahun, stok) VALUES (%s,%s,%s,%s)",
                    [
                        ("Laskar Pelangi",  "Andrea Hirata",     2005, 10),
                        ("Animal Farm",     "George Orwell",     1945, 10),
                        ("1984",            "George Orwell",     1949, 10),
                        ("Madilog",         "Tan Malaka",        1947, 10),
                        ("Sapiens",         "Yuval Noah Harari", 2011, 10),
                    ]
                )

            # Data awal — anggota
            cur.execute("SELECT COUNT(*) AS c FROM anggota")
            if cur.fetchone()["c"] == 0:
                anggota_awal = [
                    ("Jokowi",  "Rawa Buntu", "081234567890"),
                    ("Prabowo", "Cisauk",     "081234567891"),
                    ("Ronaldo", "Cisauk",     "081234567892"),
                    ("Messi",   "Cisadane",   "081234567893"),
                    ("Neymar",  "Cisadane",   "081234567894"),
                ]
                cur.executemany(
                    "INSERT INTO anggota (nama, alamat, no_telp) VALUES (%s,%s,%s)",
                    anggota_awal
                )

            # Data awal — peminjaman
            cur.execute("SELECT COUNT(*) AS c FROM peminjaman")
            if cur.fetchone()["c"] == 0:
                for id_anggota, id_buku in [(1,2),(2,3),(3,1),(4,4),(5,5)]:
                    cur.execute(
                        "INSERT INTO peminjaman (id_anggota, id_buku) VALUES (%s,%s)",
                        (id_anggota, id_buku)
                    )
                    cur.execute("UPDATE buku SET stok=stok-1 WHERE id=%s", (id_buku,))

            # Akun member untuk anggota yang belum punya
            cur.execute("SELECT id_anggota, nama FROM anggota")
            for row in cur.fetchall():
                cur2 = conn.cursor(dictionary=True)
                cur2.execute(
                    "SELECT COUNT(*) AS c FROM akun WHERE id_anggota=%s",
                    (row["id_anggota"],)
                )
                if cur2.fetchone()["c"] == 0:
                    uname = row["nama"].lower().replace(" ", "_")
                    cur2.execute(
                        "INSERT IGNORE INTO akun (username,password,role,id_anggota) "
                        "VALUES (%s,%s,'member',%s)",
                        (uname, hash_password(row["nama"].lower()), row["id_anggota"])
                    )
                cur2.close()

            cur.close()

# Aautentikasi
class Autentikasi:

    @staticmethod
    def login() -> dict | None:
        cetak_judul("LOGIN")
        username = input("Username : ").strip()
        password = input("Password : ").strip()

        if not username or not password:
            print("! Username dan password tidak boleh kosong.")
            return None

        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute(
                    "SELECT * FROM akun WHERE username=%s AND password=%s",
                    (username, hash_password(password))
                )
                akun = cur.fetchone()
                cur.close()
        except RuntimeError as e:
            print(e)
            return None

        if akun:
            print(f"\nSelamat datang, {username}! (Role: {akun['role'].upper()})")
            return akun
        print("! Username atau password salah.")
        return None

    @staticmethod
    def register_member() -> None:
        cetak_judul("DAFTAR AKUN MEMBER")
        username = Validator.teks_wajib("Username baru : ", "Username")
        if not username: return
        password = Validator.teks_wajib("Password baru : ", "Password")
        if not password: return
        nama = Validator.teks_wajib("Nama lengkap  : ", "Nama")
        if not nama: return
        alamat  = input("Alamat        : ").strip()
        no_telp = Validator.telepon("No. Telepon   : ")

        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute("SELECT COUNT(*) AS c FROM akun WHERE username=%s", (username,))
                if cur.fetchone()["c"]:
                    print("! Username sudah digunakan.")
                    cur.close(); return
                cur.execute(
                    "SELECT COUNT(*) AS c FROM anggota WHERE LOWER(nama)=%s",
                    (nama.lower(),)
                )
                if cur.fetchone()["c"]:
                    print("! Nama anggota sudah terdaftar.")
                    cur.close(); return

                if not konfirmasi("Simpan data?"):
                    print("! Dibatalkan.")
                    cur.close(); return

                cur.execute(
                    "INSERT INTO anggota (nama, alamat, no_telp) VALUES (%s,%s,%s)",
                    (nama, alamat, no_telp)
                )
                id_anggota = cur.lastrowid
                cur.execute(
                    "INSERT INTO akun (username,password,role,id_anggota) "
                    "VALUES (%s,%s,'member',%s)",
                    (username, hash_password(password), id_anggota)
                )
                cur.close()
        except RuntimeError as e:
            print(e); return

        print(f"Akun '{username}' berhasil dibuat. Silakan login.")

    @staticmethod
    def register_staff() -> None:
        cetak_judul("TAMBAH AKUN STAFF")
        username = Validator.teks_wajib("Username baru : ", "Username")
        if not username: return
        password = Validator.teks_wajib("Password baru : ", "Password")
        if not password: return

        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute("SELECT COUNT(*) AS c FROM akun WHERE username=%s", (username,))
                if cur.fetchone()["c"]:
                    print("! Username sudah digunakan.")
                    cur.close(); return
                if not konfirmasi("Simpan akun staff baru?"):
                    print("! Dibatalkan.")
                    cur.close(); return
                cur.execute(
                    "INSERT INTO akun (username,password,role) VALUES (%s,%s,'staff')",
                    (username, hash_password(password))
                )
                cur.close()
        except RuntimeError as e:
            print(e); return

        print(f"Akun staff '{username}' berhasil ditambahkan.")

# Modul Buku
class BukuManager:

    @staticmethod
    def tampilkan_semua() -> None:
        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute("SELECT * FROM buku ORDER BY id")
                rows = cur.fetchall()
                cur.close()
        except RuntimeError as e:
            print(e); return

        if not rows:
            print("Belum ada data buku.")
            return

        header = f"{'ID':<5} {'Judul':<30} {'Penulis':<22} {'Tahun':<7} {'Stok':<6} Status"
        print(f"\n{header}")
        cetak_garis(85)
        for b in rows:
            status = "Tersedia" if b["stok"] > 0 else "Habis"
            print(f"{b['id']:<5} {b['judul']:<30} {b['penulis']:<22} "
                  f"{b['tahun']:<7} {b['stok']:<6} {status}")

    @staticmethod
    def cari() -> None:
        kata = input("Kata kunci judul: ").strip().lower()
        if not kata:
            print("! Kata kunci tidak boleh kosong.")
            return
        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute(
                    "SELECT * FROM buku WHERE LOWER(judul) LIKE %s", (f"%{kata}%",)
                )
                rows = cur.fetchall()
                cur.close()
        except RuntimeError as e:
            print(e); return

        if not rows:
            print("! Tidak ada buku yang cocok.")
            return

        print(f"\n{'ID':<5} {'Judul':<30} {'Penulis':<22} {'Tahun':<7} {'Stok':<6} Status")
        cetak_garis(85)
        for b in rows:
            status = "Tersedia" if b["stok"] > 0 else "Habis"
            print(f"{b['id']:<5} {b['judul']:<30} {b['penulis']:<22} "
                  f"{b['tahun']:<7} {b['stok']:<6} {status}")

    @staticmethod
    def tambah() -> None:
        cetak_judul("TAMBAH BUKU")
        judul = Validator.teks_wajib("Judul buku   : ", "Judul")
        if not judul: return
        penulis = Validator.teks_wajib("Penulis      : ", "Penulis")
        if not penulis: return
        tahun = Validator.integer(
            f"Tahun terbit ({TAHUN_MIN}-{TAHUN_MAX}): ", "Tahun", TAHUN_MIN, TAHUN_MAX
        )
        if tahun is None: return
        stok = Validator.integer("Jumlah stok  : ", "Stok", min_val=1)
        if stok is None: return

        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute(
                    "SELECT COUNT(*) AS c FROM buku WHERE LOWER(judul)=%s", (judul.lower(),)
                )
                if cur.fetchone()["c"]:
                    print("! Buku dengan judul ini sudah ada.")
                    cur.close(); return
                if not konfirmasi("Simpan buku?"):
                    print("! Dibatalkan.")
                    cur.close(); return
                cur.execute(
                    "INSERT INTO buku (judul,penulis,tahun,stok) VALUES (%s,%s,%s,%s)",
                    (judul, penulis, tahun, stok)
                )
                new_id = cur.lastrowid
                cur.close()
        except RuntimeError as e:
            print(e); return

        print(f"Buku '{judul}' berhasil ditambahkan (ID: {new_id}).")

    @staticmethod
    def update() -> None:
        cetak_judul("UPDATE BUKU")
        id_buku = Validator.integer("ID buku yang ingin diupdate: ", "ID", min_val=1)
        if id_buku is None: return

        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute("SELECT * FROM buku WHERE id=%s", (id_buku,))
                buku = cur.fetchone()
                if not buku:
                    print("! ID buku tidak ditemukan.")
                    cur.close(); return

                print(f"\nData saat ini:")
                print(f"  1. Judul   : {buku['judul']}")
                print(f"  2. Penulis : {buku['penulis']}")
                print(f"  3. Tahun   : {buku['tahun']}")
                print(f"  4. Stok    : {buku['stok']}")
                print("\nPilih field yang diupdate (pisah spasi, contoh: 1 3):")
                raw = input("Nomor field : ").strip()

                pilihan = {t for t in raw.split() if t in ("1","2","3","4")}
                if not pilihan:
                    print("! Tidak ada field yang dipilih.")
                    cur.close(); return

                judul_b   = buku["judul"]
                penulis_b = buku["penulis"]
                tahun_b   = buku["tahun"]
                stok_b    = buku["stok"]

                if "1" in pilihan:
                    val = input(f"Judul baru   [{buku['judul']}]: ").strip()
                    if val: judul_b = val
                if "2" in pilihan:
                    val = input(f"Penulis baru [{buku['penulis']}]: ").strip()
                    if val: penulis_b = val
                if "3" in pilihan:
                    val = Validator.integer(
                        f"Tahun baru   [{buku['tahun']}]: ",
                        "Tahun", TAHUN_MIN, TAHUN_MAX
                    )
                    if val is not None: tahun_b = val
                if "4" in pilihan:
                    val = Validator.integer(
                        f"Stok baru    [{buku['stok']}]: ",
                        "Stok", min_val=0
                    )
                    if val is not None: stok_b = val

                if not konfirmasi("\nSimpan perubahan?"):
                    print("! Dibatalkan.")
                    cur.close(); return

                cur.execute(
                    "UPDATE buku SET judul=%s,penulis=%s,tahun=%s,stok=%s WHERE id=%s",
                    (judul_b, penulis_b, tahun_b, stok_b, id_buku)
                )
                cur.close()
        except RuntimeError as e:
            print(e); return

        print("Data buku berhasil diupdate.")

    @staticmethod
    def hapus() -> None:
        cetak_judul("HAPUS BUKU")
        id_buku = Validator.integer("ID buku yang ingin dihapus: ", "ID", min_val=1)
        if id_buku is None: return

        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute("SELECT * FROM buku WHERE id=%s", (id_buku,))
                buku = cur.fetchone()
                if not buku:
                    print("! ID buku tidak ditemukan.")
                    cur.close(); return
                cur.execute(
                    "SELECT COUNT(*) AS c FROM peminjaman WHERE id_buku=%s", (id_buku,)
                )
                if cur.fetchone()["c"]:
                    print("! Buku masih dipinjam, tidak bisa dihapus.")
                    cur.close(); return

                print(f"\nData: ID={buku['id']} | {buku['judul']} | {buku['penulis']}")
                if not konfirmasi("Hapus buku ini?"):
                    print("! Dibatalkan.")
                    cur.close(); return

                cur.execute("DELETE FROM buku WHERE id=%s", (id_buku,))
                cur.close()
        except RuntimeError as e:
            print(e); return

        print(f"Buku '{buku['judul']}' berhasil dihapus.")

    @staticmethod
    def export_csv() -> None:
        """Mengekspor seluruh data buku ke file CSV."""
        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute("SELECT * FROM buku ORDER BY id")
                rows = cur.fetchall()
                cur.close()
        except RuntimeError as e:
            print(e); return

        if not rows:
            print("! Tidak ada data buku untuk diekspor.")
            return

        os.makedirs(CSV_DIR, exist_ok=True)
        nama_file = os.path.join(
            CSV_DIR, f"buku_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        with open(nama_file, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=["id","judul","penulis","tahun","stok"])
            writer.writeheader()
            writer.writerows(rows)
        print(f"Data buku diekspor ke: {nama_file}  ({len(rows)} baris)")


# Modul Anggota
class AnggotaManager:

    @staticmethod
    def tampilkan_semua() -> None:
        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute("SELECT * FROM anggota ORDER BY id_anggota")
                rows = cur.fetchall()
                print(f"\n{'ID':<6} {'Nama':<18} {'Alamat':<20} {'No. Telp':<16} Buku Dipinjam")
                cetak_garis(85)
                for a in rows:
                    cur2 = conn.cursor(dictionary=True)
                    cur2.execute(
                        "SELECT b.judul FROM peminjaman p "
                        "JOIN buku b ON b.id=p.id_buku WHERE p.id_anggota=%s",
                        (a["id_anggota"],)
                    )
                    pinjaman = cur2.fetchall()
                    cur2.close()
                    info = ", ".join(p["judul"] for p in pinjaman) if pinjaman else "-"
                    print(f"{a['id_anggota']:<6} {a['nama']:<18} {(a['alamat'] or ''):<20} "
                          f"{(a['no_telp'] or ''):<16} {info}")
                cur.close()
        except RuntimeError as e:
            print(e)

    @staticmethod
    def tambah() -> None:
        cetak_judul("TAMBAH ANGGOTA")
        nama = Validator.teks_wajib("Nama anggota : ", "Nama")
        if not nama: return
        alamat  = input("Alamat       : ").strip()
        no_telp = Validator.telepon("No. Telepon  : ")

        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute(
                    "SELECT COUNT(*) AS c FROM anggota WHERE LOWER(nama)=%s",
                    (nama.lower(),)
                )
                if cur.fetchone()["c"]:
                    print("! Nama anggota sudah terdaftar.")
                    cur.close(); return
                if not konfirmasi("Simpan anggota?"):
                    print("! Dibatalkan.")
                    cur.close(); return
                cur.execute(
                    "INSERT INTO anggota (nama,alamat,no_telp) VALUES (%s,%s,%s)",
                    (nama, alamat, no_telp)
                )
                new_id = cur.lastrowid
                cur.close()
        except RuntimeError as e:
            print(e); return

        print(f"Anggota '{nama}' berhasil ditambahkan (ID: {new_id}).")

    @staticmethod
    def update() -> None:
        cetak_judul("UPDATE ANGGOTA")
        id_anggota = Validator.integer("ID anggota yang diupdate: ", "ID", min_val=1)
        if id_anggota is None: return

        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute(
                    "SELECT * FROM anggota WHERE id_anggota=%s", (id_anggota,)
                )
                anggota = cur.fetchone()
                if not anggota:
                    print("! ID anggota tidak ditemukan.")
                    cur.close(); return

                print(f"\nData saat ini:")
                print(f"  1. Nama    : {anggota['nama']}")
                print(f"  2. Alamat  : {anggota['alamat'] or '-'}")
                print(f"  3. No Telp : {anggota['no_telp'] or '-'}")
                print("\nPilih field yang diupdate (pisah spasi, contoh: 1 3):")
                raw = input("Nomor field : ").strip()

                pilihan = {t for t in raw.split() if t in ("1","2","3")}
                if not pilihan:
                    print("! Tidak ada field yang dipilih.")
                    cur.close(); return

                nama_b   = anggota["nama"]
                alamat_b = anggota["alamat"] or ""
                telp_b   = anggota["no_telp"] or ""

                if "1" in pilihan:
                    val = input(f"Nama baru    [{anggota['nama']}]: ").strip()
                    if val:
                        cur.execute(
                            "SELECT COUNT(*) AS c FROM anggota "
                            "WHERE LOWER(nama)=%s AND id_anggota!=%s",
                            (val.lower(), id_anggota)
                        )
                        if cur.fetchone()["c"]:
                            print("! Nama sudah digunakan anggota lain.")
                            cur.close(); return
                        nama_b = val
                if "2" in pilihan:
                    val = input(f"Alamat baru  [{alamat_b}]: ").strip()
                    if val: alamat_b = val
                if "3" in pilihan:
                    val = Validator.telepon(f"No. Telp baru[{telp_b}]: ")
                    if val: telp_b = val

                if not konfirmasi("\nSimpan perubahan?"):
                    print("! Dibatalkan.")
                    cur.close(); return

                cur.execute(
                    "UPDATE anggota SET nama=%s,alamat=%s,no_telp=%s "
                    "WHERE id_anggota=%s",
                    (nama_b, alamat_b, telp_b, id_anggota)
                )
                cur.close()
        except RuntimeError as e:
            print(e); return

        print("Data anggota berhasil diupdate.")

    @staticmethod
    def hapus() -> None:
        cetak_judul("HAPUS ANGGOTA")
        id_anggota = Validator.integer("ID anggota yang dihapus: ", "ID", min_val=1)
        if id_anggota is None: return

        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute(
                    "SELECT * FROM anggota WHERE id_anggota=%s", (id_anggota,)
                )
                anggota = cur.fetchone()
                if not anggota:
                    print("! ID anggota tidak ditemukan.")
                    cur.close(); return
                cur.execute(
                    "SELECT b.judul FROM peminjaman p "
                    "JOIN buku b ON b.id=p.id_buku WHERE p.id_anggota=%s",
                    (id_anggota,)
                )
                pinjaman = cur.fetchall()
                if pinjaman:
                    judul_list = ", ".join(p["judul"] for p in pinjaman)
                    print(f"! Anggota masih meminjam: {judul_list}.")
                    print("  Kembalikan buku terlebih dahulu.")
                    cur.close(); return

                print(f"\nData: ID={anggota['id_anggota']} | {anggota['nama']} | {anggota['alamat']}")
                if not konfirmasi("Hapus anggota ini?"):
                    print("! Dibatalkan.")
                    cur.close(); return

                cur.execute("DELETE FROM akun    WHERE id_anggota=%s", (id_anggota,))
                cur.execute("DELETE FROM anggota WHERE id_anggota=%s", (id_anggota,))
                cur.close()
        except RuntimeError as e:
            print(e); return

        print(f"Anggota '{anggota['nama']}' berhasil dihapus.")

    @staticmethod
    def export_csv() -> None:
        """Mengekspor seluruh data anggota ke file CSV."""
        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute("SELECT * FROM anggota ORDER BY id_anggota")
                rows = cur.fetchall()
                cur.close()
        except RuntimeError as e:
            print(e); return

        if not rows:
            print("! Tidak ada data anggota untuk diekspor.")
            return

        os.makedirs(CSV_DIR, exist_ok=True)
        nama_file = os.path.join(
            CSV_DIR, f"anggota_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        with open(nama_file, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(
                f, fieldnames=["id_anggota","nama","alamat","no_telp"]
            )
            writer.writeheader()
            writer.writerows(rows)
        print(f"Data anggota diekspor ke: {nama_file}  ({len(rows)} baris)")

# Modul peminjam
class PeminjamanManager:

    @staticmethod
    def tampilkan_semua() -> None:
        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute(
                    "SELECT p.id_peminjaman, a.id_anggota, a.nama, "
                    "b.id AS id_buku, b.judul, p.tanggal_pinjam "
                    "FROM peminjaman p "
                    "JOIN anggota a ON a.id_anggota=p.id_anggota "
                    "JOIN buku    b ON b.id=p.id_buku "
                    "ORDER BY p.id_peminjaman"
                )
                rows = cur.fetchall()
                cur.close()
        except RuntimeError as e:
            print(e); return

        if not rows:
            print("Tidak ada data peminjaman aktif.")
            return

        print(f"\n{'#':<5} {'ID Anggota':<12} {'Nama':<18} {'ID Buku':<9} "
              f"{'Judul':<28} Tgl Pinjam")
        cetak_garis(95)
        for i, r in enumerate(rows, 1):
            tgl = str(r["tanggal_pinjam"]) if r["tanggal_pinjam"] else "-"
            print(f"{i:<5} {r['id_anggota']:<12} {r['nama']:<18} "
                  f"{r['id_buku']:<9} {r['judul']:<28} {tgl}")

    @staticmethod
    def pinjam(akun_login: dict) -> None:
        id_anggota = akun_login["id_anggota"]
        print("\nBuku tersedia saat ini:")
        BukuManager.tampilkan_semua()

        id_buku = Validator.integer("\nID buku yang ingin dipinjam: ", "ID", min_val=1)
        if id_buku is None: return

        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute("SELECT * FROM buku WHERE id=%s", (id_buku,))
                buku = cur.fetchone()
                if not buku:
                    print("! ID buku tidak ditemukan.")
                    cur.close(); return
                if buku["stok"] <= 0:
                    print(f"! Stok buku '{buku['judul']}' habis.")
                    cur.close(); return
                cur.execute(
                    "SELECT COUNT(*) AS c FROM peminjaman "
                    "WHERE id_anggota=%s AND id_buku=%s",
                    (id_anggota, id_buku)
                )
                if cur.fetchone()["c"]:
                    print(f"! Anda sudah meminjam buku '{buku['judul']}'.")
                    cur.close(); return

                cur.execute(
                    "INSERT INTO peminjaman (id_anggota,id_buku) VALUES (%s,%s)",
                    (id_anggota, id_buku)
                )
                cur.execute(
                    "UPDATE buku SET stok=stok-1 WHERE id=%s", (id_buku,)
                )
                cur.execute("SELECT stok FROM buku WHERE id=%s", (id_buku,))
                stok_sisa = cur.fetchone()["stok"]
                cur.close()
        except RuntimeError as e:
            print(e); return

        print(f"Buku '{buku['judul']}' berhasil dipinjam!")
        if stok_sisa == 0:
            print("  Perhatian: stok buku ini kini HABIS.")
        else:
            print(f"  Stok tersisa: {stok_sisa} eksemplar.")

    @staticmethod
    def kembalikan(akun_login: dict) -> None:
        id_anggota = akun_login["id_anggota"]

        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute(
                    "SELECT b.id, b.judul FROM peminjaman p "
                    "JOIN buku b ON b.id=p.id_buku WHERE p.id_anggota=%s",
                    (id_anggota,)
                )
                pinjaman = cur.fetchall()
                if not pinjaman:
                    print("! Anda tidak sedang meminjam buku apapun.")
                    cur.close(); return

                print("\nBuku yang sedang Anda pinjam:")
                for p in pinjaman:
                    print(f"  ID {p['id']}: {p['judul']}")

                id_buku = Validator.integer(
                    "\nID buku yang ingin dikembalikan: ", "ID", min_val=1
                )
                if id_buku is None: cur.close(); return

                cur.execute(
                    "SELECT COUNT(*) AS c FROM peminjaman "
                    "WHERE id_anggota=%s AND id_buku=%s",
                    (id_anggota, id_buku)
                )
                if not cur.fetchone()["c"]:
                    print("! Buku tersebut tidak ada dalam daftar pinjaman Anda.")
                    cur.close(); return

                cur.execute("SELECT * FROM buku WHERE id=%s", (id_buku,))
                buku = cur.fetchone()
                cur.execute(
                    "DELETE FROM peminjaman WHERE id_anggota=%s AND id_buku=%s",
                    (id_anggota, id_buku)
                )
                cur.execute("UPDATE buku SET stok=stok+1 WHERE id=%s", (id_buku,))
                cur.execute("SELECT stok FROM buku WHERE id=%s", (id_buku,))
                stok_baru = cur.fetchone()["stok"]
                cur.close()
        except RuntimeError as e:
            print(e); return

        print(f"Buku '{buku['judul']}' berhasil dikembalikan. Stok: {stok_baru} eksemplar.")

    @staticmethod
    def lihat_milik_saya(akun_login: dict) -> None:
        id_anggota = akun_login["id_anggota"]
        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute(
                    "SELECT b.id, b.judul, b.penulis, p.tanggal_pinjam "
                    "FROM peminjaman p JOIN buku b ON b.id=p.id_buku "
                    "WHERE p.id_anggota=%s",
                    (id_anggota,)
                )
                rows = cur.fetchall()
                cur.close()
        except RuntimeError as e:
            print(e); return

        if not rows:
            print("Anda belum meminjam buku apapun.")
            return

        print(f"\n{'ID':<6} {'Judul':<30} {'Penulis':<22} Tgl Pinjam")
        cetak_garis(75)
        for r in rows:
            tgl = str(r["tanggal_pinjam"]) if r["tanggal_pinjam"] else "-"
            print(f"{r['id']:<6} {r['judul']:<30} {r['penulis']:<22} {tgl}")

    @staticmethod
    def export_csv() -> None:
        """Mengekspor seluruh data peminjaman ke file CSV."""
        try:
            with Database.koneksi() as conn:
                cur = conn.cursor(dictionary=True)
                cur.execute(
                    "SELECT p.id_peminjaman, a.nama AS nama_anggota, "
                    "b.judul AS judul_buku, p.tanggal_pinjam, p.tanggal_kembali "
                    "FROM peminjaman p "
                    "JOIN anggota a ON a.id_anggota=p.id_anggota "
                    "JOIN buku    b ON b.id=p.id_buku "
                    "ORDER BY p.id_peminjaman"
                )
                rows = cur.fetchall()
                cur.close()
        except RuntimeError as e:
            print(e); return

        if not rows:
            print("! Tidak ada data peminjaman untuk diekspor.")
            return

        os.makedirs(CSV_DIR, exist_ok=True)
        nama_file = os.path.join(
            CSV_DIR, f"peminjaman_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        # Konversi objek date ke string agar bisa ditulis CSV
        for r in rows:
            r["tanggal_pinjam"]   = str(r["tanggal_pinjam"])   if r["tanggal_pinjam"]   else ""
            r["tanggal_kembali"]  = str(r["tanggal_kembali"])  if r["tanggal_kembali"]  else ""

        with open(nama_file, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(
                f, fieldnames=[
                    "id_peminjaman","nama_anggota","judul_buku",
                    "tanggal_pinjam","tanggal_kembali"
                ]
            )
            writer.writeheader()
            writer.writerows(rows)
        print(f"Data peminjaman diekspor ke: {nama_file}  ({len(rows)} baris)")

# Loop menu
def jalankan_staff(akun: dict) -> None:
    while True:
        print("\n" + "=" * 50)
        print("  MENU STAFF")
        print("=" * 50)
        print("  [BUKU]")
        print("  1.  Tampilkan Semua Buku")
        print("  2.  Cari Buku")
        print("  3.  Tambah Buku")
        print("  4.  Update Buku")
        print("  5.  Hapus Buku")
        print("  6.  Export Buku ke CSV")
        print("  [ANGGOTA]")
        print("  7.  Tampilkan Semua Anggota")
        print("  8.  Tambah Anggota")
        print("  9.  Update Anggota")
        print("  10. Hapus Anggota")
        print("  11. Export Anggota ke CSV")
        print("  [PEMINJAMAN]")
        print("  12. Tampilkan Semua Peminjaman")
        print("  13. Export Peminjaman ke CSV")
        print("  [AKUN]")
        print("  14. Tambah Akun Staff")
        print("  0.  Logout")
        cetak_garis(50)

        opsi = {str(i) for i in range(15)}
        pilihan = Validator.pilihan_menu("Pilih menu: ", list(opsi))
        if pilihan is None: continue

        match pilihan:
            case "1":  BukuManager.tampilkan_semua()
            case "2":  BukuManager.cari()
            case "3":  BukuManager.tambah()
            case "4":  BukuManager.update()
            case "5":  BukuManager.hapus()
            case "6":  BukuManager.export_csv()
            case "7":  AnggotaManager.tampilkan_semua()
            case "8":  AnggotaManager.tambah()
            case "9":  AnggotaManager.update()
            case "10": AnggotaManager.hapus()
            case "11": AnggotaManager.export_csv()
            case "12": PeminjamanManager.tampilkan_semua()
            case "13": PeminjamanManager.export_csv()
            case "14": Autentikasi.register_staff()
            case "0":
                print("Logout. Sampai jumpa!")
                break

def jalankan_member(akun: dict) -> None:
    while True:
        print("\n" + "=" * 50)
        print("  MENU MEMBER")
        print("=" * 50)
        print("  1. Tampilkan Semua Buku")
        print("  2. Cari Buku")
        print("  3. Pinjam Buku")
        print("  4. Kembalikan Buku")
        print("  5. Buku yang Saya Pinjam")
        print("  0. Logout")
        cetak_garis(50)

        opsi = ["0","1","2","3","4","5"]
        pilihan = Validator.pilihan_menu("Pilih menu: ", opsi)
        if pilihan is None: continue

        match pilihan:
            case "1": BukuManager.tampilkan_semua()
            case "2": BukuManager.cari()
            case "3": PeminjamanManager.pinjam(akun)
            case "4": PeminjamanManager.kembalikan(akun)
            case "5": PeminjamanManager.lihat_milik_saya(akun)
            case "0":
                print("Logout. Sampai jumpa!")
                break

# Titik masuk
def main() -> None:
    try:
        Database.inisialisasi()
    except RuntimeError as e:
        print(f"[ERROR] Gagal inisialisasi database: {e}")
        return

    cetak_judul("APLIKASI PERPUSTAKAAN — Selamat Datang!", lebar=50)

    while True:
        print("\n1. Login")
        print("2. Daftar Akun Member")
        print("0. Keluar Program")
        pilihan = Validator.pilihan_menu("Pilih (0-2): ", ["0","1","2"])
        if pilihan is None: continue

        match pilihan:
            case "1":
                akun = Autentikasi.login()
                if akun:
                    if akun["role"] == "staff":
                        jalankan_staff(akun)
                    else:
                        jalankan_member(akun)
            case "2":
                Autentikasi.register_member()
            case "0":
                print("Terima kasih telah menggunakan aplikasi perpustakaan.")
                break
if __name__ == "__main__":
    main()