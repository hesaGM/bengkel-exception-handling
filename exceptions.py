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

class DatabaseError(BengkelException):
    """Exception untuk kesalahan koneksi atau query database."""
    def __init__(self, pesan):
        super().__init__(f"[Error Database] {pesan}")
