import json
import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from google import genai
from .models import Product, InfoPage
from .models import Booking
from django.db.models import Q

def ambil_stok_aman(product):
    """Fungsi pembaca stok fisik produk secara aman"""
    try:
        if hasattr(product, 'stok'):
            return int(product.stok)
        elif hasattr(product, 'stock'):
            return int(product.stock)
        elif hasattr(product, 'stok_produk'):
            return int(product.stok_produk)
        return 12
    except:
        return 12

# =============================================================================
# --- HALAMAN CORE DJANGO (STABIL & AMAN) ---
# =============================================================================
def home(request):
    return render(request, 'todo/home.html')

@login_required(login_url='/accounts/login/')
def info(request):
    info_data = InfoPage.objects.first()
    return render(request, 'todo/info.html', {'info': info_data})

@login_required(login_url='/accounts/login/')
def store(request):
    products = Product.objects.all()
    cart = request.session.get('cart', {})
    cart_count = 0
    if isinstance(cart, dict):
        for item in cart.values():
            cart_count += int(item.get('quantity', 0))
            
    context = {
        'products': products,
        'cart_count': cart_count,
    }
    return render(request, 'todo/store.html', context)

@login_required(login_url='/accounts/login/')
def detail_produk(request, *args, **kwargs): 
    slug_val = kwargs.get('slug_produk') or kwargs.get('slug') or list(kwargs.values())[0]
    product = get_object_or_404(Product, slug=slug_val)
    
    product.stok_real = ambil_stok_aman(product)
    
    cart = request.session.get('cart', {})
    cart_count = 0
    if isinstance(cart, dict):
        for item in cart.values():
            cart_count += int(item.get('quantity', 0))
            
    context = {
        'product': product,
        'cart_count': cart_count,
    }
    return render(request, 'todo/detail.html', context)

# =============================================================================
# --- LAYANAN KERANJANG BELANJA ---
# =============================================================================
@login_required(login_url='/accounts/login/')
def tambah_ke_cart(request, produk_id):
    product = get_object_or_404(Product, id=produk_id)
    stok_maksimal = ambil_stok_aman(product)
    cart = request.session.get('cart', {})
    if not isinstance(cart, dict):
        cart = {}
        
    str_id = str(produk_id)
    if str_id in cart:
        current_qty = int(cart[str_id].get('quantity', 1))
        if current_qty < stok_maksimal:
            cart[str_id]['quantity'] = current_qty + 1
        else:
            messages.warning(request, "Mencapai batas maksimal stok tersedia.")
    else:
        cart[str_id] = {
            'id': int(product.id),
            'nama': product.nama,
            'harga': int(product.harga),
            'quantity': 1,
            'image_url': product.image.url if product.image else 'https://images.unsplash.com/photo-1558981806-ec527fa84c39?q=80&w=150'
        }
        
    request.session['cart'] = cart
    request.session.modified = True
    
    referer = request.META.get('HTTP_REFERER', '')
    if 'checkout' in referer:
        return redirect('checkout')
    return redirect('store')

@login_required(login_url='/accounts/login/')
def kurangi_dari_cart(request, produk_id):
    cart = request.session.get('cart', {})
    if not isinstance(cart, dict):
        cart = {}
    str_id = str(produk_id)
    if str_id in cart:
        current_qty = int(cart[str_id]['quantity'])
        if current_qty > 1:
            cart[str_id]['quantity'] = current_qty - 1
        else:
            del cart[str_id]
            
    request.session['cart'] = cart
    request.session.modified = True
    return redirect('checkout')

@login_required(login_url='/accounts/login/')
def sample_dari_cart(request, produk_id):
    return hapus_dari_cart(request, produk_id)

@login_required(login_url='/accounts/login/')
def hapus_dari_cart(request, produk_id):
    cart = request.session.get('cart', {})
    if not isinstance(cart, dict):
        cart = {}
    str_id = str(produk_id)
    if str_id in cart:
        del cart[str_id]
        
    request.session['cart'] = cart
    request.session.modified = True
    return redirect('checkout')

@login_required(login_url='/accounts/login/')
def checkout(request):
    cart_session = request.session.get('cart', {})
    if not isinstance(cart_session, dict):
        cart_session = {}
        
    cart_items = []
    total_harga_produk = 0
    
    for str_id, item in cart_session.items():
        try:
            db_product = Product.objects.get(id=int(str_id))
            stok_real = ambil_stok_aman(db_product)
        except:
            stok_real = 12

        item['stok'] = stok_real
        current_qty = int(item.get('quantity', 1))

        if current_qty > stok_real:
            current_qty = stok_real
        if current_qty < 1:
            current_qty = 1
            
        item['quantity'] = current_qty
        total_item = int(item['harga']) * current_qty
        total_harga_produk += total_item
        
        item['harga_format'] = "{:,}".format(int(item['harga'])).replace(",", ".")
        item['total_item_harga_format'] = "{:,}".format(total_item).replace(",", ".")
        cart_items.append(item)
        
    request.session['cart'] = cart_session
    request.session.modified = True
        
    ongkir = 25000 if cart_items else 0
    total_pembayaran = total_harga_produk + ongkir
    
    context = {
        'cart': cart_items,
        'total_harga_produk_format': "{:,}".format(total_harga_produk).replace(",", "."),
        'ongkir_format': "{:,}".format(ongkir).replace(",", "."),
        'total_pembayaran_format': "{:,}".format(total_pembayaran).replace(",", "."),
    }
    return render(request, 'todo/checkout.html', context)

