from exceptions import LayananError

class Layanan:
    """Kelas untuk merepresentasikan layanan bengkel."""
    def __init__(self, nama_layanan, harga):
        self._nama_layanan = nama_layanan
        self.harga = harga  # Memanggil setter

    @property
    def nama_layanan(self):
        return self._nama_layanan

    @property
    def harga(self):
        return self._harga

    @harga.setter
    def harga(self, nilai):
        # VALIDASI: Harga tidak boleh negatif (ATURAN BISNIS 2)
        if not Layanan.validasi_harga(nilai):
            raise LayananError(f"Harga '{self._nama_layanan}' tidak boleh negatif (diterima: {nilai})")
        self._harga = nilai

    def get_harga(self):
        return self._harga

    @staticmethod
    def validasi_harga(harga):
        """Static method: mengecek apakah harga valid (>= 0)."""
        return isinstance(harga, (int, float)) and harga >= 0
