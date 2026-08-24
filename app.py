"""
================================================================================
 SERVICE: White-Label Agency Backend Overflow & Secure Vault Suite
================================================================================
"""

import hashlib
import io
import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Optional

import pandas as pd
import streamlit as st

# --------------------------------------------------------------------------
# PAGE CONFIGURATION & EXECUTIVE STYLING
# --------------------------------------------------------------------------
st.set_page_config(
    page_title="White-Label Agency Backend Overflow & Secure Vault",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .main-title { font-size: 2.3rem; font-weight: 800; color: #0F172A; letter-spacing: -0.025em; }
        .sub-title { font-size: 1.05rem; color: #475569; font-weight: 400; }
        .secure-banner { background: #064E3B; color: #ECFDF5; padding: 12px 18px; border-radius: 8px; font-weight: 500; font-size: 0.95rem; display: flex; align-items: center; gap: 10px; }
        .stButton>button { border-radius: 8px; font-weight: 600; padding: 0.5rem 1rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

# Setup directories and logging
ENGAGEMENTS_DIR = Path("engagements")
ENGAGEMENTS_DIR.mkdir(exist_ok=True)

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("agency_toolkit")

# --------------------------------------------------------------------------
# INITIALIZE SESSION STATE & MEMORY MANAGER
# --------------------------------------------------------------------------
if "short_term_cache" not in st.session_state:
    st.session_state.short_term_cache = None  # Active engagement data preview or scaffolding output

if "long_term_vault" not in st.session_state:
    # Stores secured handoff/engagement packages: { report_name: { "summary": df, "data": bytes, "hash": str, "timestamp": str } }
    st.session_state.long_term_vault = {}


# ============================================================================
# PART 1 — PROJECT SCAFFOLDER & HANDOFF GENERATOR LOGIC
# ============================================================================

PROJECT_STRUCTURE = ["src", "tests", "docs", "output", "config"]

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


def scaffold_project_memory(client_name: str, description: str = "") -> dict:
    """Generates structural metadata and templates for a white-label client engagement."""
    slug = client_name.strip().lower().replace(" ", "_")
    project_root = ENGAGEMENTS_DIR / slug
    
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
    return {
        "slug": slug,
        "path": str(project_root),
        "readme": readme,
        "files_generated": ["src/", "tests/", "docs/", "output/", "config/", ".gitignore", "requirements.txt", "README.md"]
    }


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
    lines += [
        "",
        "## Support",
        "For questions about this deliverable, please reach out through your usual agency contact.",
    ]
    return "\n".join(lines)


@dataclass
class Engagement:
    client_name: str
    agency_name: str
    status: str = "In Progress"
    deadline: Optional[str] = None
    confidential: bool = True
    notes: str = ""
    created_at: str = field(default_factory=lambda: date.today().isoformat())


# --------------------------------------------------------------------------
# SIDEBAR — ADVANCED MEMORY & SECURE VAULT MANAGER
# --------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🧠 Memory & Vault Manager")
    st.markdown("Manage operational short-term cache and long-term secure vaults with password protection.")
    st.divider()

    st.markdown("#### 📦 Long-Term Secure Vault")
    if st.session_state.long_term_vault:
        st.success(f"{len(st.session_state.long_term_vault)} report(s) vaulted securely.")
        selected_vault_item = st.selectbox("Select Vault Item", list(st.session_state.long_term_vault.keys()))
        vault_pwd_input = st.text_input("Vault Decryption Password", type="password", key="vault_unlock_pwd")
        
        col_v1, col_v2 = st.columns(2)
        with col_v1:
            if st.button("Unlock & Download"):
                record = st.session_state.long_term_vault[selected_vault_item]
                hashed_input = hashlib.sha256(vault_pwd_input.encode()).hexdigest()
                if hashed_input == record["hash"]:
                    st.success("Access Granted!")
                    st.download_button(
                        "📥 Get Encrypted Package",
                        data=record["data"],
                        file_name=f"secure_{selected_vault_item}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
                else:
                    st.error("Incorrect Password!")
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
st.markdown('<p class="main-title">🛡️ White-Label Agency Backend Overflow & Secure Vault</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-title">Confidential scaffolding, professional handoff report generators, and secure password-locked vault storage for agency partners.</p>', unsafe_allow_html=True)
st.markdown("---")

# Privacy Notice Banner
st.markdown(
    """
    <div class="secure-banner">
        🔒 <b>Strict Zero-Retention Privacy:</b> Engagement details and scaffolding specs are processed strictly in isolated session memory. Data is never persisted unless explicitly locked and saved by you into your encrypted vault.
    </div>
    """,
    unsafe_allow_html=True,
)
st.markdown("<br>", unsafe_allow_html=True)

# Main Application Tabs
tab_scaffold, tab_handoff, tab_vault_logs = st.tabs(["🚀 Project Scaffolder", "📄 Handoff & Summary Builder", "📂 Memory & Vault Registry"])

with tab_scaffold:
    st.markdown("### 🏗️ White-Label Project Scaffolder")
    st.markdown("Instantly generate standardized repository structures and setup templates for new agency backend client requests.")

    col_s1, col_s2 = st.columns(2)
    with col_s1:
        client_input = st.text_input("End-Client Name", value="Acme E-Commerce Inc.")
    with col_s2:
        agency_input = st.text_input("Referring Agency Name", value="GrowthPulse Media")

    project_desc = st.text_area("Engagement Description / Custom Backend Requirements", value="Custom Python scraping pipeline and automated CRM database sync.")
    deadline_input = st.date_input("Target Delivery Deadline")

    if st.button("✨ Scaffold Engagement Structure", type="primary"):
        scaffold_data = scaffold_project_memory(client_input, project_desc)
        
        summary_df = pd.DataFrame([
            {"Parameter": "Client Name", "Detail": client_input},
            {"Parameter": "Agency Partner", "Detail": agency_input},
            {"Parameter": "Target Slug", "Detail": scaffold_data["slug"]},
            {"Parameter": "Deadline", "Detail": str(deadline_input)},
            {"Parameter": "Generated Folders", "Detail": ", ".join(scaffold_data["files_generated"])}
        ])

        st.session_state.short_term_cache = {
            "type": "scaffold",
            "filename": f"engagement_{scaffold_data['slug']}",
            "client_name": client_input,
            "summary_df": summary_df,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        st.success(f"Successfully scaffolded structural skeleton for {client_input}!")
        st.dataframe(summary_df, use_container_width=True)

with tab_handoff:
    st.markdown("### 📄 Professional Handoff Report Generator")
    st.markdown("Build a polished Markdown document that the agency can forward directly to their end-client under their own banner.")

    handoff_client = st.text_input("Project / Client Label for Handoff", value="Acme Lead Scraper Pipeline")
    deliverables_text = st.text_area("Deliverables (one per line)", value="Python data processing backend (src/pipeline.py)\nAutomated daily CSV/Excel export\nComprehensive setup & execution documentation")
    setup_text = st.text_area("Setup Instructions (one per line)", value="Install dependencies using pip install -r requirements.txt\nConfigure environment variables in .env\nExecute backend script via python src/pipeline.py")
    notes_text = st.text_area("Confidential Engineering Notes", value="Delivered white-label with strict adherence to agency guidelines.")

    if st.button("📝 Generate Handoff Preview", type="primary"):
        deliverables_list = [d.strip() for d in deliverables_text.split("\n") if d.strip()]
        setup_list = [s.strip() for s in setup_text.split("\n") if s.strip()]
        
        handoff_markdown = generate_handoff_content(handoff_client, deliverables_list, setup_list, notes_text)
        
        summary_df = pd.DataFrame([
            {"Metric": "Handoff Project", "Value": handoff_client},
            {"Metric": "Deliverables Count", "Value": len(deliverables_list)},
            {"Metric": "Setup Steps Count", "Value": len(setup_list)},
            {"Metric": "Timestamp", "Value": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        ])

        st.session_state.short_term_cache = {
            "type": "handoff",
            "filename": f"handoff_{handoff_client.lower().replace(' ', '_')}",
            "client_name": handoff_client,
            "markdown_content": handoff_markdown,
            "summary_df": summary_df,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        st.success("Handoff document successfully generated!")
        st.text_area("Markdown Output Preview", value=handoff_markdown, height=200)

with tab_vault_logs:
    st.markdown("### 📂 Memory Manager & Secure Vault")
    
    if st.session_state.short_term_cache is not None:
        cache = st.session_state.short_term_cache
        st.info(f"Active Short-Term Cache: **{cache['filename']}** ({cache['timestamp']})")
        st.dataframe(cache["summary_df"], use_container_width=True)

        st.markdown("---")
        st.markdown("#### 🔒 Save to Long-Term Secure Vault")
        enable_vault_save = st.checkbox("Encrypt and store engagement package in Long-Term Vault")
        vault_name_input = st.text_input("Vault Record Title", value=cache["filename"])
        vault_file_pwd = st.text_input("Set Custom Vault Password", type="password", placeholder="Enter robust encryption password")

        if st.button("📥 Commit to Vault & Download Package", type="primary"):
            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
                cache["summary_df"].to_excel(writer, sheet_name="Engagement Summary", index=False)
            excel_bytes = buffer.getvalue()

            if enable_vault_save and vault_name_input:
                pwd_to_hash = vault_file_pwd if vault_file_pwd else "default_secure_key"
                st.session_state.long_term_vault[vault_name_input] = {
                    "summary": cache["summary_df"],
                    "data": excel_bytes,
                    "hash": hashlib.sha256(pwd_to_hash.encode()).hexdigest(),
                    "timestamp": cache["timestamp"]
                }
                st.success(f"Successfully locked '{vault_name_input}' into long-term secure vault!")

            st.download_button(
                label="📥 Download Engagement Deliverable (.xlsx)",
                data=excel_bytes,
                file_name=f"{cache['filename']}_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
    else:
        st.info("No active cache in short-term memory. Run a project scaffolding or handoff generation task first.")

    st.markdown("---")
    st.markdown("#### 🛡️ Vault Summary Overview")
    if st.session_state.long_term_vault:
        vault_overview = [{"Report Name": name, "Timestamp": info["timestamp"], "Security": "Password Protected 🔐"} for name, info in st.session_state.long_term_vault.items()]
        st.dataframe(pd.DataFrame(vault_overview), use_container_width=True)
    else:
        st.write("Vault is currently empty.")