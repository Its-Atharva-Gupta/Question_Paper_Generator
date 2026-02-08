import streamlit as st
from google import genai
from google.genai import types
from fpdf import FPDF
import time
import os

api_key = st.secrets["MY_API_KEY"]

# --- PAGE SETUP ---
st.set_page_config(page_title="Exam Generator AI", layout="wide")
st.title("📝 AI Question Paper Generator")

# --- SIDEBAR: CONFIG & UPLOAD ---
with st.sidebar:
    st.header("1. Configuration")
    
    # Dropdowns for Meta-data
    subject = st.selectbox("Subject", ["Mathematics", "Science", "History", "Geography","Political Science","Hindi","Sanskrit", "English", "Computer Science"])
    grade_class = st.selectbox("Class/Grade", ["Grade 1", "Grade 2", "Grade 3", "Grade 4", "Grade 5", "Grade 6", "Grade 7", "Grade 8", "Grade 9", "Grade 10", "Grade 11", "Grade 12"])
    difficulty = st.select_slider("Difficulty", options=["Easy", "Medium", "Hard"])
    dok_level = st.selectbox("DOK Level (Depth of Knowledge)", ["Level 1: Recall", "Level 2: Skill/Concept", "Level 3: Strategic Thinking", "Level 4: Extended Thinking"])

    st.divider()
    
    st.header("2. Knowledge Base (RAG)")
    uploaded_file = st.file_uploader("Upload PDF or PPTX", type=["pdf", "pptx"])

# --- PDF GENERATOR HELPER ---
def create_pdf(text, filename="question_paper.pdf"):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    # Clean text to handle encoding issues
    clean_text = text.encode('latin-1', 'ignore').decode('latin-1')
    pdf.multi_cell(0, 10, txt=clean_text)
    pdf.output(filename)
    return filename

# --- MAIN LOGIC ---
if api_key:
    client = genai.Client(api_key=api_key)

    if st.button("Generate Question Paper"):
        with st.spinner("Processing documents and generating questions..."):
            try:
                # 1. Handle File Upload (RAG)
                file_id = None
                if uploaded_file:
                    # Save temp file to upload to Gemini
                    with open(uploaded_file.name, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    
                    # Upload to Gemini File API
                    gemini_file = client.files.upload(file=uploaded_file.name)
                    # Wait for processing
                    while gemini_file.state.name == "PROCESSING":
                        time.sleep(2)
                        gemini_file = client.files.get(name=gemini_file.name)
                    file_id = gemini_file.name

                # 2. Construct the Prompt
                prompt = f"""
                Generate a formal question paper based on the following criteria:
                - Subject: {subject}
                - Class: {grade_class}
                - Difficulty: {difficulty}
                - DOK Level: {dok_level}
                - Curicullum: CBSE, NCERT
                
                The questions must be strictly based on the provided document context. 
                Include a mix of Multiple Choice, Short Answer, and Long Answer questions.
                Format it professionally with a Title, Instructions, and Marks for each question.
                """

                # 3. Call Gemini (with file data if available)
                content_parts = [prompt]
                if file_id:
                    content_parts.append(types.Part.from_uri(file_uri=gemini_file.uri, mime_type=gemini_file.mime_type))

                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=content_parts
                )

                # 4. Show Result & Provide Download
                paper_text = response.text
                st.subheader("Generated Question Paper Preview")
                st.markdown(paper_text)
                
                pdf_path = create_pdf(paper_text)
                
                with open(pdf_path, "rb") as f:
                    st.download_button(
                        label="📥 Download Question Paper as PDF",
                        data=f,
                        file_name=f"{subject}_{grade_class}_Exam.pdf",
                        mime="application/pdf"
                    )
                
                # Cleanup
                if os.path.exists(uploaded_file.name):
                    os.remove(uploaded_file.name)

            except Exception as e:
                st.error(f"Error: {str(e)}")
else:
    st.info("Please enter your Gemini API Key in the sidebar to start.")