import streamlit as st
from PIL import Image
from pypdf import PdfWriter, PdfReader
import io
import uuid 
import base64 
from streamlit_sortables import sort_items 

# --- KONFIGURASI HALAMAN ---
st.set_page_config(page_title="PDF Master Tool", page_icon="📑", layout="wide")

# --- 1. INISIALISASI SESSION STATE ---
# Tempat penyimpanan sementara file yang diupload
if 'file_queue' not in st.session_state:
    st.session_state['file_queue'] = [] 

if 'uploader_key' not in st.session_state:
    st.session_state['uploader_key'] = 0

# --- 2. FUNGSI UTILITY (PEMROSESAN & PREVIEW) ---

def process_image_to_a4(image_file, quality_mode, rotation_angle):
    """
    Mengubah gambar ke PDF A4 dengan pengaturan Kualitas & Rotasi.
    """
    A4_WIDTH, A4_HEIGHT = 1240, 1754 # Ukuran standar A4 (150 DPI)
    
    # Buka Gambar
    img = Image.open(image_file)
    
    # 1. Rotasi Manual (User Request)
    if rotation_angle != 0:
        img = img.rotate(-rotation_angle, expand=True) 

    # 2. Auto Rotate (Agar selalu Portrait/Tegak)
    if img.width > img.height:
        img = img.rotate(-90, expand=True)

    # 3. Convert ke RGB (Jika ada transparansi)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    # 4. Atur Kompresi/Kualitas
    if quality_mode == "Low":
        scale_factor = 0.6
    elif quality_mode == "Medium":
        scale_factor = 0.8
    else: 
        scale_factor = 1.0

    target_w_scaled = int(A4_WIDTH * scale_factor)
    target_h_scaled = int(A4_HEIGHT * scale_factor)

    # 5. Resize Proposional
    img_ratio = img.width / img.height
    canvas_ratio = A4_WIDTH / A4_HEIGHT

    if img_ratio > canvas_ratio:
        new_width = target_w_scaled
        new_height = int(target_w_scaled / img_ratio)
    else:
        new_height = target_h_scaled
        new_width = int(target_h_scaled * img_ratio)

    img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

    # 6. Tempel ke Kanvas Putih
    a4_canvas = Image.new("RGB", (target_w_scaled, target_h_scaled), (255, 255, 255))
    x_offset = (target_w_scaled - new_width) // 2
    y_offset = (target_h_scaled - new_height) // 2
    a4_canvas.paste(img_resized, (x_offset, y_offset))
    
    # Simpan ke Memory sebagai PDF
    img_byte_arr = io.BytesIO()
    a4_canvas.save(img_byte_arr, format='PDF', resolution=100.0) 
    img_byte_arr.seek(0)
    
    return img_byte_arr

def split_pdf_pages(pdf_file):
    """Memecah PDF menjadi halaman-halaman terpisah (untuk diedit)."""
    reader = PdfReader(pdf_file)
    extracted_files = []
    
    for i, page in enumerate(reader.pages):
        writer = PdfWriter()
        writer.add_page(page)
        
        page_bytes = io.BytesIO()
        writer.write(page_bytes)
        page_bytes.seek(0)
        
        # Bungkus data halaman dengan ID unik
        file_data = {
            "id": str(uuid.uuid4()), 
            "name": f"{pdf_file.name} (Hal {i+1})",
            "type": "application/pdf",
            "data": page_bytes,
            "rotation": 0 
        }
        extracted_files.append(file_data)
        
    return extracted_files

def create_image_data(image_file):
    """Membungkus gambar upload menjadi format standar aplikasi."""
    return {
        "id": str(uuid.uuid4()),
        "name": image_file.name,
        "type": image_file.type,
        "data": image_file,
        "rotation": 0
    }

