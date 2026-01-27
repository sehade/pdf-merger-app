 import streamlit as st
from PIL import Image
from pypdf import PdfWriter, PdfReader
import io
import uuid 
import base64 

# --- KONFIGURASI HALAMAN ---
st.set_page_config(page_title="PDF Master Tool", page_icon="📑", layout="wide")

# --- 1. INISIALISASI SESSION STATE ---
if 'file_queue' not in st.session_state:
    st.session_state['file_queue'] = [] 

if 'uploader_key' not in st.session_state:
    st.session_state['uploader_key'] = 0

# --- 2. FUNGSI LOGIKA (URUTAN & HAPUS) ---
# Fungsi baru untuk menggantikan Drag & Drop

def move_up(index):
    """Memindahkan file ke urutan lebih atas (index - 1)."""
    if index > 0:
        lst = st.session_state['file_queue']
        lst[index], lst[index-1] = lst[index-1], lst[index]

def move_down(index):
    """Memindahkan file ke urutan lebih bawah (index + 1)."""
    lst = st.session_state['file_queue']
    if index < len(lst) - 1:
        lst[index], lst[index+1] = lst[index+1], lst[index]

def remove_file(index):
    """Menghapus file dari list."""
    st.session_state['file_queue'].pop(index)

# --- 3. FUNGSI UTILITY (PEMROSESAN & PREVIEW) ---

def process_image_to_a4(image_file, quality_mode, rotation_angle):
    A4_WIDTH, A4_HEIGHT = 1240, 1754 
    img = Image.open(image_file)
    
    if rotation_angle != 0:
        img = img.rotate(-rotation_angle, expand=True) 

    if img.width > img.height:
        img = img.rotate(-90, expand=True)

    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    if quality_mode == "Low": scale_factor = 0.6
    elif quality_mode == "Medium": scale_factor = 0.8
    else: scale_factor = 1.0

    target_w = int(A4_WIDTH * scale_factor)
    target_h = int(A4_HEIGHT * scale_factor)

    img_ratio = img.width / img.height
    canvas_ratio = A4_WIDTH / A4_HEIGHT

    if img_ratio > canvas_ratio:
        new_w = target_w
        new_h = int(target_w / img_ratio)
    else:
        new_h = target_h
        new_w = int(target_h * img_ratio)

    img_resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    a4_canvas = Image.new("RGB", (target_w, target_h), (255, 255, 255))
    x_off = (target_w - new_w) // 2
    y_off = (target_h - new_h) // 2
    a4_canvas.paste(img_resized, (x_off, y_off))
    
    img_byte_arr = io.BytesIO()
    a4_canvas.save(img_byte_arr, format='PDF', resolution=100.0) 
    img_byte_arr.seek(0)
    return img_byte_arr

def split_pdf_pages(pdf_file):
    reader = PdfReader(pdf_file)
    extracted = []
    for i, page in enumerate(reader.pages):
        writer = PdfWriter()
        writer.add_page(page)
        page_bytes = io.BytesIO()
        writer.write(page_bytes)
        page_bytes.seek(0)
        file_data = {
            "id": str(uuid.uuid4()), "name": f"{pdf_file.name} (Hal {i+1})",
            "type": "application/pdf", "data": page_bytes, "rotation": 0 
        }
        extracted.append(file_data)
    return extracted

def create_image_data(image_file):
    return {
        "id": str(uuid.uuid4()), "name": image_file.name,
        "type": image_file.type, "data": image_file, "rotation": 0
    }

def preview_pdf(file_bytes):
    """Preview menggunakan Iframe Bawaan (Tanpa Library Tambahan)."""
    file_bytes.seek(0)
    base64_pdf = base64.b64encode(file_bytes.getvalue()).decode('utf-8')
    pdf_display = f'<iframe src="data:application/pdf;base64,{base64_pdf}" width="100%" height="400" type="application/pdf"></iframe>'
    st.markdown(pdf_display, unsafe_allow_html=True)

# --- 4. LOGIKA INPUT ---
def add_files_to_queue():
    if st.session_state.uploaded_temp:
        for file in st.session_state.uploaded_temp:
            if file.type == "application/pdf" and st.session_state.get('split_mode', True):
                pages = split_pdf_pages(file)
                st.session_state['file_queue'].extend(pages)
            elif file.type == "application/pdf":
                data = {"id": str(uuid.uuid4()), "name": file.name, "type": "application/pdf", "data": file, "rotation": 0}
                st.session_state['file_queue'].append(data)
            else:
                data = create_image_data(file)
                st.session_state['file_queue'].append(data)
        st.session_state['uploader_key'] += 1

