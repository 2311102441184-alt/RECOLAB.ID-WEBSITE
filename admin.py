from django.contrib import admin
from .models import Product, ProductImage, InfoPage, Booking  # <-- Menambahkan Booking di sini

# 1. Mengatur agar foto tambahan tampil menyatu di halaman produk
class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 3  # Django akan otomatis membuka 3 slot kosong untuk upload foto baru

# 2. Mengatur tampilan halaman edit Product
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    inlines = [ProductImageInline]  # <-- Ini yang memasukkan form foto tambahan ke bawah
    list_display = ('nama', 'harga', 'stok')


# 3. MENDAFTARKAN MODEL INFO PAGE BARU AGAR MUNCUL DI ADMIN
admin.site.register(InfoPage)


# --- 4. REGISTRASI MODEL BOOKING BARU AGAR TEMBUS KE PANEL ADMIN ---
@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    # UPDATE: Menambahkan 'status' ke dalam daftar kolom agar terlihat di tabel admin
    list_display = ('user', 'nama_kendaraan', 'jenis_layanan', 'tanggal_booking', 'status', 'keterangan')
    
    # FITUR BARU: Membuat kolom status bisa langsung diklik dan diubah dari halaman list utama admin
    list_editable = ('status',)
    
    # Fitur pencarian cepat (Bisa ketik nama user atau nama motor di kolom search admin)
    search_fields = ('user__username', 'nama_kendaraan', 'jenis_layanan')
    
    # UPDATE: Menambahkan filter praktis di bilah kanan berdasarkan 'status' pengerjaan dan tanggal
    list_filter = ('status', 'tanggal_booking')
    
    # Mengurutkan otomatis antrean dari yang paling terbaru masuk ke database
    ordering = ('-tanggal_booking',)