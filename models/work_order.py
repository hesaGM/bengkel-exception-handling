from exceptions import BisnisRuleError, LayananError
from models.layanan import Layanan

class DiskonMixin:
    """Mixin untuk menghitung diskon member 10%."""
    def hitung_diskon(self, total):
        return int(total * 0.9)
class WorkOrder(DiskonMixin):
    """Kelas Work Order - Menggunakan Multiple Inheritance (Mixin)."""
    total_wo = 0
    _wo_per_mekanik = {}  # Tracker jumlah WO per mekanik

    def __init__(self, id_wo, pelanggan, kendaraan, mekanik):
        # VALIDASI ATURAN BISNIS 4: Mekanik maksimal 3 WO aktif
        jumlah_wo_mekanik = WorkOrder._wo_per_mekanik.get(mekanik, 0)
        if jumlah_wo_mekanik >= 3:
            raise BisnisRuleError(
                "Batas WO Mekanik",
                f"Mekanik '{mekanik}' sudah menangani {jumlah_wo_mekanik} WO (maks 3)"
            )

        self._id_wo = id_wo
        self._mekanik = mekanik
        self._status = "Antre"

        # AGGREGATION: Objek diterima dari luar
        self._pelanggan = pelanggan
        self._kendaraan = kendaraan

        # COMPOSITION: Objek Layanan dibuat DI DALAM constructor
        tarif = self._kendaraan.hitung_tarif_dasar()
        layanan_utama = Layanan("Jasa Servis Dasar", tarif)
        self._daftar_layanan = [layanan_utama]

        # Update tracker
        WorkOrder._wo_per_mekanik[mekanik] = jumlah_wo_mekanik + 1
        WorkOrder.total_wo += 1

    def tambah_layanan(self, layanan_baru):
        """Menambahkan layanan ke Work Order. Raise jika duplikat."""
        for l in self._daftar_layanan:
            if l.nama_layanan == layanan_baru.nama_layanan:
                raise LayananError(
                    f"Layanan '{layanan_baru.nama_layanan}' sudah ada di WO ini"
                )
        self._daftar_layanan.append(layanan_baru)

    def hitung_total(self):
        total = sum(l.get_harga() for l in self._daftar_layanan)
        if self._pelanggan.cek_member():
            total = self.hitung_diskon(total)
        return total

    def __str__(self):
        return f"WO: {self._id_wo} | Status: {self._status} | Mekanik: {self._mekanik}"

    @classmethod
    def reset_tracker(cls):
        """Reset tracker WO per mekanik."""
        cls._wo_per_mekanik = {}
        cls.total_wo = 0
