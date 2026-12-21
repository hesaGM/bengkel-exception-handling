from exceptions import BisnisRuleError, DataTidakValidError, LayananError
from models.layanan import Layanan
from models.pelanggan import Pelanggan
from models.work_order import WorkOrder
from repositories.bengkel_repository import BengkelRepository


# ============================================================================
# 4 ATURAN BISNIS:
# 1. Nama pelanggan tidak boleh kosong (Pelanggan.nama setter)
# 2. Harga layanan tidak boleh negatif (Layanan.harga setter)
# 3. Plat nomor harus minimal 4 karakter (Kendaraan.plat_nomor setter)
# 4. Satu mekanik maksimal menangani 3 Work Order aktif (BengkelService)
# ============================================================================


class BengkelService:
    """Layer service: validasi aturan bisnis dan penghubung TUI <-> Repository."""

    MAKS_WO_AKTIF_MEKANIK = 3

    def __init__(self, repository: BengkelRepository):
        self._repo = repository

    # ========================================================================
    # HELPER INTERNAL
    # ========================================================================

    def _cek_batas_mekanik(self, mekanik: str) -> None:
        """Memastikan mekanik belum mencapai batas maksimal WO aktif."""
        jumlah_aktif = self._repo.hitung_wo_aktif_mekanik(mekanik)
        if jumlah_aktif >= self.MAKS_WO_AKTIF_MEKANIK:
            raise BisnisRuleError(
                "Batas WO Mekanik",
                f"Mekanik '{mekanik}' sudah menangani {jumlah_aktif} WO aktif "
                f"(maks {self.MAKS_WO_AKTIF_MEKANIK})",
            )

    # ========================================================================
    # READ
    # ========================================================================

    def ambil_semua_work_order(self) -> list[WorkOrder]:
        return self._repo.ambil_semua_work_order()

    def ambil_work_order(self, id_wo: str) -> WorkOrder:
        wo = self._repo.ambil_work_order_by_id(id_wo.strip())
        if wo is None:
            raise BisnisRuleError(
                "Work Order Tidak Ditemukan",
                f"Work Order dengan ID '{id_wo}' tidak ditemukan",
            )
        return wo

    # ========================================================================
    # CREATE
    # ========================================================================

    def buat_work_order(
        self,
        id_wo: str,
        nama_pelanggan: str,
        is_member: bool,
        kendaraan,
        mekanik: str,
    ) -> WorkOrder:
        # Validasi model (Aturan 1 & 3 + validasi id_wo/mekanik)
        pelanggan = Pelanggan(nama_pelanggan, is_member)
        wo = WorkOrder(id_wo, pelanggan, kendaraan, mekanik)

        # Cek duplikasi ID WO di database
        if self._repo.ambil_work_order_by_id(wo.id_wo) is not None:
            raise BisnisRuleError(
                "ID Work Order Duplikat",
                f"Work Order dengan ID '{wo.id_wo}' sudah ada",
            )

        # Validasi Aturan 4 dari database (hanya WO yang belum 'Selesai')
        self._cek_batas_mekanik(wo.mekanik)

        self._repo.simpan_work_order(wo)
        return wo

    def tambah_layanan(
        self, id_wo: str, nama_layanan: str, harga: int
    ) -> Layanan:
        wo = self.ambil_work_order(id_wo)

        if not isinstance(nama_layanan, str) or not nama_layanan.strip():
            raise LayananError("Nama layanan tidak boleh kosong")

        # Validasi Aturan 2 (harga >= 0) dan duplikasi layanan di WO
        layanan_baru = Layanan(nama_layanan.strip(), harga)
        wo.tambah_layanan(layanan_baru)

        self._repo.tambah_layanan(wo.id_wo, layanan_baru)
        return layanan_baru

    # ========================================================================
    # UPDATE
    # ========================================================================

    def ubah_status_wo(self, id_wo: str, status_baru: str) -> None:
        wo = self.ambil_work_order(id_wo)

        # Jika WO yang sudah 'Selesai' dibuka kembali, pastikan mekanik belum penuh
        status_lama = wo.status
        wo.status = status_baru  # Validasi lewat @status.setter
        if status_lama == "Selesai" and wo.status != "Selesai":
            self._cek_batas_mekanik(wo.mekanik)

        if not self._repo.ubah_status_wo(wo.id_wo, wo.status):
            raise BisnisRuleError(
                "Work Order Tidak Ditemukan",
                f"Work Order dengan ID '{wo.id_wo}' tidak ditemukan",
            )

    def ubah_mekanik_wo(self, id_wo: str, mekanik_baru: str) -> None:
        wo = self.ambil_work_order(id_wo)

        if not isinstance(mekanik_baru, str) or not mekanik_baru.strip():
            raise DataTidakValidError("mekanik", "Nama mekanik tidak boleh kosong")

        mekanik_bersih = mekanik_baru.strip()
        if mekanik_bersih != wo.mekanik and wo.status != "Selesai":
            self._cek_batas_mekanik(mekanik_bersih)

        if not self._repo.ubah_mekanik_wo(wo.id_wo, mekanik_bersih):
            raise BisnisRuleError(
                "Work Order Tidak Ditemukan",
                f"Work Order dengan ID '{wo.id_wo}' tidak ditemukan",
            )

    def ubah_harga_layanan(
        self, id_wo: str, nama_layanan: str, harga_baru: int
    ) -> None:
        wo = self.ambil_work_order(id_wo)

        # Validasi Aturan 2 melalui model Layanan
        layanan_valid = Layanan(nama_layanan, harga_baru)

        if not self._repo.ubah_harga_layanan(
            wo.id_wo, layanan_valid.nama_layanan, layanan_valid.harga
        ):
            raise LayananError(
                f"Layanan '{nama_layanan}' tidak ditemukan pada WO '{wo.id_wo}'"
            )

    # ========================================================================
    # DELETE
    # ========================================================================

    def hapus_work_order(self, id_wo: str) -> None:
        if not self._repo.hapus_work_order(id_wo.strip()):
            raise BisnisRuleError(
                "Work Order Tidak Ditemukan",
                f"Work Order dengan ID '{id_wo}' tidak ditemukan",
            )

    def hapus_layanan(self, id_wo: str, nama_layanan: str) -> None:
        wo = self.ambil_work_order(id_wo)
        if not self._repo.hapus_layanan(wo.id_wo, nama_layanan):
            raise LayananError(
                f"Layanan '{nama_layanan}' tidak ditemukan pada WO '{wo.id_wo}'"
            )
