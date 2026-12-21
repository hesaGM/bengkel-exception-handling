from abc import ABC, abstractmethod
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, IntPrompt, Confirm

import tempfile
from pathlib import Path

from database import init_db
from exceptions import (
    BengkelException,
    BisnisRuleError,
    DataTidakValidError,
    LayananError,
)
from models.kendaraan import Mobil, Motor
from models.layanan import Layanan
from models.pelanggan import Pelanggan
from models.work_order import WorkOrder
from repositories.bengkel_repository import BengkelRepository
from services.bengkel_service import BengkelService

# ============================================================================
# BAGIAN 1: HIERARKI CUSTOM EXCEPTION
# ============================================================================
#
# Hierarki:
#   Exception (bawaan Python)
#       └── BengkelException (base exception kustom)
#               ├── DataTidakValidError
#               ├── BisnisRuleError
#               └── LayananError
# ============================================================================


class BengkelException(Exception):
    """
    BASE EXCEPTION untuk seluruh sistem bengkel.
    Semua exception kustom mewarisi dari kelas ini.
    """
    def __init__(self, pesan="Terjadi kesalahan pada sistem bengkel"):
        self.pesan = pesan
        super().__init__(self.pesan)


class DataTidakValidError(BengkelException):
    """Exception untuk DATA INPUT yang tidak valid."""
    def __init__(self, field_name, pesan):
        self.field_name = field_name
        super().__init__(f"[Data Tidak Valid] {field_name}: {pesan}")


class BisnisRuleError(BengkelException):
    """Exception untuk PELANGGARAN ATURAN BISNIS."""
    def __init__(self, rule, pesan):
        self.rule = rule
        super().__init__(f"[Aturan Bisnis Dilanggar] {rule}: {pesan}")


class LayananError(BengkelException):
    """Exception untuk kesalahan terkait LAYANAN."""
    def __init__(self, pesan):
        super().__init__(f"[Error Layanan] {pesan}")


# ============================================================================
# BAGIAN 2: ATURAN BISNIS YANG DIIDENTIFIKASI
# ============================================================================
# 4 Aturan bisnis yang dapat dilanggar:
#
# ATURAN 1: Nama pelanggan tidak boleh kosong
# ATURAN 2: Harga layanan tidak boleh negatif
# ATURAN 3: Plat nomor harus minimal 4 karakter
# ATURAN 4: Satu mekanik maksimal menangani 3 Work Order aktif
# ============================================================================


# ============================================================================
# BAGIAN 3: KELAS-KELAS DOMAIN (DENGAN EXCEPTION HANDLING DI SETTER)
# ============================================================================

class DiskonMixin:
    """Mixin untuk menghitung diskon member 10%."""
    def hitung_diskon(self, total):
        return int(total * 0.9)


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


class Kendaraan(ABC):
    """
    Kelas dasar (Abstract Base Class) untuk semua jenis kendaraan.
    """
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
                "Plat nomor harus minimal 4 karakter (contoh: DK 1234 AB)"
            )
        self._plat_nomor = nilai
    def info_kendaraan(self):
        return f"{self._merk} ({self._plat_nomor})"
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

    # --- TAMBAHAN @property ---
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

    @property
    def status(self):
        return self._status

    @property
    def daftar_layanan(self):
        return self._daftar_layanan
    # --------------------------

    def tambah_layanan(self, layanan_baru):
        """Menambahkan layanan ke Work Order. Raise jika duplikat."""
        for l in self._daftar_layanan:
            if l.nama_layanan == layanan_baru.nama_layanan:
                raise LayananError(
                    f"Layanan '{layanan_baru.nama_layanan}' sudah ada di WO ini"
                )
        self._daftar_layanan.append(layanan_baru)

    def hitung_total(self):
        total = sum(l.harga for l in self._daftar_layanan)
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


# ============================================================================
# BAGIAN 4: tui
# ============================================================================
console = Console()

MENU = """[bold]1[/] Lihat daftar Work Order
[bold]2[/] Buat Work Order baru
[bold]3[/] Tambah layanan ke Work Order
[bold]4[/] Ubah Work Order / layanan
[bold]5[/] Hapus Work Order / layanan
[bold]6[/] Bandingkan dua kendaraan
[bold]7[/] Jalankan demo 8 skenario
[bold]0[/] Keluar"""