@login_required(login_url='/accounts/login/')
def booking_view(request):
    if request.method == 'POST':
        nama_motor = request.POST.get('nama_motor')
        jumlah_baut = request.POST.get('jumlah_baut')
        pilihan_warna = request.POST.get('pilihan_warna')
        catatan = request.POST.get('catatan_tambahan')
        
        Booking.objects.create(
            user=request.user,
            nama_kendaraan=nama_motor,
            jenis_layanan=f"Recolor {pilihan_warna} ({jumlah_baut} Baut)",
            keterangan=catatan
        )
        messages.success(request, "Pengajuan booking recolor berhasil dikirim!")
        return redirect('booking_page')
        
    if request.user.is_staff:
        riwayat_booking = Booking.objects.all().order_by('-tanggal_booking')
    else:
        riwayat_booking = Booking.objects.filter(user=request.user).order_by('-tanggal_booking')
    
    return render(request, 'todo/booking.html', {'riwayat_booking': riwayat_booking})


# =============================================================================
# --- FITUR CHATBOT: ENDPOINT API (SINKRONISASI OTOMATIS BERDASARKAN HALAMAN) ---
# =============================================================================
@csrf_exempt
@login_required(login_url='/accounts/login/')
def chatbot_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_message = data.get('message', '')
            
            if not user_message:
                return JsonResponse({'reply': 'Pesan tidak boleh kosong.'}, status=400)

            # Cek darimana request berasal via HTTP Referer header
            referer_url = request.META.get('HTTP_REFERER', '')
            is_booking_page = 'booking' in referer_url.lower()

            daftar_produk = Product.objects.all()
            konteks_produk = "DAFTAR PRODUK DAN STOK YANG TERSEDIA DI RECOLAB.ID:\n"
            for p in daftar_produk:
                stok_sekarang = ambil_stok_aman(p)
                url_produk = f"/product/{p.slug}/" if hasattr(p, 'slug') else "/store/"
                konteks_produk += f"- ID: {p.id}, Nama: {p.nama}, Harga: Rp{p.harga}, Sisa Stok Fisik: {stok_sekarang} pcs, Link: {url_produk}\n"

            antrean_user = Booking.objects.filter(user=request.user).order_by('-tanggal_booking')
            konteks_booking = f"\nSTATUS ANTREAN RECOLOR BAUT MILIK USER ({request.user.username}):\n"
            if antrean_user.exists():
                for b in antrean_user:
                    status_str = b.get_status_pengerjaan_display() if hasattr(b, 'get_status_pengerjaan_display') else getattr(b, 'status_pengerjaan', 'Dalam Antrean')
                    konteks_booking += f"- Kendaraan: {b.nama_kendaraan}, Layanan: {b.jenis_layanan}, Keterangan/Catatan: {b.keterangan}, Status Workshop: {status_str}\n"
            else:
                konteks_booking += "- User ini belum memiliki riwayat pengajuan booking recolor saat ini.\n"

            system_instruction = (
                "Anda adalah RECO-Bot, asisten virtual AI dari RECOLAB.ID.\n"
                "Jawablah pertanyaan pelanggan secara singkat, ramah, dan solutif berdasarkan database di bawah ini.\n"
                "Cetak tebal nama barang dan harga pada teks jawaban Anda.\n\n"
                f"{konteks_produk}"
                f"{konteks_booking}"
            )

            api_key_asli = 'AQ.Ab8RN6LgXLDsVLoFcDDo27glSDJBP9TN2FcNEJ-KhUjv4vk8Ng'
                
            client = genai.Client(api_key=api_key_asli)
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=f"{system_instruction}\n\nPertanyaan Pelanggan: {user_message}"
            )

            products_data = []
            query_bersih = user_message.strip().lower()
            
            kata_kunci_abaikan = [
                'min', 'halo', 'hai', 'bisa', 'kah', 'ada', 'ready', 'gk', 'kh', 
                'tanya', 'produk', 'product', 'nya', 'dong', 'punya', 'buat', 
                'untuk', 'kak', 'bang', 'gan', 'bos', 'yang', 'di', 'jual', 'stok'
            ]
            
            if query_bersih:
                words = query_bersih.replace('?', ' ').replace('!', ' ').replace('.', ' ').split()
                words_filtered = [w for w in words if w not in kata_kunci_abaikan and len(w) > 2]
                
                if words_filtered:
                    query_filter = Q()
                    for word in words_filtered:
                        query_filter |= Q(nama__icontains=word)
                    
                    filtered_products = Product.objects.filter(query_filter)[:3]
                else:
                    filtered_products = Product.objects.none()

                for p in filtered_products:
                    try:
                        harga_angka = int(p.harga)
                        harga_format = "{:,}".format(harga_angka).replace(",", ".")
                    except:
                        harga_angka = 0
                        harga_format = str(p.harga)
                    
                    url_gambar = 'https://images.unsplash.com/photo-1558981806-ec527fa84c39?q=80&w=150'
                    if hasattr(p, 'image') and p.image:
                        url_gambar = p.image.url
                    elif hasattr(p, 'gambar') and p.gambar:
                        url_gambar = p.gambar.url

                    if hasattr(p, 'slug') and p.slug:
                        url_link = f"/product/{p.slug}/"
                    else:
                        url_link = f"/store/" 

                    # Jika diakses dari page booking, bypass data text ke integer murni 
                    # agar engine Javascript boking tidak menghasilkan NaN saat rendering.
                    if is_booking_page:
                        harga_final = harga_angka
                    else:
                        harga_final = f"Rp{harga_format}"

                    products_data.append({
                        'id': p.id,
                        'name': p.nama,
                        'nama': p.nama,
                        'price': harga_final,
                        'harga': harga_final,
                        'image_url': url_gambar,
                        'gambar': url_gambar,
                        'detail_url': url_link,
                        'link': url_link
                    })

            return JsonResponse({
                'reply': response.text,
                'products': products_data
            })

        except Exception as e:
            products_data = []
            try:
                referer_url = request.META.get('HTTP_REFERER', '')
                is_booking_page = 'booking' in referer_url.lower()
                
                query_bersih = user_message.strip().lower()
                words = query_bersih.replace('?', ' ').replace('!', ' ').split()
                words_filtered = [w for w in words if len(w) > 2]
                if words_filtered:
                    q_fil = Q()
                    for wd in words_filtered:
                        q_fil |= Q(nama__icontains=wd)
                    for p in Product.objects.filter(q_fil)[:3]:
                        try:
                            ha = int(p.harga)
                            hf = "{:,}".format(ha).replace(",", ".")
                        except:
                            ha = 0
                            hf = str(p.harga)
                            
                        harga_final = ha if is_booking_page else f"Rp{hf}"
                        ug = p.image.url if (hasattr(p, 'image') and p.image) else 'https://images.unsplash.com/photo-1558981806-ec527fa84c39?q=80&w=150'
                        ul = f"/product/{p.slug}/" if hasattr(p, 'slug') else "/store/"
                        products_data.append({
                            'id': p.id, 'name': p.nama, 'nama': p.nama,
                            'price': harga_final, 'harga': harga_final,
                            'image_url': ug, 'gambar': ug, 'detail_url': ul, 'link': ul
                        })
            except:
                pass

            msg_error = "Berikut beberapa rekomendasi produk dari database kami:" if products_data else f"Maaf, asisten AI sedang mengalami kendala teknis: {str(e)}"
            return JsonResponse({
                'reply': msg_error,
                'products': products_data
            })
            
    return JsonResponse({'reply': 'Metode tidak diizinkan.'}, status=405)


