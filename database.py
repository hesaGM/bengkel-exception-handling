import sqlite3
from pathlib import Path

from exceptions import DatabaseError

DB_PATH = str(Path(__file__).resolve().parent / "bengkel.db")


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Membuka koneksi ke database SQLite dan mengaktifkan foreign key."""
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn
    except sqlite3.Error as e:
        raise DatabaseError(f"Gagal terhubung ke database: {e}") from e


def init_db(db_path: str = DB_PATH) -> None:
    """Membuat tabel-tabel jika belum ada."""
    conn = get_connection(db_path)
    try:
        with conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS pelanggan (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nama TEXT NOT NULL,
                    is_member INTEGER NOT NULL CHECK (is_member IN (0, 1))
                );

                CREATE TABLE IF NOT EXISTS kendaraan (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    plat_nomor TEXT NOT NULL UNIQUE,
                    merk TEXT NOT NULL,
                    jenis TEXT NOT NULL CHECK (jenis IN ('motor', 'mobil')),
                    detail TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS work_orders (
                    id_wo TEXT PRIMARY KEY,
                    pelanggan_id INTEGER NOT NULL,
                    kendaraan_id INTEGER NOT NULL,
                    mekanik TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Antre'
                        CHECK (status IN ('Antre', 'Dikerjakan', 'Selesai')),
                    FOREIGN KEY (pelanggan_id) REFERENCES pelanggan(id),
                    FOREIGN KEY (kendaraan_id) REFERENCES kendaraan(id)
                );

                CREATE TABLE IF NOT EXISTS work_order_layanan (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_wo TEXT NOT NULL,
                    nama_layanan TEXT NOT NULL,
                    harga INTEGER NOT NULL CHECK (harga >= 0),
                    UNIQUE (id_wo, nama_layanan),
                    FOREIGN KEY (id_wo) REFERENCES work_orders(id_wo)
                        ON DELETE CASCADE
                );
                """
            )
    except sqlite3.Error as e:
        raise DatabaseError(f"Gagal menginisialisasi tabel database: {e}") from e
    finally:
        conn.close()
