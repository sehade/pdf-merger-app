import streamlit as st
from PIL import Image
from pypdf import PdfWriter, PdfReader
import io

# --- 1. INISIALISASI SESSION STATE (PENYIMPANAN SEMENTARA) ---
# Kita butuh tempat untuk menyimpan daftar file agar bisa diedit urutannya
if 'file_queue' not in st.session_state:
    st.session_state['file_queue'] = []
if 'uploader_key' not in st.session_state:
    st.session_state['uploader_key'] = 0

# --- 2. FUNGSI PROSES GAMBAR (SAMA SEPERTI SEBELUMNYA) ---
def process_image_to_a4(image_file):
    """
    Mengubah gambar apapun menjadi ukuran A4 Portrait.
    """
    A4_WIDTH = 1240
    A4_HEIGHT = 1754
    
    # Buka gambar (handle jika inputnya bytes atau file object)
    img = Image.open(image_file)
    
    # Auto Rotate jika Landscape
    if img.width > img.height:
        img = img.rotate(-90, expand=True)

    # Convert ke RGB
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    # Resize dengan mempertahankan rasio
    img_ratio = img.width / img.height
    target_ratio = A4_WIDTH / A4_HEIGHT

    if img_ratio > target_ratio:
        new_width = A4_WIDTH
        new_height = int(A4_WIDTH / img_ratio)
    else:
        new_height = A4_HEIGHT
        new_width = int(A4_HEIGHT * img_ratio)

    img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

    # Tempel ke Kanvas Putih A4
    a4_canvas = Image.new("RGB", (A4_WIDTH, A4_HEIGHT), (255, 255, 255))
    x_offset = (A4_WIDTH - new_width) // 2
    y_offset = (A4_HEIGHT - new_height) // 2
    a4_canvas.paste(img_resized, (x_offset, y_offset))
    
    img_byte_arr = io.BytesIO()
    a4_canvas.save(img_byte_arr, format='PDF')
    img_byte_arr.seek(0)
    
    return img_byte_arr

# --- 3. FUNGSI MANAJEMEN FILE ---
def add_files_to_queue():
    """Fungsi ini dipanggil saat user upload file baru"""
    if st.session_state.uploaded_temp:
        for file in st.session_state.uploaded_temp:
            # Kita simpan file object dan namanya ke dalam list session_state
            st.session_state['file_queue'].append(file)
        
        # Trik untuk mereset uploader agar bersih kembali
        st.session_state['uploader_key'] += 1

def move_file_up(index):
    """Memindahkan file ke urutan lebih awal"""
    if index > 0:
        lst = st.session_state['file_queue']
        lst[index], lst[index-1] = lst[index-1], lst[index]

def move_file_down(index):
    """Memindahkan file ke urutan lebih akhir"""
    lst = st.session_state['file_queue']
    if index < len(lst) - 1:
        lst[index], lst[index+1] = lst[index+1], lst[index]

def remove_file(index):
    """Menghapus file dari antrian"""
    st.session_state['file_queue'].pop(index)

# --- 4. TAMPILAN WEBSITE STREAMLIT ---
st.set_page_config(page_title="PDF Merger Pro", page_icon="📄", layout="wide")

st.title("📄 Penggabung PDF & Gambar Pro")
st.markdown("""
    Aplikasi ini merapikan gambar menjadi **A4 Portrait** dan menggabungkannya dengan PDF lain.
    **Cara Pakai:**
    1. Upload file di bagian atas.
    2. Atur urutan atau hapus file di daftar antrian.
    3. Klik tombol gabungkan.
""")

st.write("---")

# --- AREA UPLOAD FILE ---
st.subheader("1️⃣ Tambah File")
st.file_uploader(
    "Drop file di sini untuk menambah ke antrian:", 
    type=["pdf", "png", "jpg", "jpeg"], 
    accept_multiple_files=True,
    key=f"uploaded_temp",  # Key statis untuk menangkap data
    on_change=add_files_to_queue # Panggil fungsi saat ada file masuk
)

# Trik: Gunakan key dinamis pada widget kosong untuk memaksa reset UI uploader jika diperlukan, 
# tapi di sini kita menggunakan on_change untuk langsung memprosesnya.

# --- AREA MANAJEMEN ANTRIAN ---
st.subheader("2️⃣ Atur Urutan File")

if len(st.session_state['file_queue']) == 0:
    st.info("Belum ada file dalam antrian. Silakan upload file di atas.")
else:
    st.write(f"Total file: **{len(st.session_state['file_queue'])}**")
    
    # Loop untuk menampilkan setiap file dalam antrian
    for i, file in enumerate(st.session_state['file_queue']):
        # Buat container/kotak untuk setiap file agar rapi
        with st.container(border=True):
            col1, col2, col3, col4, col5 = st.columns([0.5, 3, 0.5, 0.5, 0.5])
            
            # Kolom 1: Icon / Preview Kecil
            with col1:
                if file.type == "application/pdf":
                    st.write("📑")
                else:
                    st.image(file, width=50) # Preview kecil jika gambar

            # Kolom 2: Nama File & Ukuran
            with col2:
                st.write(f"**{file.name}**")
                st.caption(f"{file.size / 1024:.2f} KB | {file.type}")

            # Kolom 3: Tombol Naik
            with col3:
                if i > 0: # Jangan tampilkan tombol naik di item pertama
                    st.button("⬆️", key=f"up_{i}", on_click=move_file_up, args=(i,))

            # Kolom 4: Tombol Turun
            with col4:
                if i < len(st.session_state['file_queue']) - 1: # Jangan tampilkan di item terakhir
                    st.button("⬇️", key=f"down_{i}", on_click=move_file_down, args=(i,))

            # Kolom 5: Tombol Hapus
            with col5:
                st.button("❌", key=f"del_{i}", on_click=remove_file, args=(i,), type="primary")

# --- AREA EKSEKUSI ---
st.write("---")
st.subheader("3️⃣ Proses & Download")

if len(st.session_state['file_queue']) > 0:
    if st.button("🚀 Gabungkan File Sekarang", type="primary", use_container_width=True):
        merger = PdfWriter()
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        try:
            queue = st.session_state['file_queue']
            total_files = len(queue)

            for i, file in enumerate(queue):
                status_text.text(f"Memproses file {i+1} dari {total_files}: {file.name}...")
                progress_bar.progress((i + 1) / total_files)
                
                # Kita harus reset pointer file ke awal agar bisa dibaca ulang jika perlu
                file.seek(0)
                
                if file.type == "application/pdf":
                    merger.append(file)
                else:
                    # Proses Gambar
                    pdf_bytes = process_image_to_a4(file)
                    merger.append(pdf_bytes)

            # Simpan hasil
            output_pdf = io.BytesIO()
            merger.write(output_pdf)
            merger.close()
            output_pdf.seek(0)
            
            status_text.text("Selesai! Mengenerate link download...")
            st.success("Berhasil digabungkan!")
            
            # Tombol Download
            st.download_button(
                label="📥 Download PDF Hasil Gabungan",
                data=output_pdf,
                file_name="Dokumen_Gabungan_Rapi.pdf",
                mime="application/pdf",
                use_container_width=True
            )
            
        except Exception as e:
            st.error(f"Terjadi kesalahan: {e}")

