import streamlit as st
from functions import extract_text_from_pdf, generate_email_gemini, send_email
import io


# --- Streamlit UI ---
st.set_page_config(page_title="Recruiter Email Generator", page_icon="📧", layout="centered")
st.title("📧 Resume-to-Recruiter Email Generator")

# session state
if "generated" not in st.session_state:
    st.session_state.update({
        "generated": False,
        "generated_subject": "",
        "generated_body": "",
        "resume_bytes": None,
        "resume_name": None,
        "last_recruiter_email": "",
        "last_company": "",
    })

with st.form("email_form"):
    recruiter_name = st.text_input("Recruiter Name")
    recruiter_email = st.text_input("Recruiter Email")
    company_name = st.text_input("Company Name")
    jd = st.text_area("Job Description", height=200)
    resume = st.file_uploader("Upload your Resume (PDF)", type=["pdf"])
    submitted = st.form_submit_button("✨ Generate Email")

if submitted:
    if not resume:
        st.error("Please upload your resume PDF first.")
    else:
        with st.spinner("Reading resume and generating email..."):
            resume.seek(0)
            resume_text = extract_text_from_pdf(resume)
            subject, body = generate_email_gemini(recruiter_name, company_name, jd, resume_text)

            st.session_state.generated = True
            st.session_state.generated_subject = subject or ""
            st.session_state.generated_body = body or ""
            resume.seek(0)
            st.session_state.resume_bytes = resume.read()
            st.session_state.resume_name = getattr(resume, "name", "resume.pdf")
            st.session_state.last_recruiter_email = recruiter_email or ""
            st.session_state.last_company = company_name or ""

        st.success("✅ Email generated! You can edit it below.")

if st.session_state.generated:
    subj_edit = st.text_input("Subject", value=st.session_state.generated_subject, key="subj_edit")
    body_edit = st.text_area("Body", value=st.session_state.generated_body, height=300, key="body_edit")
    recipient = st.text_input("Send to (email)", value=st.session_state.last_recruiter_email, key="recipient_email")

    st.markdown(f"**Attached resume:** `{st.session_state.resume_name}`")
    st.markdown(f"**Company:** `{st.session_state.last_company}`")

    if st.button("📨 Send Email"):
        try:
            if not st.session_state.resume_bytes:
                raise RuntimeError("Resume bytes missing from session state. Re-upload and regenerate.")

            resume_io = io.BytesIO(st.session_state.resume_bytes)
            resume_io.name = st.session_state.resume_name

            with st.spinner("Sending email..."):
                send_email(recipient or st.session_state.last_recruiter_email, subj_edit, body_edit, resume_io)

            st.success("✅ Email sent successfully!")
        except Exception as e:
            st.error(f"❌ Failed to send: {e}")
