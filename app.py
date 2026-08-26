"""
White-Label Agency Project Scaffolder & Handoff Suite
"""

import base64
import io
import re
import zipfile
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

st.set_page_config(
    page_title="White-Label Agency Scaffolder & Handoff Suite",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .main-title { font-size: 2.3rem; font-weight: 800; color: #0F172A; letter-spacing: -0.025em; }
        .sub-title { font-size: 1.05rem; color: #475569; font-weight: 400; }
        .secure-banner { background: #064E3B; color: #ECFDF5; padding: 12px 18px; border-radius: 8px; font-weight: 500; font-size: 0.95rem; }
        .stButton>button { border-radius: 8px; font-weight: 600; padding: 0.5rem 1rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

ENGAGEMENTS_DIR = Path("engagements")
ENGAGEMENTS_DIR.mkdir(exist_ok=True)

for key, default in [("short_term_cache", None), ("long_term_vault", {})]:
    if key not in st.session_state:
        st.session_state[key] = default


# ============================================================================
# REAL ENCRYPTION HELPERS (PBKDF2 -> Fernet)
# ============================================================================

def _derive_key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=390_000)
    return base64.urlsafe_b64encode(kdf.derive(password.encode("utf-8")))


def encrypt_bytes(data: bytes, password: str) -> dict:
    salt = np.random.bytes(16)
    key = _derive_key(password, salt)
    return {"salt": salt, "ciphertext": Fernet(key).encrypt(data)}


def decrypt_bytes(vault_entry: dict, password: str) -> bytes | None:
    key = _derive_key(password, vault_entry["salt"])
    try:
        return Fernet(key).decrypt(vault_entry["ciphertext"])
    except InvalidToken:
        return None


# ============================================================================
# PROJECT SCAFFOLDER — now actually writes files
# ============================================================================

GITIGNORE_TEMPLATE = """\
__pycache__/
*.pyc
.env
output/*
!output/.gitkeep
*.log
.venv/
"""

REQUIREMENTS_TEMPLATE = """\
# Add project-specific dependencies here
python-dotenv
requests
pandas
"""

ENV_EXAMPLE_TEMPLATE = """\
# Rename to .env and fill in real values — never commit real secrets
API_KEY=your_api_key_here
DATABASE_URL=your_db_connection_string_here
"""


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", name.strip().lower())
    slug = re.sub(r"_+", "_", slug).strip("_")
    return slug or "engagement"


def scaffold_project(client_name: str, description: str = "") -> dict:
    """Actually creates the directory tree and starter files on disk."""
    slug = slugify(client_name)
    project_root = ENGAGEMENTS_DIR / slug

    for sub in ("src", "tests", "docs", "output", "config"):
        (project_root / sub).mkdir(parents=True, exist_ok=True)
    (project_root / "output" / ".gitkeep").touch()

    readme = f"""# {client_name} — Confidential Engagement

**Status:** In Progress
**Started:** {date.today().isoformat()}

## Description
{description or "TBD"}

## Structure
- `src/` — main application code
- `tests/` — test suite
- `docs/` — client-facing documentation
- `config/` — environment / configuration files
- `output/` — generated deliverables (reports, exports, etc.)

## Confidentiality
This engagement is delivered white-label. Do not reference the
originating agency's end-client outside authorized channels.
"""
    (project_root / "README.md").write_text(readme, encoding="utf-8")
    (project_root / ".gitignore").write_text(GITIGNORE_TEMPLATE, encoding="utf-8")
    (project_root / "requirements.txt").write_text(REQUIREMENTS_TEMPLATE, encoding="utf-8")
    (project_root / "config" / ".env.example").write_text(ENV_EXAMPLE_TEMPLATE, encoding="utf-8")

    files_written = sorted(str(p.relative_to(project_root)) for p in project_root.rglob("*") if p.is_file())

    return {
        "slug": slug,
        "path": str(project_root),
        "readme": readme,
        "files_written": files_written,
    }


def zip_project(project_root: Path) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in project_root.rglob("*"):
            if path.is_file():
                zf.write(path, arcname=path.relative_to(project_root.parent))
    return buffer.getvalue()


def generate_handoff_content(client_name: str, deliverables: list[str], setup_steps: list[str], notes: str = "") -> str:
    lines = [
        f"# Project Handoff — {client_name}",
        f"_Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}_",
        "",
        "## Deliverables",
    ]
    lines += [f"- {d}" for d in deliverables]
    lines += ["", "## Setup Instructions"]
    lines += [f"{i+1}. {step}" for i, step in enumerate(setup_steps)]
    if notes:
        lines += ["", "## Notes", notes]
    lines += ["", "## Support", "For questions about this deliverable, please reach out through your usual agency contact."]
    return "\n".join(lines)


# --------------------------------------------------------------------------
# SIDEBAR — VAULT MANAGER (real encryption)
# --------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🧠 Memory & Vault Manager")
    st.markdown("Short-term session cache plus a genuinely encrypted long-term vault.")
    st.divider()

    st.markdown("#### 📦 Long-Term Secure Vault")
    if st.session_state.long_term_vault:
        st.success(f"{len(st.session_state.long_term_vault)} report(s) vaulted.")
        selected_vault_item = st.selectbox("Select Vault Item", list(st.session_state.long_term_vault.keys()))
        vault_pwd_input = st.text_input("Vault Decryption Password", type="password", key="vault_unlock_pwd")

        col_v1, col_v2 = st.columns(2)
        with col_v1:
            if st.button("Unlock & Download"):
                record = st.session_state.long_term_vault[selected_vault_item]
                plaintext = decrypt_bytes(record, vault_pwd_input) if vault_pwd_input else None
                if plaintext is not None:
                    st.success("Access Granted — decrypted successfully.")
                    st.download_button("📥 Get Decrypted Package", data=plaintext,
                                        file_name=f"{selected_vault_item}.xlsx",
                                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
                else:
                    st.error("Incorrect password — decryption failed.")
        with col_v2:
            if st.button("Purge Vault Item"):
                del st.session_state.long_term_vault[selected_vault_item]
                st.rerun()
    else:
        st.info("Vault is currently empty.")

    st.divider()
    if st.button("🧹 Clear All Session & Memory", type="secondary"):
        st.session_state.short_term_cache = None
        st.session_state.long_term_vault = {}
        st.rerun()


# --------------------------------------------------------------------------
# MAIN INTERFACE
# --------------------------------------------------------------------------
st.markdown('<p class="main-title">🛡️ White-Label Agency Scaffolder & Handoff Suite</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-title">Generates a real, downloadable project skeleton and a polished handoff document for agency partners.</p>', unsafe_allow_html=True)
st.markdown("---")

st.markdown(
    """
    <div class="secure-banner">
        🔒 <b>Zero-Retention Privacy:</b> Engagement folders are created in an isolated
        working directory for this session and packaged into a zip you download — nothing
        is sent anywhere else. Vault entries are encrypted before storage.
    </div>
    """,
    unsafe_allow_html=True,
)
st.markdown("<br>", unsafe_allow_html=True)

tab_scaffold, tab_handoff, tab_vault_logs = st.tabs(["🚀 Project Scaffolder", "📄 Handoff & Summary Builder", "📂 Memory & Vault Registry"])

with tab_scaffold:
    st.markdown("### 🏗️ White-Label Project Scaffolder")
    st.markdown("Generates a real directory tree (src/, tests/, docs/, output/, config/ plus "
                "README, .gitignore, requirements.txt, .env.example) and packages it as a zip.")

    col_s1, col_s2 = st.columns(2)
    with col_s1:
        client_input = st.text_input("End-Client Name", value="Acme E-Commerce Inc.")
    with col_s2:
        agency_input = st.text_input("Referring Agency Name", value="GrowthPulse Media")

    project_desc = st.text_area("Engagement Description / Custom Backend Requirements",
                                 value="Custom Python scraping pipeline and automated CRM database sync.")
    deadline_input = st.date_input("Target Delivery Deadline")

    if st.button("✨ Scaffold Engagement Structure", type="primary"):
        if not client_input.strip():
            st.error("End-Client Name is required.")
        else:
            scaffold_data = scaffold_project(client_input, project_desc)
            zip_bytes = zip_project(Path(scaffold_data["path"]))

            summary_df = pd.DataFrame([
                {"Parameter": "Client Name", "Detail": client_input},
                {"Parameter": "Agency Partner", "Detail": agency_input},
                {"Parameter": "Target Slug", "Detail": scaffold_data["slug"]},
                {"Parameter": "Deadline", "Detail": str(deadline_input)},
                {"Parameter": "Files Written", "Detail": ", ".join(scaffold_data["files_written"])},
            ])

            st.session_state.short_term_cache = {
                "type": "scaffold",
                "filename": f"engagement_{scaffold_data['slug']}",
                "client_name": client_input,
                "summary_df": summary_df,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }

            st.success(f"Scaffolded and wrote {len(scaffold_data['files_written'])} real files for {client_input}.")
            st.dataframe(summary_df, use_container_width=True)
            st.download_button(
                "📥 Download Project Skeleton (.zip)",
                data=zip_bytes,
                file_name=f"{scaffold_data['slug']}_skeleton.zip",
                mime="application/zip",
            )

with tab_handoff:
    st.markdown("### 📄 Professional Handoff Report Generator")
    st.markdown("Build a polished Markdown document the agency can forward directly to their end-client under their own banner.")

    handoff_client = st.text_input("Project / Client Label for Handoff", value="Acme Lead Scraper Pipeline")
    deliverables_text = st.text_area("Deliverables (one per line)",
                                      value="Python data processing backend (src/pipeline.py)\nAutomated daily CSV/Excel export\nComprehensive setup & execution documentation")
    setup_text = st.text_area("Setup Instructions (one per line)",
                               value="Install dependencies using pip install -r requirements.txt\nConfigure environment variables in .env\nExecute backend script via python src/pipeline.py")
    notes_text = st.text_area("Confidential Engineering Notes",
                               value="Delivered white-label with strict adherence to agency guidelines.")

    if st.button("📝 Generate Handoff Document", type="primary"):
        deliverables_list = [d.strip() for d in deliverables_text.split("\n") if d.strip()]
        setup_list = [s.strip() for s in setup_text.split("\n") if s.strip()]

        handoff_markdown = generate_handoff_content(handoff_client, deliverables_list, setup_list, notes_text)

        summary_df = pd.DataFrame([
            {"Metric": "Handoff Project", "Value": handoff_client},
            {"Metric": "Deliverables Count", "Value": len(deliverables_list)},
            {"Metric": "Setup Steps Count", "Value": len(setup_list)},
            {"Metric": "Timestamp", "Value": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
        ])

        st.session_state.short_term_cache = {
            "type": "handoff",
            "filename": f"handoff_{slugify(handoff_client)}",
            "client_name": handoff_client,
            "markdown_content": handoff_markdown,
            "summary_df": summary_df,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

        st.success("Handoff document generated.")
        st.text_area("Markdown Output Preview", value=handoff_markdown, height=220)
        st.download_button(
            "📥 Download Handoff Document (.md)",
            data=handoff_markdown.encode("utf-8"),
            file_name=f"handoff_{slugify(handoff_client)}.md",
            mime="text/markdown",
        )

with tab_vault_logs:
    st.markdown("### 📂 Memory Manager & Secure Vault")

    if st.session_state.short_term_cache is not None:
        cache = st.session_state.short_term_cache
        st.info(f"Active Short-Term Cache: **{cache['filename']}** ({cache['timestamp']})")
        st.dataframe(cache["summary_df"], use_container_width=True)

        st.markdown("---")
        st.markdown("#### 🔒 Save to Encrypted Long-Term Vault")
        enable_vault_save = st.checkbox("Encrypt and store this package in Long-Term Vault")
        vault_name_input = st.text_input("Vault Record Title", value=cache["filename"])
        vault_file_pwd = st.text_input("Set Vault Password", type="password",
                                        placeholder="Required — used to derive the encryption key")

        if st.button("📥 Commit to Vault & Download Package", type="primary"):
            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
                cache["summary_df"].to_excel(writer, sheet_name="Engagement Summary", index=False)
            excel_bytes = buffer.getvalue()

            if enable_vault_save:
                if not vault_name_input:
                    st.error("Give the vault record a title.")
                elif not vault_file_pwd:
                    st.error("A password is required to encrypt this entry — there is no default fallback.")
                else:
                    st.session_state.long_term_vault[vault_name_input] = {
                        **encrypt_bytes(excel_bytes, vault_file_pwd),
                        "timestamp": cache["timestamp"],
                    }
                    st.success(f"'{vault_name_input}' encrypted and stored in the vault.")

            st.download_button(
                label="📥 Download Engagement Deliverable (.xlsx, unencrypted copy)",
                data=excel_bytes,
                file_name=f"{cache['filename']}_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
    else:
        st.info("No active cache in short-term memory. Run a project scaffolding or handoff generation task first.")

    st.markdown("---")
    st.markdown("#### 🛡️ Vault Summary Overview")
    if st.session_state.long_term_vault:
        vault_overview = [
            {"Report Name": name, "Timestamp": info["timestamp"], "Security": "AES-encrypted (Fernet/PBKDF2) 🔐"}
            for name, info in st.session_state.long_term_vault.items()
        ]
        st.dataframe(pd.DataFrame(vault_overview), use_container_width=True)
    else:
        st.write("Vault is currently empty.")
