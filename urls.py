from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'), 
    path('index/', views.home, name='index'), 
    path('store/', views.store, name='store'),
    path('info/', views.info, name='info'),
    
    # Menghubungkan URL ke fungsi views yang menggunakan variabel slug_produk
    path('product/<slug:slug_produk>/', views.detail_produk, name='detail_produk'),
    
    path('cart/add/<int:produk_id>/', views.tambah_ke_cart, name='tambah_ke_cart'), 
    path('cart/reduce/<int:produk_id>/', views.kurangi_dari_cart, name='kurangi_dari_cart'), 
    path('cart/delete/<int:produk_id>/', views.hapus_dari_cart, name='hapus_dari_cart'), 
    path('checkout/', views.checkout, name='checkout'), 
    
    # --- ROUTE BARU: HALAMAN BOOKING RECOLOR BAUT TITANIUM ---
    path('booking/', views.booking_view, name='booking_page'),

    # =========================================================================
    # --- UPDATE DISINI: ROUTE ENDPOINT API CHATBOT GEMINI UNTUK APP TODO ---
    # =========================================================================
    path('api/chatbot/', views.chatbot_api, name='chatbot_api'),
    # =========================================================================
    path('api/cari-produk/', views.api_cari_produk, name='api_cari_produk'),
]