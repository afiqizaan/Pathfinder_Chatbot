# admin_app.py
import os
import shutil
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv


load_dotenv()

# Load from Streamlit secrets or environment variables
ADMIN_USER = os.getenv("ADMIN_USER")
ADMIN_PASS = os.getenv("ADMIN_PASS")

# Session state for login
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.title("🔐 Admin Login")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    login_btn = st.button("Login")

    if login_btn:
        if username == ADMIN_USER and password == ADMIN_PASS:
            st.session_state.logged_in = True
            st.success("✅ Login successful!")
            st.rerun()
        else:
            st.error("❌ Invalid username or password")

    st.stop()

# ======================
# Config
# ======================
ROOT = Path(os.environ.get("COMPLIANCE_DOCS_DIR", "compliance_docs")).resolve()
ROOT.mkdir(parents=True, exist_ok=True)

# Optional: set COMPLIANCE_ADMIN_PWD to require a password
ADMIN_PWD = os.environ.get("COMPLIANCE_ADMIN_PWD", "").strip()

# A small flag file the chatbot can watch for to trigger KB rebuild
REINDEX_FLAG = ROOT / ".reindex.flag"

# ======================
# Helper functions
# ======================
def norm_rel(p: Path) -> str:
    """Path relative to ROOT, or name if not under ROOT."""
    try:
        return str(p.resolve().relative_to(ROOT))
    except Exception:
        return p.name

def validate_inside_root(target: Path) -> Path:
    """Ensure target path stays inside ROOT."""
    target = target.resolve()
    if ROOT not in [target, *target.parents]:
        raise ValueError("Path escapes repository root")
    return target

def list_dirs(base: Path):
    return sorted([p for p in base.iterdir() if p.is_dir()])

def list_files(base: Path):
    return sorted([p for p in base.iterdir() if p.is_file() and p.name != REINDEX_FLAG.name])

def human_size(n: int) -> str:
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"

def rel_to_path(rel: str) -> Path:
    if rel in ("", "/"):
        return ROOT
    return validate_inside_root(ROOT / rel.strip("/"))

def breadcrumbs(rel: str):
    """Return list of (label, relpath) for breadcrumb UI."""
    parts = [p for p in rel.strip("/").split("/") if p]
    crumbs = [("🏠 /", "/")]
    acc = []
    for p in parts:
        acc.append(p)
        crumbs.append((p, "/"+"/".join(acc)))
    return crumbs

# ======================
# UI
# ======================
st.set_page_config(page_title="Compliance Pathfinder — Admin Panel", layout="wide")
st.title("🔐 Compliance Pathfinder — Admin Panel")

# Ensure we have a navigation state BEFORE creating widgets that read it
if "current_dir_rel" not in st.session_state:
    st.session_state["current_dir_rel"] = "/"

# Top controls (reindex flag)
header_l, header_r = st.columns([3, 2])
with header_l:
    st.caption(f"Repository root: `{ROOT}`")
with header_r:
    # Toggle writes/removes the reindex flag
    want_flag = st.toggle(
        "Write reindex flag (chatbot will rebuild KB next cycle)",
        value=REINDEX_FLAG.exists(),
        help="Creates/removes a `.reindex.flag` file inside the repository."
    )
    try:
        if want_flag:
            REINDEX_FLAG.write_text("1")
        else:
            if REINDEX_FLAG.exists():
                REINDEX_FLAG.unlink()
    except Exception as e:
        st.error(f"Flag error: {e}")

st.divider()

# ======================
# Sidebar: quick top-level navigator
# ======================
st.sidebar.header("Folders")

top_level_options = ["/"] + [f"/{d.name}" for d in list_dirs(ROOT)]
# Use a *separate* widget key than the session key we set programmatically.
choice = st.sidebar.selectbox("Go to…", options=top_level_options,
                              index=top_level_options.index(st.session_state["current_dir_rel"])
                              if st.session_state["current_dir_rel"] in top_level_options else 0,
                              key="nav_choice")

# If user changed the selectbox, update current_dir_rel then rerun
if choice != st.session_state["current_dir_rel"]:
    st.session_state["current_dir_rel"] = choice
    st.rerun()