def preview_pdf(file_bytes):
    """Menampilkan preview PDF menggunakan Iframe HTML."""
    base64_pdf = base64.b64encode(file_bytes.getvalue()).decode('utf-8')
    # Tampilkan PDF dalam kotak iframe
    pdf_display = f'<iframe src="data:application/pdf;base64,{base64_pdf}" width="100%" height="500" type="application/pdf"></iframe>'
    st.markdown(pdf_display, unsafe_allow_html=True)

# --- 3. LOGIKA INPUT FILE ---
def add_files_to_queue():
    """Dipanggil otomatis saat user memilih file."""
    if st.session_state.uploaded_temp:
        for file in st.session_state.uploaded_temp:
            
            # Cek apakah mode Pecah PDF aktif?
            if file.type == "application/pdf" and st.session_state.get('split_mode', True):
                pages = split_pdf_pages(file)
                st.session_state['file_queue'].extend(pages)
            
            # Jika PDF tapi tidak dipecah
            elif file.type == "application/pdf":
                data = {
                    "id": str(uuid.uuid4()), "name": file.name, 
                    "type": "application/pdf", "data": file, "rotation": 0
                }
                st.session_state['file_queue'].append(data)
            
            # Jika Gambar
            else:
                data = create_image_data(file)
                st.session_state['file_queue'].append(data)
        
        # Reset Uploader agar bersih kembali
        st.session_state['uploader_key'] += 1

# --- 4. UI SIDEBAR (PENGATURAN) ---
with st.sidebar:
    st.header("⚙️ Pengaturan Output")
    
    # Input Nama File
    output_filename = st.text_input("Nama File Hasil:", value="Dokumen_Gabungan")
    if not output_filename.endswith(".pdf"): 
        output_filename += ".pdf"
    
    # Input Kualitas
    quality_mode = st.select_slider(
        "Kualitas Gambar:", 
        options=["Low", "Medium", "High"], 
        value="Medium",
        help="Low untuk ukuran kecil (Email/WA). High untuk hasil tajam."
    )
    st.divider()
    st.success("✅ **Tema Aktif:** Tombol Hijau & Preview")

# --- 5. UI UTAMA (TAMPILAN) ---
st.title("📄 PDF Master Tool")
st.markdown("""
    Aplikasi all-in-one untuk menggabungkan dokumen.
    **Fitur:** Upload Foto/PDF -> Preview -> Drag & Drop Urutan -> Putar -> Gabungkan.
""")

# Bagian Upload
col_up1, col_up2 = st.columns([3, 1])
with col_up2:
    # Opsi Pecah PDF
    split_mode = st.checkbox("Pecah PDF per halaman?", value=True, key="split_mode")

with col_up1:
    st.file_uploader(
        "**Upload File di sini (PDF / JPG / PNG)**", 
        type=["pdf", "png", "jpg", "jpeg"], 
        accept_multiple_files=True,
        key="uploaded_temp",
        on_change=add_files_to_queue # Otomatis proses saat file masuk
    )

st.divider()

