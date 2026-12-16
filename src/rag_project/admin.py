import streamlit as st
from ingestion import upload_files_to_qdrant

# Hardcoded Admin credentials (Replace with environment variables in production)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin"



st.title("⚙️ Management Console")

# =====================================================================
# RENDERING APPLICABLE STATE (LOGIN FORM VS. ADMIN PANEL)
# =====================================================================
if not st.session_state.admin_logged_in:
    st.subheader("Admin Authentication")

    # Form forces user to hit submit, preventing premature re-runs
    with st.form("login_form"):
        username_input = st.text_input("Username", placeholder="e.g., admin")
        password_input = st.text_input("Password", type="password", placeholder="••••••••")
        submit_button = st.form_submit_button("Log In", use_container_width=True)

        if submit_button:
            if username_input == ADMIN_USERNAME and password_input == ADMIN_PASSWORD:
                st.session_state.admin_logged_in = True
                st.success("Logged in successfully!")
                st.rerun()
            else:
                st.error("Invalid username or password.")

else:
    st.subheader("👨‍💻 Admin Panel")
    st.caption(f"Logged in as: `{ADMIN_USERNAME}`")

    # File uploader on the main canvas page
    uploaded_docs = st.file_uploader(
        "Upload reference documents (PDF, TXT, DOCX)",
        type=["pdf", "txt", "docx"],
        accept_multiple_files=True
    )

    if uploaded_docs:
        if st.button("Process & Vectorize Docs", type="primary", use_container_width=True):
            with st.spinner("Extracting text and updating vector index..."):
                success = upload_files_to_qdrant(uploaded_docs)
                if success:
                    st.success(f"Successfully processed {len(uploaded_docs)} file(s)!")
                else:
                    st.error("Something went wrong during document processing.")

    st.divider()

    # Logout action
    if st.button("Log Out", use_container_width=True):
        st.session_state.admin_logged_in = False
        st.rerun()
