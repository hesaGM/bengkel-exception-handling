from exceptions import DataTidakValidError, LayananError
from models.layanan import Layanan

class DiskonMixin:
    """Mixin untuk menghitung diskon member 10%."""
    def hitung_diskon(self, total):
        return int(total * 0.9)
class WorkOrder(DiskonMixin):
    """Kelas Work Order - Single Inheritance dari DiskonMixin."""
    STATUS_VALID = ("Antre", "Dikerjakan", "Selesai")
    def __init__(
        self,
        id_wo,
        pelanggan,
        kendaraan,
        mekanik,
        status="Antre",
        daftar_layanan=None,
    ):
        if not isinstance(id_wo, str) or not id_wo.strip():
            raise DataTidakValidError("id_wo", "ID Work Order tidak boleh kosong")
        self._id_wo = id_wo.strip()
        self.mekanik = mekanik      # Memanggil setter (validasi)
        self.status = status        # Memanggil setter (validasi)
        # AGGREGATION: Objek diterima dari luar
        self._pelanggan = pelanggan
        self._kendaraan = kendaraan
        # COMPOSITION: Jika WO baru (daftar_layanan is None), otomatis buat layanan dasar.
        # Jika dimuat dari database, langsung pakai daftar dari DB agar tidak dobel.
        if daftar_layanan is None:
            tarif = self._kendaraan.hitung_tarif_dasar()
            self._daftar_layanan = [Layanan("Jasa Servis Dasar", tarif)]
        else:
            self._daftar_layanan = list(daftar_layanan)
    @property
    def id_wo(self):
        return self._id_wo
    @property
    def pelanggan(self):
        return self._pelanggan
    @property
    def kendaraan(self):
        return self._kendaraan
    @property
    def mekanik(self):
        return self._mekanik
    @mekanik.setter
    def mekanik(self, nilai):
        if not isinstance(nilai, str) or not nilai.strip():
            raise DataTidakValidError("mekanik", "Nama mekanik tidak boleh kosong")
        self._mekanik = nilai.strip()
    @property
    def status(self):
        return self._status
    @status.setter
    def status(self, nilai):
        if nilai not in self.STATUS_VALID:
            raise DataTidakValidError(
                "status",
                f"Status harus salah satu dari {', '.join(self.STATUS_VALID)}",
            )
        self._status = nilai
    @property
    def daftar_layanan(self):
        # Mengembalikan tuple agar list internal tidak bisa dimodifikasi langsung dari luar
        return tuple(self._daftar_layanan)
    def tambah_layanan(self, layanan_baru):
        """Menambahkan layanan ke Work Order. Raise jika duplikat."""
        for layanan in self._daftar_layanan:
            if layanan.nama_layanan == layanan_baru.nama_layanan:
                raise LayananError(
                    f"Layanan '{layanan_baru.nama_layanan}' sudah ada di WO ini"
                )
        self._daftar_layanan.append(layanan_baru)
    def hitung_total(self):
        total = sum(layanan.harga for layanan in self._daftar_layanan)
        if self._pelanggan.cek_member():
            total = self.hitung_diskon(total)
        return total
    def __str__(self):
        return f"WO: {self._id_wo} | Status: {self._status} | Mekanik: {self._mekanik}"
