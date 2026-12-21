from abc import ABC, abstractmethod
from exceptions import DataTidakValidError

class Kendaraan(ABC):
    """Kelas dasar (Abstract Base Class) untuk semua jenis kendaraan."""

    def __init__(self, plat_nomor, merk):
        self.plat_nomor = plat_nomor
        self._merk = merk

    @property
    def plat_nomor(self):
        return self._plat_nomor

    @plat_nomor.setter
    def plat_nomor(self, nilai):
        if not isinstance(nilai, str) or len(nilai.strip()) < 4:
            raise DataTidakValidError(
                "plat_nomor",
                "Plat nomor harus minimal 4 karakter (contoh: DK 1234 AB)",
            )
        self._plat_nomor = nilai.strip()

    @property
    def merk(self):
        return self._merk

    def info_kendaraan(self):
        return f"{self._merk} ({self._plat_nomor})"

    def __eq__(self, other):
        if isinstance(other, Kendaraan):
            return self._plat_nomor == other._plat_nomor
        return False

    @abstractmethod
    def hitung_tarif_dasar(self):
        """Method abstrak yang wajib di-override oleh subclass (Motor, Mobil)."""
        pass


class Motor(Kendaraan):
    """Kelas Motor (turunan dari Kendaraan)."""

    def __init__(self, plat_nomor, merk, jenis_motor):
        super().__init__(plat_nomor, merk)
        self._jenis_motor = jenis_motor

    @property
    def jenis_motor(self):
        return self._jenis_motor

    def info_kendaraan(self):
        return f"Motor {self._jenis_motor} - {super().info_kendaraan()}"

    def hitung_tarif_dasar(self):
        return 50000


class Mobil(Kendaraan):
    """Kelas Mobil (turunan dari Kendaraan)."""

    def __init__(self, plat_nomor, merk, tipe_mobil):
        super().__init__(plat_nomor, merk)
        self._tipe_mobil = tipe_mobil

    @property
    def tipe_mobil(self):
        return self._tipe_mobil

    def info_kendaraan(self):
        return f"Mobil {self._tipe_mobil} - {super().info_kendaraan()}"

    def hitung_tarif_dasar(self):
        return 100000
