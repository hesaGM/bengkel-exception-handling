from exceptions import DataTidakValidError

class Pelanggan:
    """Kelas untuk merepresentasikan pelanggan bengkel."""
    def __init__(self, nama, is_member):
        self.nama = nama          # Memanggil setter
        self._is_member = is_member

    @property
    def nama(self):
        return self._nama

    @nama.setter
    def nama(self, nilai):
        # VALIDASI: Tipe data harus string
        if not isinstance(nilai, str):
            raise DataTidakValidError("nama", "Nama harus berupa teks (string)")
        # VALIDASI: Tidak boleh kosong (ATURAN BISNIS 1)
        if not nilai.strip():
            raise DataTidakValidError("nama", "Nama pelanggan tidak boleh kosong")
        self._nama = nilai

    def cek_member(self):
        return self._is_member
