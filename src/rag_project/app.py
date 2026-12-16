import streamlit as st

# =====================================================================
# 1. PAGE CONFIGURATION & GLOBAL INITIALIZATION
# =====================================================================
st.set_page_config(
    page_title="RAG Knowledge Assistant",
    page_icon="🤖",
    layout="centered"
)

# Chat history initialization
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Hello! Ask me any questions about the uploaded documentation."}
    ]

# Admin login session initialization
if "admin_logged_in" not in st.session_state:
    st.session_state.admin_logged_in = False


# =====================================================================
# 2. MULTI-PAGE NAVIGATION SETUP
# =====================================================================
# Define the pages using st.Page pointing to separate files
admin_page = st.Page("admin.py", title="Admin Console", icon="⚙️")
chat_page = st.Page("chat.py", title="Knowledge Assistant", icon="💬", default=True)

# Build the sidebar navigation structure
pg = st.navigation({
    "User Interface": [chat_page],
    "Management": [admin_page]
})

# Run the selected page
pg.run()
