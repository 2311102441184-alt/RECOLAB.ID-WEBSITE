from django.db import models
from django.utils.text import slugify
from django.contrib.auth.models import User  # Diperlukan untuk relasi user di model Booking

class Product(models.Model):
    nama = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True, null=True)
    harga = models.IntegerField()
    kategori = models.CharField(max_length=100, blank=True, null=True) 
    image = models.ImageField(upload_to='products/', blank=True, null=True) 
    stok = models.IntegerField(default=12) # Menggunakan default 12 sesuai tampilan toko lo

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nama)
        super().save(*args, **kwargs)

    # Properti tambahan agar Rp 25.000 otomatis terformat di HTML via {{ product.harga_format }}
    @property
    def harga_format(self):
        return f"{self.harga:,}".replace(",", ".")

    def __str__(self):
        return self.nama


# --- TABEL UNTUK MENAMPUNG BANYAK FOTO TAMBAHAN ---
class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/gallery/')

    def __str__(self):
        return f"Foto Tambahan - {self.product.nama}"


# --- MODEL BARU: UNTUK HALAMAN INFO (UPLOAD VIA SUPERUSER) ---
class InfoPage(models.Model):
    title = models.CharField(max_length=200, default="APA ITU RECOLAB.ID ?")
    description = models.TextField(help_text="Deskripsi umum Recolab (Card Kiri)")
    
    # Upload gambar Before & After (Card Kiri)
    image_before = models.ImageField(upload_to='info_images/', blank=True, null=True)
    image_after = models.ImageField(upload_to='info_images/', blank=True, null=True)
    
    # Upload gambar & teks Alur Proses (Card Kanan)
    proses_1_image = models.ImageField(upload_to='info_images/', blank=True, null=True)
    proses_1_text = models.TextField()
    
    proses_2_image = models.ImageField(upload_to='info_images/', blank=True, null=True)
    proses_2_text = models.TextField()
    
    proses_3_image = models.ImageField(upload_to='info_images/', blank=True, null=True)
    proses_3_text = models.TextField()

    def __str__(self):
        return self.title


# --- UPDATE MODEL BARU: UNTUK MENAMPUNG DATA BOOKING RECOLOR + PILIHAN STATUS ---
class Booking(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Dalam Antrean'),
        ('PROSES', 'Sedang Diproses'),
        ('SELESAI', 'Selesai'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    nama_kendaraan = models.CharField(max_length=100, blank=True, null=True)
    jenis_layanan = models.CharField(max_length=100, default="Recolor Titanium")
    tanggal_booking = models.DateTimeField(auto_now_add=True)
    keterangan = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')  # <-- Fitur Status Baru

    def __str__(self):
        return f"Booking {self.user.username} - {self.jenis_layanan} [{self.get_status_display()}]"