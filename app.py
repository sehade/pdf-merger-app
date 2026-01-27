import streamlit as st
from PIL import Image
from pypdf import PdfWriter, PdfReader
import io
import uuid # Untuk membuat ID unik setiap file
from streamlit_sortables import sort_items # Library untuk drag-and-drop

# --- KONFIGURASI HALAMAN ---
st.set_page_config(page_title="PDF Master Tool", page_icon="📑", layout="wide")

# --- 1. INISIALISASI SESSION STATE ---
if 'file_queue' not in st.session_state:
    st.session_state['file_queue'] = [] # List of dictionaries

if 'uploader_key' not in st.session_state:
    st.session_state['uploader_key'] = 0

# --- 2. FUNGSI UTILITY (PEMROSESAN) ---

def process_image_to_a4(image_file, quality_mode, rotation_angle):
    """
    Mengubah gambar ke PDF A4 dengan pengaturan Kualitas & Rotasi.
    """
    A4_WIDTH, A4_HEIGHT = 1240, 1754 # 150 DPI Standard
    
    # Buka Gambar
    img = Image.open(image_file)
    
    # 1. Terapkan Rotasi Manual (Fitur 2)
    if rotation_angle != 0:
        img = img.rotate(-rotation_angle, expand=True) # Minus agar searah jarum jam

    # Auto Rotate jika masih landscape setelah rotasi manual (Opsional, agar selalu portrait)
    if img.width > img.height:
        img = img.rotate(-90, expand=True)

    # Convert ke RGB
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    # 2. Atur Skala Berdasarkan Kualitas (Fitur 3)
    # Kita mainkan ukuran resize-nya.
    if quality_mode == "Low":
        scale_factor = 0.6 # Perkecil resolusi
    elif quality_mode == "Medium":
        scale_factor = 0.8
    else: # High
        scale_factor = 1.0

    target_w_scaled = int(A4_WIDTH * scale_factor)
    target_h_scaled = int(A4_HEIGHT * scale_factor)

    # Resize gambar agar muat di kanvas (Keep Aspect Ratio)
    img_ratio = img.width / img.height
    canvas_ratio = A4_WIDTH / A4_HEIGHT

    if img_ratio > canvas_ratio:
        new_width = target_w_scaled
        new_height = int(target_w_scaled / img_ratio)
    else:
        new_height = target_h_scaled
        new_width = int(target_h_scaled * img_ratio)

    img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

    # Tempel ke Kanvas Putih A4
    a4_canvas = Image.new("RGB", (target_w_scaled, target_h_scaled), (255, 255, 255))
    x_offset = (target_w_scaled - new_width) // 2
    y_offset = (target_h_scaled - new_height) // 2
    a4_canvas.paste(img_resized, (x_offset, y_offset))
    
    # Simpan
    img_byte_arr = io.BytesIO()
    # JPEG lebih hemat size daripada PDF raw image
    a4_canvas.save(img_byte_arr, format='PDF', resolution=100.0) 
    img_byte_arr.seek(0)
    
    return img_byte_arr

def split_pdf_pages(pdf_file):
    """Memecah PDF menjadi halaman-halaman terpisah (BytesIO)."""
    reader = PdfReader(pdf_file)
    extracted_files = []
    
    for i, page in enumerate(reader.pages):
        writer = PdfWriter()
        writer.add_page(page)
        
        page_bytes = io.BytesIO()
        writer.write(page_bytes)
        page_bytes.seek(0)
        
        # Bungkus dalam dictionary standar aplikasi kita
        file_data = {
            "id": str(uuid.uuid4()), # ID Unik untuk Sortable
            "name": f"{pdf_file.name} (Hal {i+1})",
            "type": "application/pdf",
            "data": page_bytes,
            "rotation": 0 # Default rotasi 0
        }
        extracted_files.append(file_data)
        
    return extracted_files

def create_image_data(image_file):
    """Membungkus gambar upload menjadi dictionary standar."""
    return {
        "id": str(uuid.uuid4()),
        "name": image_file.name,
        "type": image_file.type, # image/png dll
        "data": image_file,
        "rotation": 0
    }

# --- 3. LOGIKA TAMBAH FILE ---
def add_files_to_queue():
    if st.session_state.uploaded_temp:
        for file in st.session_state.uploaded_temp:
            
            # Cek mode pecah PDF
            if file.type == "application/pdf" and st.session_state.get('split_mode', True):
                pages = split_pdf_pages(file)
                st.session_state['file_queue'].extend(pages)
            elif file.type == "application/pdf":
                # PDF Utuh
                data = {
                    "id": str(uuid.uuid4()), "name": file.name, 
                    "type": "application/pdf", "data": file, "rotation": 0
                }
                st.session_state['file_queue'].append(data)
            else:
                # Gambar
                data = create_image_data(file)
                st.session_state['file_queue'].append(data)
        
        st.session_state['uploader_key'] += 1 # Reset UI Uploader

# --- 4. UI SIDEBAR (PENGATURAN) ---
with st.sidebar:
    st.header("⚙️ Pengaturan Output")
    
    # Fitur 1: Input Nama File
    output_filename = st.text_input("Nama File Hasil:", value="Dokumen_Gabungan")
    if not output_filename.endswith(".pdf"):
        output_filename += ".pdf"
        
    # Fitur 3: Kualitas Kompresi
    quality_mode = st.select_slider(
        "Kualitas Gambar:",
        options=["Low", "Medium", "High"],
        value="Medium",
        help="Low = Ukuran file kecil (resolusi turun). High = Kualitas asli."
    )
    
    st.divider()
    st.write("Dibuat dengan ❤️ menggunakan Streamlit")

