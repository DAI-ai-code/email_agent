import streamlit as st
import os
from dotenv import load_dotenv
from utils.email_client import EmailClient
from utils.attachment_processor import extract_text_from_pdf
from utils.ai_client import GroqClient

# Load environment variables (optional, for default values)
load_dotenv()

st.set_page_config(page_title="Email Intelligence Agent", page_icon="📧", layout="wide")

# Custom CSS for better aesthetics
st.markdown("""
<style>
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
    }
    .email-card {
        padding: 15px;
        border-radius: 10px;
        background-color: #f0f2f6;
        margin-bottom: 10px;
        border: 1px solid #e0e0e0;
    }
    .email-card:hover {
        border-color: #4b8bf5;
    }
</style>
""", unsafe_allow_html=True)

# Initialize Session State
if 'email_client' not in st.session_state:
    st.session_state.email_client = None
if 'groq_client' not in st.session_state:
    st.session_state.groq_client = None
if 'emails' not in st.session_state:
    st.session_state.emails = []
if 'selected_email' not in st.session_state:
    st.session_state.selected_email = None
if 'extracted_text' not in st.session_state:
    st.session_state.extracted_text = ""
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

def login():
    with st.sidebar:
        st.title("Settings ⚙️")
        st.info("Enter your credentials to connect. Data is not stored.")
        
        email_user = st.text_input("Email Address", value=os.getenv("EMAIL_USER", ""))
        email_pass = st.text_input("App Password", type="password", value=os.getenv("EMAIL_PASS", ""), help="Use an App Password for Gmail")
        imap_server = st.text_input("IMAP Server", value="imap.gmail.com")
        groq_api_key = st.text_input("Groq API Key", type="password", value=os.getenv("GROQ_API_KEY", ""))

        if st.button("Connect & Initialize"):
            if not email_user or not email_pass or not groq_api_key:
                st.error("Please fill in all fields.")
            else:
                with st.spinner("Connecting to Email Server..."):
                    client = EmailClient(email_user, email_pass, imap_server)
                    success, msg = client.connect()
                    if success:
                        st.session_state.email_client = client
                        st.session_state.groq_client = GroqClient(groq_api_key)
                        st.success("Connected successfully!")
                        st.rerun()
                    else:
                        st.error(f"Connection failed: {msg}")

def main_app():
    # Sidebar for actions
    with st.sidebar:
        st.title("Actions")
        if st.button("Fetch Latest Emails"):
            with st.spinner("Fetching emails..."):
                st.session_state.emails = st.session_state.email_client.fetch_emails(limit=10)
        
        if st.button("Logout"):
            st.session_state.email_client.disconnect()
            st.session_state.email_client = None
            st.session_state.emails = []
            st.session_state.selected_email = None
            st.session_state.extracted_text = ""
            st.rerun()

    # Main Content
    col1, col2 = st.columns([1, 2])

    with col1:
        st.subheader("📥 Inbox")
        if not st.session_state.emails:
            st.info("No emails fetched yet.")
        
        for email in st.session_state.emails:
            with st.container():
                st.markdown(f"""
                <div class="email-card">
                    <b>{email['subject']}</b><br>
                    <small>{email['from']}</small><br>
                    <small style="color:gray">{email['date']}</small>
                </div>
                """, unsafe_allow_html=True)
                if st.button("View", key=f"btn_{email['id']}"):
                    with st.spinner("Loading email details..."):
                        details = st.session_state.email_client.get_email_details(email['id'])
                        if details:
                            st.session_state.selected_email = {**email, **details}
                            st.session_state.extracted_text = "" # Reset extraction
                            st.session_state.chat_history = [] # Reset chat
                        else:
                            st.error("Failed to load email details.")

    with col2:
        if st.session_state.selected_email:
            email_data = st.session_state.selected_email
            st.subheader(f"📧 {email_data['subject']}")
            st.markdown(f"**From:** {email_data['from']}")
            st.markdown("---")
            st.markdown(email_data.get('body', 'No body content')[:500] + "...")
            
            st.subheader("📎 Attachments")
            attachments = email_data.get('attachments', [])
            if not attachments:
                st.info("No attachments found.")
            else:
                for att in attachments:
                    col_att, col_btn = st.columns([3, 1])
                    with col_att:
                        st.write(f"📄 {att['filename']} ({att['content_type']})")
                    with col_btn:
                        if att['content_type'] == 'application/pdf':
                            if st.button("Extract & Analyze", key=f"ext_{att['filename']}"):
                                with st.spinner("Extracting text from PDF..."):
                                    extracted = extract_text_from_pdf(att['data'])
                                    st.session_state.extracted_text = extracted
                                    st.success("Text extracted successfully!")

            if st.session_state.extracted_text:
                st.subheader("🧠 Intelligence & Insights")
                with st.expander("View Extracted Text"):
                    st.text_area("Content", st.session_state.extracted_text, height=200)
                
                # Chat Interface
                st.markdown("### Ask about this document")
                
                # Display chat messages
                for message in st.session_state.chat_history:
                    with st.chat_message(message["role"]):
                        st.markdown(message["content"])

                if prompt := st.chat_input("Ask a question..."):
                    st.session_state.chat_history.append({"role": "user", "content": prompt})
                    with st.chat_message("user"):
                        st.markdown(prompt)

                    with st.chat_message("assistant"):
                         with st.spinner("Thinking..."):
                            # Prepare prompt with context
                            context_prompt = f"Answer the user's question based on the following document content:\n\n{st.session_state.extracted_text[:30000]}\n\nQuestion: {prompt}" # Limit context
                            response = st.session_state.groq_client.chat([
                                {"role": "system", "content": "You are a helpful assistant."},
                                {"role": "user", "content": context_prompt}
                            ])
                            st.markdown(response)
                    st.session_state.chat_history.append({"role": "assistant", "content": response})

        else:
            st.info("Select an email to view details.")

if __name__ == "__main__":
    if st.session_state.email_client is None:
        login()
    else:
        main_app()
