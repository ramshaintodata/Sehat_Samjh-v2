import streamlit as st
import pdfplumber
from groq import Groq
from gtts import gTTS
import os
import base64

# --- PAGE SETTINGS AND CONFIGURATION ---
st.set_page_config(
    page_title="Sehat Samajh",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM CSS FOR UI POLISH & URDU FONTS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;700&display=swap');
    
    .main {
        background-color: #f8f9fa;
    }
    h1 {
        color: #2c3e50;
        font-family: 'Helvetica', sans-serif;
    }
    .stButton>button {
        background-color: #008080;
        color: white;
        border-radius: 10px;
        width: 100%;
        border: none;
    }
    .stButton>button:hover {
        background-color: #006666;
        color: white;
    }
    /* Urdu Text Styling */
    .urdu-text {
        font-family: 'Noto Nastaliq Urdu', serif;
        direction: rtl;
        text-align: right;
        font-size: 20px;
        line-height: 1.8;
        color: #2c3e50;
        background-color: #ffffff;
        padding: 15px;
        border-radius: 10px;
        border-right: 5px solid #008080;
        box-shadow: 0 2px 5px rgba(0,0,0,0.05);
    }
    /* English Text Styling */
    .english-text {
        font-family: 'Segoe UI', sans-serif;
        font-size: 16px;
        line-height: 1.6;
        color: #2c3e50;
        background-color: #ffffff;
        padding: 15px;
        border-radius: 10px;
        border-left: 5px solid #008080;
        box-shadow: 0 2px 5px rgba(0,0,0,0.05);
    }
    .report-header {
        background-color: #e0f2f1;
        padding: 10px;
        border-radius: 5px;
        margin-bottom: 10px;
        font-weight: bold;
        color: #004d40;
    }
</style>
""", unsafe_allow_html=True)

# --- HELPER FUNCTIONS ---

def extract_text_from_pdf(file):
    """Extracts text from uploaded PDF using pdfplumber"""
    try:
        with pdfplumber.open(file) as pdf:
            text = ""
            for page in pdf.pages:
                text += page.extract_text() or ""
        return text
    except Exception as e:
        return f"Error reading PDF: {e}"

def analyze_with_groq(text, api_key):
    """Sends text to Groq API for simplification and translation"""
    client = Groq(api_key=api_key)
    
    # Prompt Engineering: Asking for structured output with separators
    system_prompt = """
    You are 'Sehat Samajh', an expert medical AI assistant for Pakistan. 
    Your task is to explain medical reports to a layman.
    
    RULES:
    1. Analyze the medical text provided.
    2. Create a response in two distinct parts separated by '|||'.
    3. PART 1: English Simplification. Use simple terms. Structure: 'Summary', 'Key Findings' (Bullet points), 'Advice'.
    4. PART 2: Urdu Translation. Translate the EXACT same summary and findings into easy Urdu.
    5. Be empathetic but factual.
    6. Do not mention you are an AI, just give the report.
    """
    
    try:
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile", # High quality model
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Here is the medical report content:\n{text[:4000]}"} # Limit chars for speed
            ],
            temperature=0.3,
            max_tokens=1500
        )
        return completion.choices[0].message.content
    except Exception as e:
        return f"API Error: {e}"

def generate_audio(text, lang='ur'):
    """Generates TTS audio file"""
    try:
        tts = gTTS(text=text, lang=lang)
        filename = "temp_audio.mp3"
        tts.save(filename)
        return filename
    except Exception as e:
        return None

# --- SIDEBAR ---
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/3063/3063176.png", width=80)
    st.title("Sehat Samajh")
    st.markdown("**Settings**")
    
    # CHECK FOR SECRETS
    if "GROQ_API_KEY" in st.secrets:
        st.success("✅ API Key loaded securely")
        api_key = st.secrets["GROQ_API_KEY"]
    else:
        api_key = st.text_input("Enter Groq API Key:", type="password")
        
    st.info("💡 **Tip:** Upload a Lab Report...")
    # ... rest of sidebar ...

# --- MAIN APP ---
st.title("🩺 Medical Report Simplifier")
st.markdown("### Upload your lab report below:")

uploaded_file = st.file_uploader("Choose a PDF file", type="pdf")

if uploaded_file:
    if not api_key:
        st.warning("⚠️ Please enter your Groq API Key in the sidebar to proceed.")
    else:
        # 1. Extract Text
        with st.spinner("📄 Reading PDF..."):
            raw_text = extract_text_from_pdf(uploaded_file)
        
        if len(raw_text) < 50:
            st.error("Could not extract enough text. Please ensure the PDF is clear and not an image scan.")
        else:
            # Show a snippet of raw text (Privacy/Debug view)
            with st.expander("View Extracted Raw Data"):
                st.text(raw_text[:1000] + "...")

            # 2. Analyze with AI
            if st.button("🚀 Simplify Report / رپورٹ آسان بنائیں"):
                with st.spinner("🤖 AI is analyzing results & translating..."):
                    response = analyze_with_groq(raw_text, api_key)
                
                # Logic to split English and Urdu (based on our prompt separator)
                if "|||" in response:
                    english_part, urdu_part = response.split("|||")
                else:
                    # Fallback if AI messes up formatting
                    english_part = response
                    urdu_part = "Translation unavailable. Please try again."

                # 3. Display Results
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("<div class='report-header'>🇬🇧 English Explanation</div>", unsafe_allow_html=True)
                    st.markdown(f"<div class='english-text'>{english_part}</div>", unsafe_allow_html=True)
                
                with col2:
                    st.markdown("<div class='report-header'>🇵🇰 Urdu Translation</div>", unsafe_allow_html=True)
                    st.markdown(f"<div class='urdu-text'>{urdu_part}</div>", unsafe_allow_html=True)
                    
                    # 4. Audio Generation (Focusing on Urdu for impact)
                    st.markdown("---")
                    st.markdown("**🔊 Listen to Report (Urdu):**")
                    if st.button("▶️ Play Audio"):
                        with st.spinner("Generating Audio..."):
                            # Clean up markdown symbols for better audio
                            clean_urdu = urdu_part.replace("*", "").replace("#", "").replace("-", "")
                            audio_file = generate_audio(clean_urdu, lang='ur')
                            if audio_file:
                                st.audio(audio_file)
                                os.remove(audio_file) # Cleanup