current_dir = rel_to_path(st.session_state["current_dir_rel"])

# Create folder (in sidebar)
with st.sidebar.expander("➕ New folder here"):
    new_folder_name = st.text_input("Folder name", key="__new_folder_name__")
    if st.button("Create folder", key="__create_folder_btn__"):
        if not new_folder_name.strip():
            st.warning("Please provide a folder name.")
        else:
            target = validate_inside_root(current_dir / new_folder_name.strip())
            try:
                target.mkdir(parents=True, exist_ok=False)
                st.success(f"Created: {norm_rel(target)}")
                st.rerun()
            except FileExistsError:
                st.error("Folder already exists.")
            except Exception as e:
                st.error(f"Failed: {e}")

# ======================
# Main: Folder view
# ======================
# Breadcrumbs
bc_cols = st.columns(max(2, len(breadcrumbs(st.session_state["current_dir_rel"]))))
for i, (label, rel) in enumerate(breadcrumbs(st.session_state["current_dir_rel"])):
    with bc_cols[i]:
        if st.button(label, key=f"bc_{rel}"):
            st.session_state["current_dir_rel"] = rel
            st.rerun()

st.subheader(f"📁 {norm_rel(current_dir) if current_dir != ROOT else '/'}")

# Upload area
st.markdown("### 📤 Upload files")
uploads = st.file_uploader(
    "PDF / Word / PowerPoint / Images",
    type=["pdf", "doc", "docx", "ppt", "pptx", "png", "jpg", "jpeg", "md"],
    accept_multiple_files=True,
    key=f"uploader::{norm_rel(current_dir)}",
)
if uploads:
    for uf in uploads:
        dest = validate_inside_root(current_dir / uf.name)
        try:
            with open(dest, "wb") as out:
                out.write(uf.read())
            st.success(f"Uploaded: {uf.name}")
        except Exception as e:
            st.error(f"Upload failed for {uf.name}: {e}")

st.divider()

# Two columns: subfolders / files
left, right = st.columns(2)

# ---------- Subfolders ----------
with left:
    st.markdown("### 🗂️ Subfolders")
    subdirs = list_dirs(current_dir)
    if not subdirs:
        st.caption("No subfolders.")
    for d in subdirs:
        c1, c2, c3 = st.columns([6, 2, 2])
        with c1:
            st.write(f"📁 **{d.name}**")
        with c2:
            if st.button("Open", key=f"open::{norm_rel(d)}"):
                # Update session state BEFORE widget with the same key is read next run
                st.session_state["current_dir_rel"] = "/" + norm_rel(d)
                st.rerun()
        with c3:
            if st.button("🗑️", help="Delete folder (recursive)", key=f"del_dir::{norm_rel(d)}"):
                try:
                    shutil.rmtree(d)
                    st.success(f"Deleted folder: {d.name}")
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed: {e}")

# ---------- Files ----------
with right:
    st.markdown("### 📄 Files")
    files = list_files(current_dir)
    if not files:
        st.caption("No files.")
    for f in files:
        size = f.stat().st_size
        r1, r2, r3, r4 = st.columns([6, 2, 2, 2])
        with r1:
            st.write(f"📝 {f.name} · {human_size(size)}")
        with r2:
            # Download
            with open(f, "rb") as fp:
                st.download_button("Download", fp, file_name=f.name, key=f"dl::{norm_rel(f)}")
        with r3:
            # Rename via expander (compatible with older Streamlit)
            with st.expander("Rename", expanded=False):
                newn = st.text_input("New name", value=f.name, key=f"rename_in::{norm_rel(f)}")
                if st.button("Apply", key=f"rename_btn::{norm_rel(f)}"):
                    try:
                        target = validate_inside_root(f.parent / newn)
                        f.rename(target)
                        st.success("Renamed.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed: {e}")
        with r4:
            if st.button("🗑️", help="Delete file", key=f"del_file::{norm_rel(f)}"):
                try:
                    f.unlink()
                    st.success("Deleted.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed: {e}")