# --- 5. UI UTAMA ---
st.title("📄 PDF Master Tool: Merge, Sort & Edit")
st.markdown("Upload gambar/PDF, atur urutan dengan **drag & drop**, putar halaman, dan gabungkan.")

# --- AREA UPLOAD ---
col_up1, col_up2 = st.columns([3, 1])
with col_up2:
    split_mode = st.checkbox("Pecah PDF per halaman?", value=True, key="split_mode")

with col_up1:
    st.file_uploader(
        "Upload File (PDF / JPG / PNG)", 
        type=["pdf", "png", "jpg", "jpeg"], 
        accept_multiple_files=True,
        key="uploaded_temp",
        on_change=add_files_to_queue
    )

st.divider()

# --- AREA MANAJEMEN QUEUE (FITUR 5 - DRAG & DROP) ---
if len(st.session_state['file_queue']) > 0:
    st.subheader("Step 2: Atur Urutan & Edit")
    
    # Persiapan data untuk Streamlit Sortables
    # Format item: "Nama File" (tapi kita butuh ID unik agar tidak error jika nama sama)
    # Kita akan membuat list dict sederhana untuk sortable
    queue = st.session_state['file_queue']
    
    # Tampilan Sortable hanya menampilkan Nama. 
    # Kita gunakan ID di background untuk mapping.
    sortable_items = [
        {"text": f"{item['name']}", "id": item['id']} 
        for item in queue
    ]
    
    # Tampilkan Drag & Drop Widget
    # Note: sort_items mengembalikan list items yang SUDAH diurutkan user
    with st.expander("↕️  **KLIK DI SINI UNTUK GESER/URUTKAN POSISI (DRAG & DROP)**", expanded=True):
        sorted_results = sort_items(sortable_items)

    # --- SINKRONISASI URUTAN ---
    # Jika hasil sort beda dengan queue asli, kita update queue asli
    # Kita mapping ID dari sorted_results kembali ke object aslinya
    if sorted_results:
        new_order_ids = [item['id'] for item in sorted_results]
        current_ids = [item['id'] for item in queue]
        
        # Cek apakah urutan berubah?
        if new_order_ids != current_ids:
            # Re-order list queue berdasarkan ID baru
            id_to_obj = {item['id']: item for item in queue}
            st.session_state['file_queue'] = [id_to_obj[uid] for uid in new_order_ids]
            st.rerun() # Refresh halaman agar urutan tersimpan visual

    # --- AREA TOMBOL AKSI PER ITEM (ROTASI & HAPUS) ---
    st.write("##### 🛠️ Edit Per Halaman (Rotasi / Hapus)")
    
    # Loop queue yang (mungkin) sudah diurutkan
    for i, item in enumerate(st.session_state['file_queue']):
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([0.5, 3, 1.5, 0.5])
            
            with c1:
                st.write(f"**#{i+1}**")
            
            with c2:
                icon = "📑" if item['type'] == "application/pdf" else "🖼️"
                # Tampilkan status rotasi jika ada
                rot_text = f"(Rotasi: {item['rotation']}°)" if item['rotation'] != 0 else ""
                st.write(f"{icon} {item['name']} {rot_text}")
                
            with c3:
                # Fitur 2: Tombol Rotasi
                if st.button("🔄 Putar 90°", key=f"rot_{item['id']}"):
                    item['rotation'] = (item['rotation'] + 90) % 360
                    st.rerun()
            
            with c4:
                # Tombol Hapus
                if st.button("❌", key=f"del_{item['id']}", type="primary"):
                    st.session_state['file_queue'].pop(i)
                    st.rerun()

else:
    st.info("Belum ada file. Silakan upload.")

# --- AREA EKSEKUSI ---
st.divider()
if len(st.session_state['file_queue']) > 0:
    if st.button(f"🚀 PROSES GABUNGKAN ({output_filename})", type="primary", use_container_width=True):
        
        merger = PdfWriter()
        progress_bar = st.progress(0)
        status = st.empty()
        
        try:
            queue = st.session_state['file_queue']
            total = len(queue)
            
            for i, item in enumerate(queue):
                status.text(f"Processing {i+1}/{total}: {item['name']}...")
                progress_bar.progress((i + 1) / total)
                
                # Reset pointer file
                item['data'].seek(0)
                
                if item['type'] == "application/pdf":
                    # Proses PDF
                    reader = PdfReader(item['data'])
                    page = reader.pages[0] # Karena kita sudah pecah, biasanya cuma 1 hal
                    
                    # Terapkan Rotasi PDF
                    if item['rotation'] != 0:
                        page.rotate(item['rotation']) # Searah jarum jam
                    
                    merger.add_page(page)
                    
                else:
                    # Proses Gambar (Passing Quality & Rotation Settings)
                    pdf_bytes = process_image_to_a4(
                        item['data'], 
                        quality_mode, 
                        item['rotation']
                    )
                    merger.append(pdf_bytes)

            # Simpan Output
            output_pdf = io.BytesIO()
            merger.write(output_pdf)
            merger.close()
            output_pdf.seek(0)
            
            status.text("Selesai!")
            st.success("Dokumen berhasil digabungkan!")
            
            st.download_button(
                label="📥 DOWNLOAD HASIL",
                data=output_pdf,
                file_name=output_filename, # Fitur 1
                mime="application/pdf",
                use_container_width=True
            )
            
        except Exception as e:
            st.error(f"Terjadi kesalahan: {e}")
