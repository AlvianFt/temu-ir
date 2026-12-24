"""Versi online lewat Streamlit. Jalankan: streamlit run streamlit_app.py

Halamannya sama persis dengan versi Flask (app.py). Streamlit meminta halaman itu langsung ke
aplikasi Flask di dalam proses yang sama, lalu static/index.html menampilkannya selayar penuh.
"""

import re
from base64 import b64encode
from html import unescape
from pathlib import Path
from urllib.parse import urlencode, urlsplit

import streamlit as st
import streamlit.components.v1 as components

from app import create_app

PAGES = {"": "Cari", "cara-kerja": "Cara Kerja", "evaluasi": "Evaluasi"}
LOGO = b64encode((Path(__file__).parent / "static/media/logo.svg").read_bytes()).decode()
# Layar tunggu saat server baru menyala. Setelah siap, halaman Flask menutupinya.
WAITING = """<style>
[data-testid="stHeader"], [data-testid="stSidebar"] { display:none; }
[data-testid="stCustomComponentV1"] { position:fixed; inset:0; z-index:10; width:100%; height:100dvh !important; border:0; }
[data-stale="true"], .stale-element { opacity:1 !important; }
#tunggu { position:fixed; inset:0; z-index:5; display:grid; place-content:center; justify-items:center; gap:16px; padding:24px; background:#dff3ff; color:#433a4d; font-size:18px; text-align:center; }
#tunggu img { width:96px; }
</style><div id="tunggu"><img alt="" src="data:image/svg+xml;base64,LOGO"><div>Menyiapkan mesin pencarian.<br>Pertama kali bisa beberapa menit.</div></div>""".replace("LOGO", LOGO)

show_page = components.declare_component("temu", path=str(Path(__file__).parent / "static"))


@st.cache_resource(show_spinner=False)
def get_site():
    site = create_app()
    site.test_client().get("/evaluasi")  # dihitung di awal supaya halamannya langsung terbuka
    return site


def render(url):
    """Ambil halaman Flask. Alamat berkas static dibuat relatif terhadap static/index.html."""
    get_site().jinja_env.auto_reload = True  # template yang baru di-push langsung dipakai
    parts = urlsplit(url)
    response = get_site().test_client().get(f"/{parts.path.lstrip('/')}?{parts.query}")
    return response.get_data(as_text=True).replace('"/static/', '"'), response.status_code


def view(path):
    st.html(WAITING)
    request = st.session_state.get("temu") or {"id": "", "url": f"/{path}?{urlencode(st.query_params)}"}
    html, status = render(request["url"])
    title = re.search(r"<title>(.*?)</title>", html, re.S)
    if title:
        st.set_page_config(page_title=unescape(title[1]))
    show_page(id=request["id"], url=request["url"], html=html, status=status, key="temu", default=None)


st.set_page_config(page_title="Temu: Pencarian Berita Pendidikan", page_icon="static/media/logo.svg",
                   layout="wide")
st.navigation([st.Page(lambda path=path: view(path), title=title, url_path=path, default=not path)
               for path, title in PAGES.items()], position="hidden").run()