def tabel_work_order(daftar_wo):
    """Membuat tabel rich untuk daftar Work Order."""
    tabel = Table(title="Daftar Work Order", header_style="bold cyan")
    tabel.add_column("ID WO", style="bold")
    tabel.add_column("Pelanggan")
    tabel.add_column("Kendaraan")
    tabel.add_column("Mekanik")
    tabel.add_column("Layanan")
    tabel.add_column("Total", justify="right")
    tabel.add_column("Status")

    for wo in daftar_wo:
        status_member = " (Member)" if wo.pelanggan.cek_member() else ""
        daftar_layanan = ", ".join(
            f"{l.nama_layanan} (Rp {l.harga:,})" for l in wo.daftar_layanan
        )
        tabel.add_row(
            wo.id_wo,
            f"{wo.pelanggan.nama}{status_member}",
            wo.kendaraan.info_kendaraan(),
            wo.mekanik,
            daftar_layanan,
            f"Rp {wo.hitung_total():,}",
            wo.status,
        )
    return tabel


def pesan_error(teks):
    """Menampilkan pesan error dalam panel merah."""
    console.print(Panel(teks, title="Gagal", border_style="red"))


def jalankan_demo_skenario():
    """Menjalankan 8 skenario bawaan tanpa mengubah tracker sesi aktif."""
    simpan_tracker = dict(WorkOrder._wo_per_mekanik)
    simpan_total = WorkOrder.total_wo
    WorkOrder.reset_tracker()
    try:
        print("=" * 55)
        print("  SISTEM MANAJEMEN BENGKEL - EXCEPTION HANDLING")
        print("=" * 55)
    
        # --- SKENARIO 1: Alur Normal (Sukses) ---
        print("\n--- Skenario 1: Alur Normal (Data Valid) ---")
    
        try:
            pelanggan1 = Pelanggan("Budi", True)
            motor1 = Motor("DK 1234 AB", "Honda", "Bebek")
            wo1 = WorkOrder("WO-001", pelanggan1, motor1, "Andi")
            layanan_tambahan = Layanan("Ganti Kampas", 30000)
            wo1.tambah_layanan(layanan_tambahan)
    
        except BengkelException as e:
            print(f"  Error: {e}")
    
        else:
            print(f"  {wo1}")
            print(f"  Pelanggan : {pelanggan1.nama} (Member)")
            print(f"  Kendaraan : {motor1.info_kendaraan()}")
            print(f"  Total     : Rp {wo1.hitung_total():,}")
    
        finally:
            print("  [finally] Skenario 1 selesai.")
    
        # --- SKENARIO 2: Nama Pelanggan Kosong ---
        print("\n--- Skenario 2: Nama Pelanggan Kosong ---")
    
        try:
            pelanggan_error = Pelanggan("", False)
    
        except DataTidakValidError as e:
            print(f"  Error: {e}")
    
        finally:
            print("  [finally] Skenario 2 selesai.")
    
        # --- SKENARIO 3: Harga Layanan Negatif ---
        print("\n--- Skenario 3: Harga Layanan Negatif ---")
    
        try:
            layanan_error = Layanan("Ganti Oli", -5000)
    
        except LayananError as e:
            print(f"  Error: {e}")
    
        finally:
            print("  [finally] Skenario 3 selesai.")
    
        # --- SKENARIO 4: Plat Nomor Tidak Valid ---
        print("\n--- Skenario 4: Plat Nomor Tidak Valid ---")
    
        try:
            motor_error = Motor("AB", "Suzuki", "Sport")
    
        except DataTidakValidError as e:
            print(f"  Error: {e}")
    
        finally:
            print("  [finally] Skenario 4 selesai.")
    
       # --- SKENARIO 5: Mekanik Melebihi Batas 3 WO ---
        print("\n--- Skenario 5: Mekanik Melebihi Batas 3 WO ---")

        try:
            with tempfile.TemporaryDirectory() as tmp_dir:
                db_uji = str(Path(tmp_dir) / "demo.db")
                init_db(db_uji)
                service_uji = BengkelService(BengkelRepository(db_uji))
                m = Motor("DK 5555 XX", "Yamaha", "Matic")

                service_uji.buat_work_order("WO-A", "Customer", False, m, "Dewa")
                service_uji.buat_work_order("WO-B", "Customer", False, m, "Dewa")
                service_uji.buat_work_order("WO-C", "Customer", False, m, "Dewa")
                print("  WO-A, WO-B, WO-C berhasil dibuat untuk mekanik Dewa")

                # WO ke-4 -> melebihi batas
                service_uji.buat_work_order("WO-D", "Customer", False, m, "Dewa")

        except BisnisRuleError as e:
            print(f"  Error: {e}")

        finally:
            print("  [finally] Skenario 5 selesai.")
    
        # --- SKENARIO 6: Layanan Duplikat ---
        print("\n--- Skenario 6: Layanan Duplikat ---")
    
        try:
            pelanggan2 = Pelanggan("Sari", False)
            mobil1 = Mobil("DK 9999 CD", "Toyota", "SUV")
            wo2 = WorkOrder("WO-002", pelanggan2, mobil1, "Rio")
    
            wo2.tambah_layanan(Layanan("Ganti Oli", 50000))
            print("  Layanan 'Ganti Oli' berhasil ditambahkan")
    
            # Tambah layanan duplikat
            wo2.tambah_layanan(Layanan("Ganti Oli", 50000))
    
        except LayananError as e:
            print(f"  Error: {e}")
    
        else:
            print("  Semua layanan berhasil ditambahkan")
    
        finally:
            print("  [finally] Skenario 6 selesai.")
    
        # --- SKENARIO 7: Tangkap Semua dengan Base Exception ---
        print("\n--- Skenario 7: Tangkap dengan Base Exception ---")
    
        try:
            pelanggan_x = Pelanggan(123, True)  # Nama bukan string
    
        except BengkelException as e:
            print(f"  Error: {e}")
            print(f"  Tipe : {type(e).__name__}")
    
        finally:
            print("  [finally] Skenario 7 selesai.")
    
        # --- SKENARIO 8: Perbandingan Kendaraan ---
        print("\n--- Skenario 8: Perbandingan Kendaraan (__eq__) ---")
    
        try:
            motor_a = Motor("DK 1234 AB", "Honda", "Bebek")
            motor_b = Motor("DK 1234 AB", "Yamaha", "Matic")
            motor_c = Motor("DK 5678 CD", "Suzuki", "Sport")
    
        except DataTidakValidError as e:
            print(f"  Error: {e}")
    
        else:
            print(f"  motor_a == motor_b? {motor_a == motor_b}")   # True
            print(f"  motor_a == motor_c? {motor_a == motor_c}")   # False
    
        finally:
            print("  [finally] Skenario 8 selesai.")
    
        print("\n" + "=" * 55)
        print("  Semua skenario selesai.")
        print("=" * 55)
    finally:
            WorkOrder._wo_per_mekanik = simpan_tracker
            WorkOrder.total_wo = simpan_total