# --- BAGIAN EDITING & PREVIEW ---
if len(st.session_state['file_queue']) > 0:
    st.subheader(f"Step 2: Edit & Urutkan ({len(st.session_state['file_queue'])} Halaman)")
    
    queue = st.session_state['file_queue']
    
    # -- LOGIKA DRAG & DROP (Fix ValueError) --
    # Kita harus memetakan Object -> String Label -> Object lagi
    item_map = {}
    sortable_labels = []
    
    for item in queue:
        # Buat label unik: "Nama File [ID:x1y2]" agar library sortables tidak error
        unique_label = f"{item['name']} [ID:{item['id'][:4]}]"
        item_map[unique_label] = item
        sortable_labels.append(unique_label)
    
    # Tampilkan Widget Sortable
    with st.expander("↕️  **KLIK UNTUK MENGATUR URUTAN (DRAG & DROP)**", expanded=True):
        sorted_strings = sort_items(sortable_labels)

    # Sinkronisasi urutan jika user mengubahnya
    if sorted_strings and sorted_strings != sortable_labels:
        new_queue = [item_map[label] for label in sorted_strings]
        st.session_state['file_queue'] = new_queue
        st.rerun()

    # -- LIST FILE DETAIL --
    st.write("##### 🛠️ Detail File & Preview")
    
    for i, item in enumerate(st.session_state['file_queue']):
        # Kotak kontainer untuk setiap file
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([0.5, 3, 1.5, 0.5])
            
            # Kolom 1: Nomor Urut
            with c1:
                st.write(f"**#{i+1}**")
            
            # Kolom 2: Nama & Preview
            with c2:
                icon = "📑" if item['type'] == "application/pdf" else "🖼️"
                rot_text = f"*(Rotasi: {item['rotation']}°)*" if item['rotation'] != 0 else ""
                st.write(f"{icon} **{item['name']}** {rot_text}")
                
                # TOMBOL PREVIEW (Expander)
                with st.expander(f"👁️ Lihat Isi File"):
                    try:
                        item['data'].seek(0) # Reset posisi file sebelum dibaca
                        if item['type'] == "application/pdf":
                            preview_pdf(item['data'])
                        else:
                            # Jika gambar ada rotasi, tampilkan preview ter-rotasi juga
                            img_preview = Image.open(item['data'])
                            if item['rotation'] != 0:
                                img_preview = img_preview.rotate(-item['rotation'])
                            st.image(img_preview, caption="Preview Gambar", use_container_width=True)
                    except Exception as e:
                        st.error("Gagal memuat preview.")

            # Kolom 3: Tombol Putar
            with c3:
                if st.button("🔄 Putar 90°", key=f"rot_{item['id']}"):
                    item['rotation'] = (item['rotation'] + 90) % 360
                    st.rerun()
            
            # Kolom 4: Tombol Hapus (NETRAL/ABU-ABU)
            with c4:
                # Tidak pakai type="primary", jadi warnanya netral
                if st.button("❌", key=f"del_{item['id']}"): 
                    st.session_state['file_queue'].pop(i)
                    st.rerun()

else:
    st.info("Belum ada file. Silakan upload file di atas.")

# --- BAGIAN EKSEKUSI (FINAL) ---
st.divider()
if len(st.session_state['file_queue']) > 0:
    
    # TOMBOL UTAMA (HIJAU - Karena efek config.toml)
    if st.button(f"🚀 PROSES & GABUNGKAN ({output_filename})", type="primary", use_container_width=True):
        
        merger = PdfWriter()
        progress_bar = st.progress(0)
        status = st.empty()
        
        try:
            queue = st.session_state['file_queue']
            total = len(queue)
            
            for i, item in enumerate(queue):
                status.text(f"Sedang memproses halaman {i+1} dari {total}...")
                progress_bar.progress((i + 1) / total)
                
                # Pastikan file dibaca dari awal
                item['data'].seek(0)
                
                if item['type'] == "application/pdf":
                    # Proses PDF
                    reader = PdfReader(item['data'])
                    # Biasanya cuma 1 halaman karena sudah dipecah
                    page = reader.pages[0] 
                    
                    # Terapkan Rotasi jika ada
                    if item['rotation'] != 0:
                        page.rotate(item['rotation']) 
                    
                    merger.add_page(page)
                else:
                    # Proses Gambar (Panggil fungsi konversi)
                    pdf_bytes = process_image_to_a4(item['data'], quality_mode, item['rotation'])
                    merger.append(pdf_bytes)

            # Simpan Hasil Akhir ke Memory
            output_pdf = io.BytesIO()
            merger.write(output_pdf)
            merger.close()
            output_pdf.seek(0)
            
            status.text("Selesai!")
            st.success("✅ Dokumen berhasil digabungkan!")
            st.balloons() # Efek visual sukses
            
            # Tombol Download
            st.download_button(
                label="📥 DOWNLOAD PDF HASIL",
                data=output_pdf,
                file_name=output_filename,
                mime="application/pdf",
                use_container_width=True
            )
            
        except Exception as e:
            st.error(f"Terjadi kesalahan: {e}")
