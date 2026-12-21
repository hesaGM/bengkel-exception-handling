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
    """Menjalankan 8 skenario bawaan tanpa mengubah data sesi aktif."""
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