# --- 5. UI SIDEBAR ---
with st.sidebar:
    st.header("⚙️ Pengaturan")
    output_filename = st.text_input("Nama File:", value="Dokumen_Gabungan")
    if not output_filename.endswith(".pdf"): output_filename += ".pdf"
    quality_mode = st.select_slider("Kualitas:", options=["Low", "Medium", "High"], value="Medium")
    st.divider()
    st.success("✅ **Mode Kontrol:** Tombol Atas/Bawah")

# --- 6. UI UTAMA ---
st.title("📄 PDF Master Tool")
col1, col2 = st.columns([3, 1])
with col2: split_mode = st.checkbox("Pecah PDF?", value=True, key="split_mode")
with col1:
    st.file_uploader("Upload File", type=["pdf", "png", "jpg"], accept_multiple_files=True, key="uploaded_temp", on_change=add_files_to_queue)

st.divider()

# --- BAGIAN EDITING & PREVIEW (LAYOUT BARU) ---
if len(st.session_state['file_queue']) > 0:
    st.subheader(f"Step 2: Edit & Urutkan ({len(st.session_state['file_queue'])} Halaman)")
    st.caption("Gunakan tombol panah untuk mengubah urutan halaman.")
    
    # Loop menampilkan setiap file
    for i, item in enumerate(st.session_state['file_queue']):
        # Menggunakan container agar setiap item terpisah rapi
        with st.container(border=True):
            
            # Baris 1: Judul File
            icon = "📑" if item['type'] == "application/pdf" else "🖼️"
            rot_text = f"*(Rotasi: {item['rotation']}°)*" if item['rotation'] != 0 else ""
            st.markdown(f"**#{i+1} {icon} {item['name']}** {rot_text}")
            
            # Baris 2: Preview (Dalam Expander)
            with st.expander("👁️ Tampilkan Preview", expanded=True):
                try:
                    item['data'].seek(0)
                    if item['type'] == "application/pdf":
                        preview_pdf(item['data'])
                    else:
                        img_preview = Image.open(item['data'])
                        if item['rotation'] != 0:
                            img_preview = img_preview.rotate(-item['rotation'])
                        st.image(img_preview, caption="Preview", use_container_width=True)
                except: 
                    st.error("Preview tidak tersedia")

            # Baris 3: Tombol Kontrol (Di bawah preview)
            st.write("---")
            # Bagi menjadi 4 kolom tombol
            col_up, col_down, col_rot, col_del = st.columns(4)
            
            with col_up:
                # Tombol Naik (Disable jika sudah paling atas)
                if i == 0:
                    st.button("⬆️ Naik", key=f"up_{item['id']}", disabled=True)
                else:
                    st.button("⬆️ Naik", key=f"up_{item['id']}", on_click=move_up, args=(i,))
            
            with col_down:
                # Tombol Turun (Disable jika sudah paling bawah)
                if i == len(st.session_state['file_queue']) - 1:
                    st.button("⬇️ Turun", key=f"down_{item['id']}", disabled=True)
                else:
                    st.button("⬇️ Turun", key=f"down_{item['id']}", on_click=move_down, args=(i,))
            
            with col_rot:
                if st.button("🔄 Putar", key=f"rot_{item['id']}"):
                    item['rotation'] = (item['rotation'] + 90) % 360
                    st.rerun()

            with col_del:
                if st.button("❌ Hapus", key=f"del_{item['id']}"):
                    remove_file(i)
                    st.rerun()

else:
    st.info("Belum ada file. Silakan upload file di atas.")

# --- BAGIAN EKSEKUSI ---
st.divider()
if len(st.session_state['file_queue']) > 0:
    if st.button(f"🚀 GABUNGKAN ({output_filename})", type="primary", use_container_width=True):
        try:
            merger = PdfWriter()
            prog = st.progress(0)
            
            for i, item in enumerate(st.session_state['file_queue']):
                prog.progress((i+1)/len(st.session_state['file_queue']))
                item['data'].seek(0)
                if item['type'] == "application/pdf":
                    page = PdfReader(item['data']).pages[0]
                    if item['rotation']: page.rotate(item['rotation'])
                    merger.add_page(page)
                else:
                    merger.append(process_image_to_a4(item['data'], quality_mode, item['rotation']))
            
            out = io.BytesIO()
            merger.write(out)
            out.seek(0)
            st.success("Berhasil!")
            st.download_button("📥 Download PDF", out, output_filename, "application/pdf", use_container_width=True)
        except Exception as e: st.error(str(e))