def main():
    init_db()
    service = BengkelService(BengkelRepository())

    try:
        while True:
            console.print(Panel(MENU, title="Sistem Manajemen Bengkel", border_style="cyan"))
            pilihan = Prompt.ask("Pilih menu", choices=["1", "2", "3", "4", "5", "6", "7", "0"])

            try:
                if pilihan == "1":
                    daftar_wo = service.ambil_semua_work_order()
                    if not daftar_wo:
                        console.print("[yellow]Belum ada Work Order.[/]")
                    else:
                        console.print(tabel_work_order(daftar_wo))

                elif pilihan == "2":
                    id_wo = Prompt.ask("ID Work Order")
                    nama_pelanggan = Prompt.ask("Nama pelanggan")
                    is_member = Confirm.ask("Apakah member?", default=False)

                    jenis = Prompt.ask("Jenis kendaraan", choices=["motor", "mobil"], default="motor")
                    plat_nomor = Prompt.ask("Plat nomor")
                    merk = Prompt.ask("Merk kendaraan")

                    if jenis == "motor":
                        jenis_motor = Prompt.ask("Jenis motor")
                        kendaraan = Motor(plat_nomor, merk, jenis_motor)
                    else:
                        tipe_mobil = Prompt.ask("Tipe mobil")
                        kendaraan = Mobil(plat_nomor, merk, tipe_mobil)

                    mekanik = Prompt.ask("Nama mekanik")
                    service.buat_work_order(id_wo, nama_pelanggan, is_member, kendaraan, mekanik)
                    console.print(f"[green]Work Order {id_wo} berhasil dibuat.[/]")

                elif pilihan == "3":
                    daftar_wo = service.ambil_semua_work_order()
                    if not daftar_wo:
                        console.print("[yellow]Belum ada Work Order.[/]")
                    else:
                        daftar_id = [w.id_wo for w in daftar_wo]
                        id_pilih = Prompt.ask("ID Work Order", choices=daftar_id)

                        nama_layanan = Prompt.ask("Nama layanan")
                        harga = IntPrompt.ask("Harga layanan")
                        service.tambah_layanan(id_pilih, nama_layanan, harga)
                        console.print(f"[green]Layanan '{nama_layanan}' berhasil ditambahkan.[/]")

                elif pilihan == "4":
                    daftar_wo = service.ambil_semua_work_order()
                    if not daftar_wo:
                        console.print("[yellow]Belum ada Work Order.[/]")
                    else:
                        id_pilih = Prompt.ask("ID Work Order", choices=[w.id_wo for w in daftar_wo])
                        wo_target = service.ambil_work_order(id_pilih)
                        aksi = Prompt.ask(
                            "Yang diubah",
                            choices=["status", "mekanik", "harga_layanan"],
                        )
                        if aksi == "status":
                            status_baru = Prompt.ask("Status baru", choices=list(WorkOrder.STATUS_VALID))
                            service.ubah_status_wo(id_pilih, status_baru)
                        elif aksi == "mekanik":
                            mekanik_baru = Prompt.ask("Nama mekanik baru")
                            service.ubah_mekanik_wo(id_pilih, mekanik_baru)
                        else:
                            nama_layanan = Prompt.ask(
                                "Nama layanan",
                                choices=[l.nama_layanan for l in wo_target.daftar_layanan],
                            )
                            harga_baru = IntPrompt.ask("Harga baru")
                            service.ubah_harga_layanan(id_pilih, nama_layanan, harga_baru)
                        console.print("[green]Data berhasil diperbarui.[/]")

                elif pilihan == "5":
                    daftar_wo = service.ambil_semua_work_order()
                    if not daftar_wo:
                        console.print("[yellow]Belum ada Work Order.[/]")
                    else:
                        id_pilih = Prompt.ask("ID Work Order", choices=[w.id_wo for w in daftar_wo])
                        aksi = Prompt.ask("Yang dihapus", choices=["work_order", "layanan"])
                        if aksi == "work_order":
                            if Confirm.ask(f"Yakin hapus WO '{id_pilih}'?", default=False):
                                service.hapus_work_order(id_pilih)
                                console.print(f"[green]Work Order '{id_pilih}' berhasil dihapus.[/]")
                        else:
                            wo_target = service.ambil_work_order(id_pilih)
                            if not wo_target.daftar_layanan:
                                console.print("[yellow]Tidak ada layanan pada WO ini.[/]")
                            else:
                                nama_layanan = Prompt.ask(
                                    "Nama layanan",
                                    choices=[l.nama_layanan for l in wo_target.daftar_layanan],
                                )
                                if Confirm.ask(f"Yakin hapus layanan '{nama_layanan}'?", default=False):
                                    service.hapus_layanan(id_pilih, nama_layanan)
                                    console.print(f"[green]Layanan '{nama_layanan}' berhasil dihapus.[/]")

                elif pilihan == "6":
                    jenis1 = Prompt.ask("Jenis kendaraan 1", choices=["motor", "mobil"], default="motor")
                    plat1 = Prompt.ask("Plat nomor kendaraan 1")
                    merk1 = Prompt.ask("Merk kendaraan 1")
                    k1 = Motor(plat1, merk1, "-") if jenis1 == "motor" else Mobil(plat1, merk1, "-")

                    jenis2 = Prompt.ask("Jenis kendaraan 2", choices=["motor", "mobil"], default="motor")
                    plat2 = Prompt.ask("Plat nomor kendaraan 2")
                    merk2 = Prompt.ask("Merk kendaraan 2")
                    k2 = Motor(plat2, merk2, "-") if jenis2 == "motor" else Mobil(plat2, merk2, "-")

                    sama = k1 == k2
                    hasil = "[green]Sama (True)[/]" if sama else "[yellow]Berbeda (False)[/]"
                    console.print(f"{k1.info_kendaraan()} == {k2.info_kendaraan()} -> {hasil}")

                elif pilihan == "7":
                    jalankan_demo_skenario()

                else:
                    break

            except BengkelException as e:
                pesan_error(str(e))

    except (KeyboardInterrupt, EOFError):
        console.print("\n[yellow]Aplikasi dihentikan.[/]")
    finally:
        console.print("Sampai jumpa!")

if __name__ == "__main__":
    main()
