#finallly project
import streamlit as st
import os
import pandas as pd
import numpy as np
from PyPDF2 import PdfReader
import docx2txt
import google.generativeai as genai  


genai.configure(api_key="AIzaSyCamNV-QqQTdEUyC1qEc3iwK0MW_XzPUCo")  # replace with your Gemini key


model = genai.GenerativeModel("gemini-1.5-flash")


UPLOAD_DIR = "resumes"
HR_DIR = "hr_resumes"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(HR_DIR, exist_ok=True)

def extract_text_from_pdf(pdf_file):
    try:
        reader = PdfReader(pdf_file)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text.strip()
    except:
        return ""

def extract_text_from_docx(docx_file):
    try:
        text = docx2txt.process(docx_file)
        return text.strip()
    except:
        return ""

def read_resume(file_path):
    if file_path.endswith(".pdf"):
        return extract_text_from_pdf(file_path)
    elif file_path.endswith(".docx"):
        return extract_text_from_docx(file_path)
    else:
        return ""

def compute_llm_similarity(resume_texts, job_description):
    scores = []
    explanations = []
    feedbacks = []  # ✅ new list for feedback

    for resume in resume_texts:
        prompt = f"""
        Compare the following resume with this job description.

        Resume:
        {resume}

        Job Description:
        {job_description}

        Tasks:
        1. Give a numeric match score between 0 and 100 based on relevance.
        2. Briefly explain why you gave this score.
        3. Provide clear feedback on what the candidate is lacking or could improve 
           (skills, experience, certifications, keywords, etc.).

        Respond in the format:
        "Score: <number> | Explanation: <text> | Feedback: <text>"
        """
        response = model.generate_content(prompt)  # ✅ Gemini call
        result_text = response.text.strip()

        # Extract score, explanation, and feedback
        try:
            parts = result_text.split("|")
            score = float(parts[0].replace("Score:", "").strip())
            explanation = parts[1].replace("Explanation:", "").strip()
            feedback = parts[2].replace("Feedback:", "").strip()
        except:
            score = 0
            explanation = "Could not parse response"
            feedback = "No feedback available"

        scores.append(score)
        explanations.append(explanation)
        feedbacks.append(feedback)

    return scores, explanations, feedbacks

# ------------------- Streamlit UI ------------------- #
st.set_page_config(page_title="HR Dashboard (LLM)", layout="wide")
st.title("🎯 HR & Recruitment Dashboard with Gemini LLM")

roles = ["Candidate", "HR"]
selected_role = st.sidebar.selectbox("Login as", roles)

# ------------------- Candidate View ------------------- #
if selected_role == "Candidate":
    st.subheader("Candidate Portal")
    uploaded_file = st.file_uploader("Upload your resume", type=["pdf", "docx"])
    
    if uploaded_file:
        hr_file_path = os.path.join(HR_DIR, uploaded_file.name)
        with open(hr_file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        st.success(f"✅ Resume '{uploaded_file.name}' uploaded and saved for HR screening.")

# ------------------- HR View ------------------- #
elif selected_role == "HR":
    st.subheader("HR Portal - Resume Screening")

    jd_text = st.text_area("Paste Job Description Here")

    resume_files = [os.path.join(HR_DIR, f) for f in os.listdir(HR_DIR) if f.endswith(('.pdf', '.docx'))]

    if resume_files and jd_text:
        if st.button("Run Screening"):
            st.info("🔍 Screening resumes... This may take a few seconds per resume.")

            resume_texts = []
            candidate_names = []

            for file_path in resume_files:
                text = read_resume(file_path)
                resume_texts.append(text)
                candidate_names.append(os.path.basename(file_path))

            scores, explanations, feedbacks = compute_llm_similarity(resume_texts, jd_text)

            results_df = pd.DataFrame({
                "Candidate Name": candidate_names,
                "Match Score (%)": np.round(scores, 2),
                "Explanation": explanations,
                "Feedback": feedbacks   # ✅ Added feedback column
            }).sort_values(by="Match Score (%)", ascending=False).reset_index(drop=True)

            st.success("✅ Screening complete!")
            st.dataframe(results_df, use_container_width=True)

            st.download_button(
                "📥 Download Results as CSV",
                data=results_df.to_csv(index=False),
                file_name="resume_scores_llm.csv",
                mime="text/csv"
            )
    else:
        st.info("No resumes found or Job Description is empty.")
