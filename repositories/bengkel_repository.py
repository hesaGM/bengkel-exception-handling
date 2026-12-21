import sqlite3

from database import DB_PATH, get_connection
from exceptions import DatabaseError
from models.kendaraan import Mobil, Motor
from models.layanan import Layanan
from models.pelanggan import Pelanggan
from models.work_order import WorkOrder


class BengkelRepository:
    """Layer repository: seluruh operasi SQL CRUD ke SQLite."""

    def __init__(self, db_path: str = DB_PATH):
        self._db_path = db_path

    # ========================================================================
    # HELPER INTERNAL (Mapping Row <-> Objek Model)
    # ========================================================================

    def _bangun_work_order(
        self, conn: sqlite3.Connection, row: sqlite3.Row
    ) -> WorkOrder:
        pelanggan = Pelanggan(row["nama"], bool(row["is_member"]))

        # Rekonstruksi objek polimorfik (Motor / Mobil)
        if row["jenis"] == "motor":
            kendaraan = Motor(row["plat_nomor"], row["merk"], row["detail"])
        else:
            kendaraan = Mobil(row["plat_nomor"], row["merk"], row["detail"])

        layanan_rows = conn.execute(
            """
            SELECT nama_layanan, harga
            FROM work_order_layanan
            WHERE id_wo = ?
            ORDER BY id ASC
            """,
            (row["id_wo"],),
        ).fetchall()

        daftar_layanan = [
            Layanan(r["nama_layanan"], r["harga"]) for r in layanan_rows
        ]

        return WorkOrder(
            id_wo=row["id_wo"],
            pelanggan=pelanggan,
            kendaraan=kendaraan,
            mekanik=row["mekanik"],
            status=row["status"],
            daftar_layanan=daftar_layanan,
        )

    # ========================================================================
    # CREATE
    # ========================================================================

    def simpan_work_order(self, wo: WorkOrder) -> None:
        """Menyimpan Work Order baru beserta pelanggan, kendaraan, dan layanan."""
        conn = get_connection(self._db_path)
        try:
            with conn:
                cur_pel = conn.execute(
                    "INSERT INTO pelanggan (nama, is_member) VALUES (?, ?)",
                    (wo.pelanggan.nama, int(wo.pelanggan.cek_member())),
                )
                pelanggan_id = cur_pel.lastrowid

                # Pakai kendaraan lama jika plat_nomor sudah ada (hindari error UNIQUE)
                row_kend = conn.execute(
                    "SELECT id FROM kendaraan WHERE plat_nomor = ?",
                    (wo.kendaraan.plat_nomor,),
                ).fetchone()

                if row_kend is not None:
                    kendaraan_id = row_kend["id"]
                else:
                    if isinstance(wo.kendaraan, Motor):
                        jenis, detail = "motor", wo.kendaraan.jenis_motor
                    elif isinstance(wo.kendaraan, Mobil):
                        jenis, detail = "mobil", wo.kendaraan.tipe_mobil
                    else:
                        raise DatabaseError(
                            f"Jenis kendaraan tidak dikenali: {type(wo.kendaraan).__name__}"
                        )

                    cur_kend = conn.execute(
                        """
                        INSERT INTO kendaraan (plat_nomor, merk, jenis, detail)
                        VALUES (?, ?, ?, ?)
                        """,
                        (wo.kendaraan.plat_nomor, wo.kendaraan.merk, jenis, detail),
                    )
                    kendaraan_id = cur_kend.lastrowid

                conn.execute(
                    """
                    INSERT INTO work_orders
                        (id_wo, pelanggan_id, kendaraan_id, mekanik, status)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (wo.id_wo, pelanggan_id, kendaraan_id, wo.mekanik, wo.status),
                )

                for layanan in wo.daftar_layanan:
                    conn.execute(
                        """
                        INSERT INTO work_order_layanan (id_wo, nama_layanan, harga)
                        VALUES (?, ?, ?)
                        """,
                        (wo.id_wo, layanan.nama_layanan, layanan.harga),
                    )
        except sqlite3.IntegrityError as e:
            raise DatabaseError(f"Data duplikat atau melanggar constraint: {e}") from e
        except sqlite3.Error as e:
            raise DatabaseError(f"Gagal menyimpan Work Order: {e}") from e
        finally:
            conn.close()

    def tambah_layanan(self, id_wo: str, layanan: Layanan) -> None:
        """Menambahkan satu layanan ke Work Order yang sudah ada."""
        conn = get_connection(self._db_path)
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO work_order_layanan (id_wo, nama_layanan, harga)
                    VALUES (?, ?, ?)
                    """,
                    (id_wo, layanan.nama_layanan, layanan.harga),
                )
        except sqlite3.IntegrityError as e:
            raise DatabaseError(
                f"Layanan '{layanan.nama_layanan}' duplikat atau WO '{id_wo}' tidak ditemukan."
            ) from e
        except sqlite3.Error as e:
            raise DatabaseError(f"Gagal menambah layanan: {e}") from e
        finally:
            conn.close()

    # ========================================================================
    # READ
    # ========================================================================

    def ambil_semua_work_order(self) -> list[WorkOrder]:
        """Mengambil seluruh Work Order dari database."""
        conn = get_connection(self._db_path)
        try:
            rows = conn.execute(
                """
                SELECT
                    w.id_wo, w.mekanik, w.status,
                    p.nama, p.is_member,
                    k.plat_nomor, k.merk, k.jenis, k.detail
                FROM work_orders w
                JOIN pelanggan p ON p.id = w.pelanggan_id
                JOIN kendaraan k ON k.id = w.kendaraan_id
                ORDER BY w.id_wo ASC
                """
            ).fetchall()
            return [self._bangun_work_order(conn, row) for row in rows]
        except sqlite3.Error as e:
            raise DatabaseError(f"Gagal membaca daftar Work Order: {e}") from e
        finally:
            conn.close()

    def ambil_work_order_by_id(self, id_wo: str) -> WorkOrder | None:
        """Mengambil satu Work Order berdasarkan ID, atau None jika tidak ada."""
        conn = get_connection(self._db_path)
        try:
            row = conn.execute(
                """
                SELECT
                    w.id_wo, w.mekanik, w.status,
                    p.nama, p.is_member,
                    k.plat_nomor, k.merk, k.jenis, k.detail
                FROM work_orders w
                JOIN pelanggan p ON p.id = w.pelanggan_id
                JOIN kendaraan k ON k.id = w.kendaraan_id
                WHERE w.id_wo = ?
                """,
                (id_wo,),
            ).fetchone()
            if row is None:
                return None
            return self._bangun_work_order(conn, row)
        except sqlite3.Error as e:
            raise DatabaseError(f"Gagal mencari Work Order '{id_wo}': {e}") from e
        finally:
            conn.close()

    def hitung_wo_aktif_mekanik(self, mekanik: str) -> int:
        """Menghitung jumlah Work Order mekanik yang statusnya belum 'Selesai'."""
        conn = get_connection(self._db_path)
        try:
            row = conn.execute(
                """
                SELECT COUNT(*) AS jumlah
                FROM work_orders
                WHERE mekanik = ? AND status != 'Selesai'
                """,
                (mekanik,),
            ).fetchone()
            return int(row["jumlah"])
        except sqlite3.Error as e:
            raise DatabaseError(f"Gagal menghitung WO mekanik '{mekanik}': {e}") from e
        finally:
            conn.close()

    # ========================================================================
    # UPDATE
    # ========================================================================

    def ubah_status_wo(self, id_wo: str, status_baru: str) -> bool:
        """Mengubah status WO. Mengembalikan True jika baris ditemukan."""
        conn = get_connection(self._db_path)
        try:
            with conn:
                cur = conn.execute(
                    "UPDATE work_orders SET status = ? WHERE id_wo = ?",
                    (status_baru, id_wo),
                )
                return cur.rowcount > 0
        except sqlite3.IntegrityError as e:
            raise DatabaseError(f"Status '{status_baru}' tidak valid.") from e
        except sqlite3.Error as e:
            raise DatabaseError(f"Gagal mengubah status WO: {e}") from e
        finally:
            conn.close()

    def ubah_mekanik_wo(self, id_wo: str, mekanik_baru: str) -> bool:
        """Mengubah mekanik yang menangani WO."""
        conn = get_connection(self._db_path)
        try:
            with conn:
                cur = conn.execute(
                    "UPDATE work_orders SET mekanik = ? WHERE id_wo = ?",
                    (mekanik_baru, id_wo),
                )
                return cur.rowcount > 0
        except sqlite3.Error as e:
            raise DatabaseError(f"Gagal mengubah mekanik WO: {e}") from e
        finally:
            conn.close()

    def ubah_harga_layanan(
        self, id_wo: str, nama_layanan: str, harga_baru: int
    ) -> bool:
        """Mengubah harga layanan tertentu pada sebuah WO."""
        conn = get_connection(self._db_path)
        try:
            with conn:
                cur = conn.execute(
                    """
                    UPDATE work_order_layanan
                    SET harga = ?
                    WHERE id_wo = ? AND nama_layanan = ?
                    """,
                    (harga_baru, id_wo, nama_layanan),
                )
                return cur.rowcount > 0
        except sqlite3.IntegrityError as e:
            raise DatabaseError(f"Harga layanan tidak valid: {e}") from e
        except sqlite3.Error as e:
            raise DatabaseError(f"Gagal mengubah harga layanan: {e}") from e
        finally:
            conn.close()

    # ========================================================================
    # DELETE
    # ========================================================================

    def hapus_work_order(self, id_wo: str) -> bool:
        """Menghapus WO (layanan ikut terhapus lewat ON DELETE CASCADE)."""
        conn = get_connection(self._db_path)
        try:
            with conn:
                cur = conn.execute(
                    "DELETE FROM work_orders WHERE id_wo = ?",
                    (id_wo,),
                )
                return cur.rowcount > 0
        except sqlite3.Error as e:
            raise DatabaseError(f"Gagal menghapus Work Order: {e}") from e
        finally:
            conn.close()

    def hapus_layanan(self, id_wo: str, nama_layanan: str) -> bool:
        """Menghapus satu layanan dari sebuah WO."""
        conn = get_connection(self._db_path)
        try:
            with conn:
                cur = conn.execute(
                    """
                    DELETE FROM work_order_layanan
                    WHERE id_wo = ? AND nama_layanan = ?
                    """,
                    (id_wo, nama_layanan),
                )
                return cur.rowcount > 0
        except sqlite3.Error as e:
            raise DatabaseError(f"Gagal menghapus layanan: {e}") from e
        finally:
            conn.close()
