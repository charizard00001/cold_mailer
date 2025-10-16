from PyPDF2 import PdfReader
import json
import smtplib
from email.message import EmailMessage
from email.utils import formataddr
from google import genai
import streamlit as st
import os                  

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587

SENDER_EMAIL = st.secrets.get("SENDER_EMAIL") or os.getenv("SENDER_EMAIL")
SENDER_PASS = st.secrets.get("SENDER_PASS") or os.getenv("SENDER_PASS")
SENDER_NAME = st.secrets.get("SENDER_NAME", "Your Name")
GEMINI_API_KEY = st.secrets.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")    




def extract_text_from_pdf(uploaded_file) -> str:
    uploaded_file.seek(0)
    reader = PdfReader(uploaded_file)
    pages = [p.extract_text() or "" for p in reader.pages]
    print(pages)
    return "\n".join(pages)




def generate_email_gemini(recruiter_name: str, company: str, jd: str, resume_text: str):
    # prompt = (
    #     "Write a short, easy-to-understand cold email to a recruiter. "
    #     "Return only JSON that matches the schema with keys 'subject' and 'body'. "
    #     "Constraints: subject <= 8 words; body between 100 to 120 words. "
    #     "Use a friendly greeting using the recruiter's name if provided; mention the company; "
    #     "Use the job description to understand the role and the company to understand the company culture and values. "
    #     "Use the resume excerpt to understand the candidate's skills and experience. "
    #     "At the end write email signature with your name and email and phone number. "
    #     "And generate proper space in the mail."
    #     "Do not include any extra fields or commentary.\n\n"
    #     f"Recruiter name: {recruiter_name or ''}\n"
    #     f"Company: {company or ''}\n"
    #     f"Job description: {jd or ''}\n"
    #     f"Resume excerpt: {resume_text if resume_text else ''}\n"
    # )
    prompt = (
        "You are an expert email copywriter specializing in high-conversion cold emails for job seekers. "
        "Write a world-class, personalized cold email to a recruiter that maximizes the chance of getting a reply or interview call. "
        "Return only valid JSON strictly matching this schema with keys 'subject' and 'body'.\n\n"

        "Constraints:\n"
        "- subject: <= 8 words (clear, engaging, professional tone)\n"
        "- body: 100 to 120 words total\n"
        "- The email should be formatted with proper paragraph spacing and line breaks (no single block of text)\n"
        "- Start with a warm, professional greeting using the recruiter's name if provided\n"
        "- Mention the company name naturally and show that the candidate has researched or appreciates their culture/mission\n"
        "- Use the job description to understand the role and reflect genuine interest and alignment with it\n"
        "- Use the resume excerpt to highlight 2 to 3 key achievements or skills relevant to the job (quantify impact if possible)\n"
        "- Maintain a confident but humble tone; no begging or overly formal phrasing\n"
        "- End with a polite call-to-action suggesting a short chat or interview, showing flexibility and enthusiasm\n"
        "- Close with a professional email signature that includes your name, email, and phone number\n"
        "- Do not include any extra commentary, text, or fields outside the JSON\n\n"

        "Inspiration style: proven outreach templates from Indeed, LinkedIn, and top hiring experts — "
        "friendly yet professional, showing initiative, curiosity, and relevance.\n\n"

        f"Recruiter name: {recruiter_name or ''}\n"
        f"Company: {company or ''}\n"
        f"Job description: {jd or ''}\n"
        f"Resume excerpt: {resume_text or ''}\n"
    )

    client = genai.Client(api_key=GEMINI_API_KEY)
    schema = {
        "type": "OBJECT",
        "properties": {
            "subject": {"type": "STRING"},
            "body": {"type": "STRING"},
        },
        "required": ["subject", "body"],
        "propertyOrdering": ["subject", "body"],
    }
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": schema,
            },
        )
        parsed = getattr(response, "parsed", None)
        if parsed:
            subject = parsed.get("subject", "")
            body = parsed.get("body", "")
        else:
            text = getattr(response, "text", None) or str(response)
            parsed_json = json.loads(text)
            if isinstance(parsed_json, list) and parsed_json:
                parsed_json = parsed_json[0]
            subject = parsed_json.get("subject", "")
            body = parsed_json.get("body", "")
        subj_words = subject.strip().split()
        body_words = body.strip().split()
        return subject, body
    except Exception as e:
        st.warning(f"Gemini generation failed. Error: {e}")



def send_email(to_email: str, subject: str, body: str, resume_file):
    if not (SENDER_EMAIL and SENDER_PASS):
        raise RuntimeError("Outgoing email credentials not configured (SENDER_EMAIL / SENDER_PASS).")

    msg = EmailMessage()
    msg["From"] = formataddr((SENDER_NAME, SENDER_EMAIL))
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    resume_file.seek(0)
    pdf_data = resume_file.read()
    filename = getattr(resume_file, "name", "resume.pdf")
    msg.add_attachment(pdf_data, maintype="application", subtype="pdf", filename=filename)

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASS)
        server.send_message(msg)