# =============================================================================
# --- ENDPOINT PENCARIAN VISUAL GET (SINKRONISASI KONDISIONAL) ---
# =============================================================================
@login_required(login_url='/accounts/login/')
def api_cari_produk(request):
    query = request.GET.get('q', '').strip().lower()
    products_data = []
    
    referer_url = request.META.get('HTTP_REFERER', '')
    is_booking_page = 'booking' in referer_url.lower()
    
    kata_kunci_abaikan = ['min', 'halo', 'hai', 'bisa', 'kah', 'ada', 'ready', 'gk', 'kh', 'tanya', 'produk', 'product', 'nya', 'dong']

    if query:
        words = query.replace('?', ' ').replace('!', ' ').split()
        words_filtered = [w for w in words if w not in kata_kunci_abaikan and len(w) > 2]
        
        if words_filtered:
            query_filter = Q()
            for word in words_filtered:
                query_filter |= Q(nama__icontains=word)
            
            filtered_products = Product.objects.filter(query_filter)[:3]
        else:
            filtered_products = Product.objects.none()

        for p in filtered_products:
            try:
                ha = int(p.harga)
                hf = "{:,}".format(ha).replace(",", ".")
            except:
                ha = 0
                hf = str(p.harga)
            
            harga_final = ha if is_booking_page else f"Rp{hf}"
            
            url_gambar = 'https://images.unsplash.com/photo-1558981806-ec527fa84c39?q=80&w=150'
            if hasattr(p, 'image') and p.image:
                url_gambar = p.image.url
            elif hasattr(p, 'gambar') and p.gambar:
                url_gambar = p.gambar.url
                
            url_link = f"/product/{p.slug}/" if hasattr(p, 'slug') else f"/store/"
            
            products_data.append({
                'id': p.id,
                'name': p.nama,
                'nama': p.nama,
                'price': harga_final,
                'harga': harga_final,
                'image_url': url_gambar,
                'gambar': url_gambar,
                'detail_url': url_link,
                'link': url_link
            })
            
    return JsonResponse({'products': products_data})