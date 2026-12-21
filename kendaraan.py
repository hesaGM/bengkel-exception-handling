from abc import ABC, abstractmethod
from exceptions import DataTidakValidError

    def __eq__(self, other):
        if isinstance(other, Kendaraan):
            return self._plat_nomor == other._plat_nomor
        return False
    @abstractmethod
    def hitung_tarif_dasar(self):
        """
        Method abstrak yang WAJIB di-override oleh subclass (Motor, Mobil).
        """
        raise NotImplementedError("Subclass Kendaraan wajib mengimplementasikan method hitung_tarif_dasar()")
class Motor(Kendaraan):
    """Kelas Motor (turunan dari Kendaraan)."""
    def __init__(self, plat_nomor, merk, jenis_motor):
        super().__init__(plat_nomor, merk)
        self._jenis_motor = jenis_motor
    def hitung_tarif_dasar(self):
        return 50000
class Mobil(Kendaraan):
    """Kelas Mobil (turunan dari Kendaraan)."""
    def __init__(self, plat_nomor, merk, tipe_mobil):
        super().__init__(plat_nomor, merk)
        self._tipe_mobil = tipe_mobil
    def hitung_tarif_dasar(self):
        return 100000
