--  SQL DUMP Aplikasi Perpustakaan
--  Database  : perpustakaan

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;
SET SQL_MODE = 'NO_AUTO_VALUE_ON_ZERO';

-- Buat & pilih database
CREATE DATABASE IF NOT EXISTS `perpustakaan`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `perpustakaan`;

-- Tabel: akun
DROP TABLE IF EXISTS `akun`;
CREATE TABLE `akun` (
  `id`         INT          NOT NULL AUTO_INCREMENT,
  `username`   VARCHAR(50)  NOT NULL,
  `password`   VARCHAR(64)  NOT NULL COMMENT 'SHA-256 hash',
  `role`       ENUM('staff','member') NOT NULL,
  `id_anggota` INT          DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_username` (`username`)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

-- Tabel: buku
DROP TABLE IF EXISTS `buku`;
CREATE TABLE `buku` (
  `id`      INT          NOT NULL AUTO_INCREMENT,
  `judul`   VARCHAR(200) NOT NULL,
  `penulis` VARCHAR(100) NOT NULL,
  `tahun`   INT          NOT NULL,
  `stok`    INT          NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_judul` (`judul`)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

-- Tabel: anggota
DROP TABLE IF EXISTS `anggota`;
CREATE TABLE `anggota` (
  `id_anggota` INT          NOT NULL AUTO_INCREMENT,
  `nama`       VARCHAR(100) NOT NULL,
  `alamat`     VARCHAR(200) DEFAULT NULL,
  `no_telp`    VARCHAR(20)  DEFAULT NULL,
  PRIMARY KEY (`id_anggota`),
  UNIQUE KEY `uq_nama` (`nama`)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

-- Tabel: peminjaman
DROP TABLE IF EXISTS `peminjaman`;
CREATE TABLE `peminjaman` (
  `id_peminjaman`   INT  NOT NULL AUTO_INCREMENT,
  `id_buku`         INT  NOT NULL,
  `id_anggota`      INT  NOT NULL,
  `tanggal_pinjam`  DATE DEFAULT (CURRENT_DATE),
  `tanggal_kembali` DATE DEFAULT NULL,
  PRIMARY KEY (`id_peminjaman`),
  KEY `fk_peminjaman_buku`    (`id_buku`),
  KEY `fk_peminjaman_anggota` (`id_anggota`),
  CONSTRAINT `fk_peminjaman_buku`
    FOREIGN KEY (`id_buku`)    REFERENCES `buku`    (`id`),
  CONSTRAINT `fk_peminjaman_anggota`
    FOREIGN KEY (`id_anggota`) REFERENCES `anggota` (`id_anggota`)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

-- Data Awal: buku
INSERT INTO `buku` (`id`, `judul`, `penulis`, `tahun`, `stok`) VALUES
  (1, 'Laskar Pelangi',  'Andrea Hirata',     2005, 9),
  (2, 'Animal Farm',     'George Orwell',     1945, 9),
  (3, '1984',            'George Orwell',     1949, 9),
  (4, 'Madilog',         'Tan Malaka',        1947, 9),
  (5, 'Sapiens',         'Yuval Noah Harari', 2011, 9);

-- Data Awal: anggota
INSERT INTO `anggota` (`id_anggota`, `nama`, `alamat`, `no_telp`) VALUES
  (1, 'Jokowi',  'Rawa Buntu', '081234567890'),
  (2, 'Prabowo', 'Cisauk',     '081234567891'),
  (3, 'Ronaldo', 'Cisauk',     '081234567892'),
  (4, 'Messi',   'Cisadane',   '081234567893'),
  (5, 'Neymar',  'Cisadane',   '081234567894');

-- Data Awal: peminjaman
-- Pasangan (id_anggota, id_buku): (1,2),(2,3),(3,1),(4,4),(5,5)
-- tanggal_pinjam diisi CURRENT_DATE saat import

INSERT INTO `peminjaman` (`id_peminjaman`, `id_buku`, `id_anggota`, `tanggal_pinjam`, `tanggal_kembali`) VALUES
  (1, 2, 1, CURRENT_DATE, NULL),
  (2, 3, 2, CURRENT_DATE, NULL),
  (3, 1, 3, CURRENT_DATE, NULL),
  (4, 4, 4, CURRENT_DATE, NULL),
  (5, 5, 5, CURRENT_DATE, NULL);

-- Data Awal: akun
-- password asli untuk referensi:

--   Role   | Username  | Password asli
--   -------|-----------|---------------
--   staff  | admin     | admin123
--   member | jokowi    | jokowi
--   member | prabowo   | prabowo
--   member | ronaldo   | ronaldo
--   member | messi     | messi
--   member | neymar    | neymar

INSERT INTO `akun` (`id`, `username`, `password`, `role`, `id_anggota`) VALUES
  (1, 'admin',   '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'staff',  NULL),
  (2, 'jokowi',  '5a0bf18aec5911f32384f8e62ea23bd3f99cbb01298c2a382347eccd4d3fee9c', 'member', 1),
  (3, 'prabowo', '752b42cc3571aae40978f99ede15d7b938833d2059cc21da8fafb1061620f12f', 'member', 2),
  (4, 'ronaldo', 'e24dd2210803b4737a9bd9e3163a4ca807b63201c3bc32b68fb122ca52efff36', 'member', 3),
  (5, 'messi',   '9bcdae8ebc2a970a365103a52da830f3958f4f381fcfd544f7c0452ee09dba00', 'member', 4),
  (6, 'neymar',  '3ab7de1130a5b6afeabe4b9944908ff776594599e175a9c28146234ddf7fb7e0', 'member', 5);

-- Selesai
SET FOREIGN_KEY_CHECKS = 1;
