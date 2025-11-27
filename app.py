import streamlit as st
from PIL import Image
from pypdf import PdfWriter, PdfReader
import io

# --- FUNGSI PROSES GAMBAR (A4 & PORTRAIT) ---
def process_image_to_a4(image_file):
    """
    Mengubah gambar apapun menjadi ukuran A4 Portrait.
    """
    # Ukuran A4 dalam Pixel (150 DPI)
    A4_WIDTH = 1240
    A4_HEIGHT = 1754
    
    img = Image.open(image_file)
    
    # 1. Auto Rotate jika Landscape
    if img.width > img.height:
        img = img.rotate(-90, expand=True)

    # 2. Convert ke RGB (atasi PNG transparan)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    # 3. Resize dengan mempertahankan rasio
    img_ratio = img.width / img.height
    target_ratio = A4_WIDTH / A4_HEIGHT

    if img_ratio > target_ratio:
        new_width = A4_WIDTH
        new_height = int(A4_WIDTH / img_ratio)
    else:
        new_height = A4_HEIGHT
        new_width = int(A4_HEIGHT * img_ratio)

    img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

    # 4. Tempel ke Kanvas Putih A4
    a4_canvas = Image.new("RGB", (A4_WIDTH, A4_HEIGHT), (255, 255, 255))
    x_offset = (A4_WIDTH - new_width) // 2
    y_offset = (A4_HEIGHT - new_height) // 2
    a4_canvas.paste(img_resized, (x_offset, y_offset))
    
    # Simpan ke memory sebagai PDF bytes
    img_byte_arr = io.BytesIO()
    a4_canvas.save(img_byte_arr, format='PDF')
    img_byte_arr.seek(0)
    
    return img_byte_arr

# --- TAMPILAN WEBSITE STREAMLIT ---
st.set_page_config(page_title="PDF Merger Pro", page_icon="📄")

st.title("📄 Penggabung PDF & Gambar Otomatis")
st.write("Upload gambar (JPG/PNG) atau PDF. Aplikasi akan otomatis merapikan gambar menjadi **A4 Portrait**.")

# Upload File
uploaded_files = st.file_uploader(
    "Upload file di sini (Bisa pilih banyak sekaligus):", 
    type=["pdf", "png", "jpg", "jpeg"], 
    accept_multiple_files=True
)

if uploaded_files:
    st.info(f"Total file yang diupload: {len(uploaded_files)}")
    
    # Tombol Eksekusi
    if st.button("🚀 Gabungkan File Sekarang"):
        merger = PdfWriter()
        progress_bar = st.progress(0)
        
        try:
            for i, file in enumerate(uploaded_files):
                # Update progress bar
                progress_bar.progress((i + 1) / len(uploaded_files))
                
                # Cek tipe file
                if file.type == "application/pdf":
                    merger.append(file)
                else:
                    # Proses Gambar
                    pdf_bytes = process_image_to_a4(file)
                    merger.append(pdf_bytes)

            # Simpan hasil ke memory
            output_pdf = io.BytesIO()
            merger.write(output_pdf)
            merger.close()
            output_pdf.seek(0)

            st.success("Berhasil! File siap didownload.")
            
            # Tombol Download
            st.download_button(
                label="📥 Download PDF Hasil Gabungan",
                data=output_pdf,
                file_name="hasil_gabungan_rapi.pdf",
                mime="application/pdf"
            )
            
        except Exception as e:
            st.error(f"Terjadi kesalahan: {e}")
