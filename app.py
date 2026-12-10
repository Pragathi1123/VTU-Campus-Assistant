import os
import re
import io
import uuid
import sqlite3
import json
import urllib.parse
import urllib.request
from pathlib import Path

import fitz
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from fpdf import FPDF

from auth import authentication_page, logout_student
from database import save_activity, get_student_history


# =========================================================
# 1. PAGE CONFIGURATION AND GEMINI CONNECTION
# =========================================================

st.set_page_config(
    page_title="VTU Campus Knowledge Assistant",
    page_icon="🎓",
    layout="wide"
)


# =========================================================
# GLOBAL UI / UX THEME
# =========================================================
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');

    :root {
        --vtu-bg: #080f1e;
        --vtu-surface: #111d32;
        --vtu-surface-2: #172640;
        --vtu-ink: #edf4ff;
        --vtu-muted: #a5b5cf;
        --vtu-blue: #6487ff;
        --vtu-cyan: #39d6d0;
        --vtu-border: rgba(148, 174, 216, .17);
    }

    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp {
        background:
            radial-gradient(ellipse at 12% 0%, rgba(65, 103, 210, .20), transparent 34%),
            radial-gradient(ellipse at 92% 8%, rgba(24, 184, 190, .13), transparent 30%),
            linear-gradient(145deg, #080f1e 0%, #0b1426 52%, #0a1728 100%);
        color: var(--vtu-ink);
    }
    [data-testid="stHeader"] { background: rgba(8, 15, 30, .72); }
    [data-testid="stToolbar"] { right: 1rem; }
    [data-testid="stAppViewContainer"] { background: transparent; }
    .block-container { max-width: 1440px; padding-top: 2rem; padding-bottom: 3rem; }

    h1, h2, h3, h4, h5, h6 {
        font-family: 'Manrope', sans-serif !important;
        color: #f1f6ff !important;
        letter-spacing: -.025em;
    }
    h1 { font-weight: 800 !important; }
    h2, h3 { font-weight: 750 !important; }
    p, label, .stCaption, [data-testid="stMarkdownContainer"] { color: var(--vtu-muted); }
    [data-testid="stMarkdownContainer"] strong { color: #f1f6ff; }
    a { color: #83a5ff !important; }
    hr { border-color: var(--vtu-border) !important; }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0c1730 0%, #102342 58%, #10364a 100%);
        border-right: 1px solid rgba(148, 174, 216, .14);
    }
    [data-testid="stSidebar"] * { color: #edf4ff !important; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #b9c9e3 !important; }
    [data-testid="stSidebar"] button {
        border: 1px solid rgba(190, 210, 245, .20) !important;
        background: rgba(255,255,255,.07) !important;
        border-radius: 12px !important;
    }
    [data-testid="stSidebar"] button:hover { background: rgba(255,255,255,.14) !important; border-color: rgba(117,151,255,.6) !important; }

    [data-testid="stTabs"] [role="tablist"] {
        gap: 8px; border: 1px solid var(--vtu-border);
        padding: 8px; background: rgba(17, 29, 50, .88);
        border-radius: 16px; box-shadow: 0 12px 30px rgba(0,0,0,.15);
    }
    [data-testid="stTabs"] button[role="tab"] {
        border-radius: 11px; padding: 10px 15px; font-weight: 700;
        color: #b5c4dc; transition: all .18s ease;
    }
    [data-testid="stTabs"] button[role="tab"]:hover { background: rgba(100,135,255,.12); color: #fff; }
    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color: #fff !important;
        background: linear-gradient(110deg, #4268e8, #637fff);
        box-shadow: 0 5px 16px rgba(65,101,230,.28);
    }
    [data-testid="stTabs"] [data-baseweb="tab-highlight"] { background: transparent; }

    [data-testid="stVerticalBlockBorderWrapper"] {
        border: 1px solid var(--vtu-border) !important;
        border-radius: 18px !important;
        background: linear-gradient(145deg, rgba(23,38,64,.96), rgba(16,29,50,.96)) !important;
        box-shadow: 0 12px 30px rgba(0,0,0,.16);
    }
    [data-testid="stExpander"] {
        border: 1px solid var(--vtu-border) !important;
        border-radius: 14px !important;
        background: rgba(17,29,50,.92) !important;
        overflow: hidden;
    }
    [data-testid="stExpander"] summary { color: #eaf1ff !important; font-weight: 700; }
    [data-testid="stExpander"] summary:hover { color: #91adff !important; }

    .stButton > button, .stDownloadButton > button,
    [data-testid="stFormSubmitButton"] > button {
        border-radius: 12px !important; border: 1px solid rgba(145,171,220,.25) !important;
        min-height: 2.65rem; font-weight: 700 !important;
        color: #eaf1ff !important; background: #1a2b49 !important;
        transition: transform .15s ease, box-shadow .15s ease, background .15s ease;
        box-shadow: 0 4px 14px rgba(0,0,0,.15);
    }
    .stButton > button[kind="primary"],
    [data-testid="stFormSubmitButton"] > button[kind="primary"] {
        background: linear-gradient(110deg, #4268e8, #637fff) !important;
        border: 0 !important; color: white !important;
        box-shadow: 0 7px 20px rgba(65,101,230,.25);
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        transform: translateY(-1px); box-shadow: 0 8px 22px rgba(0,0,0,.25);
        border-color: #7898ff !important; background-color: #24395e !important;
    }
    .stButton > button[kind="primary"]:hover { background: linear-gradient(110deg, #5278fa, #7690ff) !important; }

    [data-baseweb="input"] > div, [data-baseweb="select"] > div,
    [data-testid="stTextArea"] textarea, [data-testid="stFileUploader"] section {
        border-radius: 12px !important; border: 1px solid rgba(145,171,220,.25) !important;
        background: #101d32 !important; color: #edf4ff !important;
    }
    [data-baseweb="input"] input, [data-baseweb="select"] *,
    [data-testid="stTextArea"] textarea { color: #edf4ff !important; }
    [data-baseweb="input"] input::placeholder, [data-testid="stTextArea"] textarea::placeholder { color: #8193b0 !important; }
    [data-baseweb="input"] > div:focus-within,
    [data-baseweb="select"] > div:focus-within,
    [data-testid="stTextArea"] textarea:focus {
        border-color: #718fff !important; box-shadow: 0 0 0 3px rgba(100,135,255,.15) !important;
    }
    [data-baseweb="popover"] [role="listbox"], [data-baseweb="menu"] {
        background: #172640 !important; border: 1px solid var(--vtu-border) !important;
    }
    [data-baseweb="popover"] [role="option"] { color: #edf4ff !important; }
    [data-baseweb="popover"] [role="option"]:hover { background: #263d63 !important; }
    [data-testid="stFileUploader"] section { background: rgba(16,29,50,.8) !important; }
    [data-testid="stFileUploader"] section small, [data-testid="stFileUploader"] section span { color: #b7c7df !important; }

    [data-testid="stAlert"] { border-radius: 13px; background: rgba(25,42,68,.92) !important; color: #eaf1ff !important; }
    [data-testid="stMetric"] {
        background: linear-gradient(145deg, #192b49, #12213a);
        border: 1px solid var(--vtu-border); border-radius: 15px; padding: 15px 17px;
    }
    [data-testid="stMetricLabel"] { color: #aebfda !important; }
    [data-testid="stMetricValue"] { color: #f2f6ff !important; }
    [data-testid="stImage"] img { border-radius: 14px; }
    [data-testid="stVideo"] { border-radius: 15px; overflow: hidden; }
    [data-testid="stDataFrame"], [data-testid="stTable"] { border: 1px solid var(--vtu-border); border-radius: 12px; overflow: hidden; }
    [data-testid="stProgress"] > div > div { background: linear-gradient(90deg, #4268e8, #39d6d0); }
    [data-testid="stCheckbox"] label, [data-testid="stRadio"] label { color: #dce7fa !important; }

    .vtu-hero {
        position: relative; overflow: hidden; padding: 32px 34px; margin: 0 0 25px 0;
        border-radius: 24px; color: white;
        background: linear-gradient(115deg, #14264d 0%, #294f9a 52%, #087f88 100%);
        border: 1px solid rgba(190,220,255,.17);
        box-shadow: 0 18px 45px rgba(0,0,0,.25);
    }
    .vtu-hero:after {
        content: ''; position: absolute; width: 250px; height: 250px;
        right: -55px; top: -105px; border-radius: 50%;
        border: 1px solid rgba(255,255,255,.20);
        box-shadow: 0 0 0 28px rgba(255,255,255,.045), 0 0 0 58px rgba(255,255,255,.03);
    }
    .vtu-eyebrow { font-size: 11px; font-weight: 800; letter-spacing: .16em; text-transform: uppercase; color: #a9e9ff; margin-bottom: 9px; }
    .vtu-hero h1 { color: #fff !important; font-size: clamp(25px, 3vw, 38px); margin: 0 0 8px 0; }
    .vtu-hero p { color: #e0edff !important; margin: 0; font-size: 15px; max-width: 720px; }
    .vtu-role-pill {
        display: inline-block; margin-top: 17px; padding: 6px 11px;
        border: 1px solid rgba(255,255,255,.28); border-radius: 30px;
        background: rgba(255,255,255,.12); color: #fff;
        font-size: 12px; font-weight: 700;
    }
    .vtu-section-note { color: #91a4c2; font-size: 13px; margin-top: -8px; margin-bottom: 14px; }
    @media (max-width: 760px) {
        .block-container { padding: 1rem .8rem 2rem; }
        .vtu-hero { padding: 23px 20px; border-radius: 17px; }
        [data-testid="stTabs"] [role="tablist"] { gap: 3px; overflow-x: auto; }
        [data-testid="stTabs"] button[role="tab"] { padding: 8px 10px; font-size: 12px; }
    }
    </style>
    """,
    unsafe_allow_html=True
)

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-3.5-flash-lite"

if not API_KEY or API_KEY == "YOUR_GEMINI_API_KEY":
    st.error(
        "Gemini API key is missing. Add your valid GEMINI_API_KEY "
        "to the .env file and restart the app."
    )
    st.stop()

try:
    client = genai.Client(
        api_key=API_KEY,
        http_options=types.HttpOptions(timeout=90000)
    )
except Exception as error:
    st.error(f"Could not initialize Gemini: {error}")
    st.stop()

os.makedirs("shared_resources", exist_ok=True)
os.makedirs("student_data", exist_ok=True)


# =========================================================
# 2. ACADEMIC OPTIONS
# =========================================================

YEAR_SEMESTERS = {
    "1st Year": ["1st Semester", "2nd Semester"],
    "2nd Year": ["3rd Semester", "4th Semester"],
    "3rd Year": ["5th Semester", "6th Semester"],
    "4th Year": ["7th Semester", "8th Semester"]
}

BRANCHES = [
    "CSE", "ISE", "ECE", "EEE", "Mechanical",
    "Civil", "AI & ML", "Other"
]

SCHEMES = [
    "2022 Scheme", "2021 Scheme", "2018 Scheme", "Other"
]


# =========================================================
# 3. COMMON HELPER FUNCTIONS
# =========================================================

def safe_name(name):
    """Convert a name into a safe folder/file name."""
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "_", str(name).strip())
    return cleaned or "unnamed"


def get_student_folder(user_id):
    folder = os.path.join("student_data", safe_name(user_id))
    os.makedirs(folder, exist_ok=True)
    return folder


def get_resource_folder(year, semester, branch, scheme, subject, user=None):
    """
    Admin uploads go into shared_resources.
    Student uploads go into that student's private folder.
    """
    if user and user.get("role") == "student":
        base_folder = get_student_folder(user["user_id"])
    else:
        base_folder = "shared_resources"

    return os.path.join(
        base_folder,
        safe_name(year),
        safe_name(semester),
        safe_name(branch),
        safe_name(scheme),
        safe_name(subject)
    )


def read_pdf_or_text(path):
    """Read text from a PDF or TXT file."""
    extension = Path(path).suffix.lower()

    try:
        if extension == ".pdf":
            with fitz.open(path) as document:
                return "\n".join(page.get_text() for page in document)

        if extension == ".txt":
            with open(path, "r", encoding="utf-8", errors="ignore") as file:
                return file.read()

    except Exception:
        return ""

    return ""


def extract_uploaded_pdf_text(uploaded_file):
    """Extract selectable text from an uploaded PDF."""
    try:
        with fitz.open(
            stream=uploaded_file.getvalue(),
            filetype="pdf"
        ) as document:
            return "\n".join(page.get_text() for page in document)
    except Exception:
        return ""


def is_diagram_question(question):
    """Return True when the user explicitly asks for a visual/diagram."""
    words = (question or "").lower()
    triggers = (
        "diagram", "draw", "figure", "architecture", "flowchart",
        "block diagram", "neat sketch", "illustration", "with sketch"
    )
    return any(term in words for term in triggers)


def get_academic_context(
    question,
    year=None,
    semester=None,
    branch=None,
    scheme=None,
    subject=None,
    user=None
):
    """Search textbook text first; render only the best two pages if needed."""
    if not user:
        return {"text": "", "pages": []}

    if user.get("role") == "admin":
        roots = [Path("shared_resources")]
    elif user.get("role") == "student":
        if not all([year, semester, branch, scheme, subject]):
            return {"text": "", "pages": []}
        # Students first download a common admin resource and upload it to
        # their own private library. AI answers are grounded only in that
        # student's private copy, never another student's files.
        roots = [
            Path(get_resource_folder(year, semester, branch, scheme, subject, user=user))
        ]
    else:
        return {"text": "", "pages": []}

    resource_files = []
    for root in roots:
        if root.exists():
            resource_files.extend(
                path for path in root.rglob("*")
                if path.is_file() and path.suffix.lower() in {".pdf", ".txt"}
            )

    # Remove common question words so generic words such as "explain" and
    # "with" do not make unrelated pages look relevant.
    stop_words = {
        "the", "and", "for", "with", "from", "what", "when", "where",
        "which", "who", "why", "how", "explain", "describe", "draw",
        "neat", "diagram", "figure", "show", "give", "write", "about",
        "into", "that", "this", "are", "was", "were", "you", "your"
    }
    question_words = {
        word for word in re.findall(r"[a-z0-9]+", (question or "").lower())
        if len(word) > 2 and word not in stop_words
    }
    ranked_chunks = []
    ranked_pdf_pages = []

    for file_path in resource_files:
        if file_path.suffix.lower() == ".pdf":
            try:
                with fitz.open(file_path) as document:
                    for page_index, page in enumerate(document):
                        page_text = page.get_text("text") or ""
                        if not page_text.strip():
                            continue
                        page_words = set(re.findall(r"[a-z0-9]+", page_text.lower()))
                        score = len(question_words.intersection(page_words))
                        if score <= 0:
                            continue

                        source_label = f"[Source: {file_path.name}, PDF page {page_index + 1}]"
                        ranked_chunks.append((score, f"{source_label}\n{page_text[:2800]}"))
                        ranked_pdf_pages.append({
                            "score": score,
                            "path": file_path,
                            "filename": file_path.name,
                            "page_number": page_index + 1
                        })
            except Exception:
                continue

        elif file_path.suffix.lower() == ".txt":
            try:
                text_content = file_path.read_text(encoding="utf-8", errors="ignore")
                chunks = [
                    text_content[i:i + 1500]
                    for i in range(0, len(text_content), 1200)
                ]
                for chunk in chunks:
                    words = set(re.findall(r"[a-z0-9]+", chunk.lower()))
                    score = len(question_words.intersection(words))
                    if score > 0:
                        ranked_chunks.append((score, f"[Source: {file_path.name}]\n{chunk}"))
            except Exception:
                continue

    ranked_chunks.sort(key=lambda item: item[0], reverse=True)
    # Keep only a compact context so the model request stays manageable.
    selected_text = "\n\n".join(chunk for _, chunk in ranked_chunks[:4])[:10000]

    selected_pages = []
    if is_diagram_question(question):
        ranked_pdf_pages.sort(key=lambda item: item["score"], reverse=True)
        seen = set()
        # IMPORTANT: render only the two highest-ranked pages, not every page.
        for item in ranked_pdf_pages:
            identity = (str(item["path"]), item["page_number"])
            if identity in seen:
                continue
            seen.add(identity)
            try:
                with fitz.open(item["path"]) as document:
                    page = document.load_page(item["page_number"] - 1)
                    pix = page.get_pixmap(matrix=fitz.Matrix(1.0, 1.0), alpha=False)
                    selected_pages.append({
                        "score": item["score"],
                        "filename": item["filename"],
                        "page_number": item["page_number"],
                        "image": pix.tobytes("jpeg")
                    })
            except Exception:
                continue
            if len(selected_pages) >= 2:
                break

    return {"text": selected_text, "pages": selected_pages}

def ask_gemini(prompt, context=None):
    """Generate an answer using retrieved textbook text and page images."""
    if isinstance(context, dict):
        context_text = context.get("text", "")
        context_pages = context.get("pages", [])
    else:
        context_text = context or ""
        context_pages = []

    academic_details = st.session_state.get("academic_details", "")

    final_prompt = f"""
You are an expert VTU engineering academic assistant.

Selected academic details:
{academic_details if academic_details else "Administrator mode: use the relevant available shared resources."}

Use the supplied textbook content as the primary source whenever relevant.
If textbook page images are supplied, inspect them for diagrams, labels,
flowcharts, architectures, graphs and illustrations. When the question asks
for a diagram, explain the relevant textbook diagram and refer to the supplied
page. Do not claim a diagram is from a textbook unless it is visible in the
supplied page image. If no relevant textbook diagram is supplied, say so and
you may provide a clearly labelled simple text diagram if useful.

TEXTBOOK TEXT:
{context_text if context_text else "No matching textbook passage was found. Answer using general engineering knowledge and clearly state that no matching uploaded textbook passage was available."}

USER REQUEST:
{prompt}

Instructions:
1. Give accurate, clear and well-structured answers.
2. Do not claim information came from a textbook unless it appears in the supplied text or page image.
3. If supplied material is insufficient, say so clearly.
4. Use simple language when an easy explanation is requested.
5. Use headings, numbered points and examples where appropriate.
6. If a diagram is relevant, explain its components and working step by step.
"""

    try:
        contents = [types.Part.from_text(text=final_prompt)]
        for page in context_pages:
            contents.append(
                types.Part.from_text(
                    text=(
                        f"Relevant textbook page image: {page['filename']}, "
                        f"PDF page {page['page_number']}."
                    )
                )
            )
            contents.append(
                types.Part.from_bytes(
                    data=page["image"],
                    mime_type="image/jpeg"
                )
            )

        response = client.models.generate_content(
            model=MODEL,
            contents=contents
        )
        answer = getattr(response, "text", None)

        if answer and answer.strip():
            return answer.strip()

        return "Gemini did not return any text. Please try again."

    except Exception as error:
        return (
            "I couldn't generate an answer from Gemini.\n\n"
            f"Error details: {error}\n\n"
            "Check your internet connection, Gemini API key, model access "
            "and API quota, then try again."
        )

@st.cache_data(ttl=3600, show_spinner=False)
def search_youtube_videos(topic, api_key):
    """Find up to three relevant educational YouTube videos."""
    if not api_key:
        return []

    query = f"{topic} engineering educational explanation tutorial"
    params = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "videoEmbeddable": "true",
        "maxResults": 3,
        "safeSearch": "moderate",
        "key": api_key
    }
    url = (
        "https://www.googleapis.com/youtube/v3/search?"
        + urllib.parse.urlencode(params)
    )

    try:
        request = urllib.request.Request(
            url, headers={"Accept": "application/json"}
        )
        with urllib.request.urlopen(request, timeout=12) as response:
            payload = json.loads(response.read().decode("utf-8"))

        videos = []
        for item in payload.get("items", []):
            video_id = item.get("id", {}).get("videoId")
            snippet = item.get("snippet", {})
            if not video_id:
                continue
            videos.append({
                "video_id": video_id,
                "title": snippet.get("title", "YouTube educational video"),
                "channel": snippet.get("channelTitle", "YouTube channel")
            })
        return videos
    except Exception:
        # YouTube errors must not prevent the AI answer from appearing.
        return []


def show_youtube_videos(videos, heading="🎥 Related Educational Videos"):
    """Display recommended YouTube videos with playable embeds."""
    if not videos:
        st.info(
            "No related videos were found right now. "
            "Your generated answer is still available above."
        )
        return

    st.subheader(heading)
    st.caption(
        "These videos are suggested as additional learning resources. "
        "They are not part of the uploaded textbook."
    )
    for index, video in enumerate(videos, start=1):
        st.markdown(f"**{index}. {video['title']}**")
        st.caption(f"Channel: {video['channel']}")
        st.video(f"https://www.youtube.com/watch?v={video['video_id']}")


def create_pdf(text):
    """Create a robust downloadable PDF with safe wrapping and page breaks."""
    pdf = FPDF(format="A4")
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Arial", size=11)

    # Core Arial font is Latin-1 only. Replace unsupported symbols safely.
    safe_text = str(text).encode("latin-1", errors="replace").decode("latin-1")

    for line in safe_text.splitlines():
        # Reset x-position before each multi_cell call. Using the explicit
        # effective page width prevents the cursor-at-right-margin exception.
        pdf.set_x(pdf.l_margin)
        if not line.strip():
            pdf.ln(4)
        else:
            pdf.multi_cell(
                w=pdf.epw,
                h=7,
                text=line,
                new_x="LMARGIN",
                new_y="NEXT"
            )

    return bytes(pdf.output())

def save_user_activity(user, activity, title, content):
    save_activity(
        user["user_id"],
        activity,
        title,
        content
    )


def delete_one_history_item(user_id, history_id):
    """Delete one history record, but only when it belongs to this user."""
    database_path = Path("app_data.db")
    if not database_path.exists():
        return False

    with sqlite3.connect(database_path) as connection:
        cursor = connection.execute(
            "DELETE FROM activity_history WHERE id = ? AND user_id = ?",
            (int(history_id), str(user_id))
        )
        return cursor.rowcount > 0


def delete_all_user_history(user_id):
    """Delete all activity history for the signed-in user only."""
    database_path = Path("app_data.db")
    if not database_path.exists():
        return 0

    with sqlite3.connect(database_path) as connection:
        cursor = connection.execute(
            "DELETE FROM activity_history WHERE user_id = ?",
            (str(user_id),)
        )
        return cursor.rowcount


def upload_resource(uploaded_file, year, semester, branch, scheme, subject, user=None):
    folder = get_resource_folder(
        year, semester, branch, scheme, subject, user=user
    )
    os.makedirs(folder, exist_ok=True)

    original_name = safe_name(Path(uploaded_file.name).stem)
    extension = Path(uploaded_file.name).suffix.lower()
    filename = f"{uuid.uuid4().hex}_{original_name}{extension}"
    file_path = os.path.join(folder, filename)

    with open(file_path, "wb") as file:
        file.write(uploaded_file.getvalue())

    return file_path


def list_admin_resources():
    """Return metadata and paths for all common admin-uploaded resources."""
    resources = []
    root_folder = Path("shared_resources")

    if not root_folder.exists():
        return resources

    for file_path in root_folder.rglob("*"):
        if not file_path.is_file():
            continue

        if file_path.suffix.lower() not in [".pdf", ".txt"]:
            continue

        try:
            relative = file_path.relative_to(root_folder)
            parts = relative.parts

            # Expected path:
            # year / semester / branch / scheme / subject / filename
            if len(parts) < 6:
                continue

            year, semester, branch, scheme, subject = parts[:5]
            stored_filename = parts[-1]
            display_name = stored_filename

            # Remove the generated UUID prefix for display.
            if "_" in stored_filename:
                display_name = stored_filename.split("_", 1)[1]

            resources.append({
                "year": year.replace("_", " "),
                "semester": semester.replace("_", " "),
                "branch": branch.replace("_", " "),
                "scheme": scheme.replace("_", " "),
                "subject": subject.replace("_", " "),
                "filename": display_name,
                "path": str(file_path),
                "extension": file_path.suffix.lower()
            })

        except (OSError, ValueError):
            continue

    resources.sort(
        key=lambda item: (
            item["year"],
            item["semester"],
            item["branch"],
            item["subject"],
            item["filename"]
        )
    )
    return resources


def list_student_private_resources(user, year=None, semester=None, branch=None, scheme=None):
    """List only the currently logged-in student's private files."""
    resources = []
    root_folder = Path(get_student_folder(user["user_id"]))
    if not root_folder.exists():
        return resources

    for file_path in root_folder.rglob("*"):
        if not file_path.is_file() or file_path.suffix.lower() not in {".pdf", ".txt"}:
            continue
        try:
            relative = file_path.relative_to(root_folder)
            parts = relative.parts
            if len(parts) < 6:
                continue
            file_year, file_semester, file_branch, file_scheme, file_subject = parts[:5]
            if year and file_year != safe_name(year):
                continue
            if semester and file_semester != safe_name(semester):
                continue
            if branch and file_branch != safe_name(branch):
                continue
            if scheme and file_scheme != safe_name(scheme):
                continue
            stored_name = parts[-1]
            display_name = stored_name.split("_", 1)[1] if "_" in stored_name else stored_name
            resources.append({
                "year": file_year.replace("_", " "),
                "semester": file_semester.replace("_", " "),
                "branch": file_branch.replace("_", " "),
                "scheme": file_scheme.replace("_", " "),
                "subject": file_subject.replace("_", " "),
                "filename": display_name,
                "path": str(file_path),
                "extension": file_path.suffix.lower()
            })
        except (OSError, ValueError):
            continue
    resources.sort(key=lambda item: (item["subject"], item["filename"]))
    return resources


def student_academic_details_valid():
    """Student-only academic selection validation."""
    if role != "student":
        return True

    return bool(
        selected_year
        and selected_semester
        and selected_branch
        and selected_scheme
        and (selected_subject or "").strip()
    )


def show_generation_error_or_answer(answer, heading="Generated Answer"):
    if answer.startswith("I couldn't generate an answer") or answer.startswith("Gemini did not return"):
        st.error(answer)
    else:
        st.subheader(heading)
        st.markdown(answer)


def show_textbook_pages(pages):
    """Display actual textbook pages retrieved for the generated answer."""
    if not pages:
        return

    st.subheader("📖 Relevant Textbook Diagram / Page")
    st.caption(
        "These are actual pages retrieved from the uploaded textbook. "
        "A diagram is shown only when it appears on a relevant retrieved page."
    )
    for page in pages:
        st.image(
            page["image"],
            caption=f"{page['filename']} — PDF page {page['page_number']}",
            use_container_width=True
        )


# =========================================================
# 4. LOGIN
# =========================================================

if not authentication_page():
    st.stop()

user = st.session_state.user
role = user["role"]

# Streamlit session_state can survive logout/login in the same browser session.
# Clear generated content whenever a different account enters this session.
current_user_id = str(user["user_id"])
previous_user_id = st.session_state.get("_active_user_id")

if previous_user_id != current_user_id:
    account_specific_keys = [
        "last_doubt", "exam_answer", "evaluation_report", "generated_notes",
        "last_doubt_pages", "exam_answer_pages", "evaluation_pages",
        "last_doubt_videos", "exam_answer_videos",
        "generated_notes_pages", "exam_answer_pdf", "evaluation_pdf",
        "generated_notes_pdf", "academic_details", "academic_subject",
        "doubt_question", "exam_question", "notes_topic",
        "history_filter", "confirm_clear_my_history"
    ]
    for state_key in account_specific_keys:
        st.session_state.pop(state_key, None)
    st.session_state["_active_user_id"] = current_user_id


# =========================================================
# 5. SIDEBAR
# =========================================================

with st.sidebar:
    st.markdown(
        """
        <div style="padding:8px 2px 16px 2px;">
            <div style="font-size:30px; margin-bottom:5px;">🎓</div>
            <div style="font-family:Manrope,sans-serif;font-size:20px;font-weight:800;line-height:1.2;color:#ffffff;">VTU Campus</div>
            <div style="font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:#9fb6dc;margin-top:3px;">Knowledge Assistant</div>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.markdown(f"**Welcome, {user['name']}**")
    st.caption(f"{role.capitalize()} workspace")
    st.divider()

    if st.button("Logout", use_container_width=True):
        for state_key in [
            "last_doubt", "exam_answer", "evaluation_report", "generated_notes",
            "last_doubt_pages", "exam_answer_pages", "evaluation_pages",
            "last_doubt_videos", "exam_answer_videos",
            "generated_notes_pages", "exam_answer_pdf", "evaluation_pdf",
            "generated_notes_pdf", "_active_user_id",
            "history_filter", "confirm_clear_my_history"
        ]:
            st.session_state.pop(state_key, None)
        logout_student()
        st.rerun()


# =========================================================
# 6. DASHBOARD HEADER
# =========================================================

dashboard_role = "Administrator Workspace" if role == "admin" else "Student Learning Workspace"
st.markdown(
    f"""
    <section class="vtu-hero">
        <div class="vtu-eyebrow">VTU • AI-POWERED LEARNING</div>
        <h1>VTU Campus Knowledge Assistant</h1>
        <p>Your academic companion for textbook-based learning, exam preparation, answer evaluation and personalised study resources.</p>
        <span class="vtu-role-pill">✦ {dashboard_role}</span>
    </section>
    """,
    unsafe_allow_html=True
)


# =========================================================
# 7. STUDENT PROFILE AND ACADEMIC DETAILS
# =========================================================

selected_year = None
selected_semester = None
selected_branch = None
selected_scheme = None
selected_subject = None

if role == "student":
    st.subheader("👤 Your Student Profile")
    st.markdown('<div class="vtu-section-note">Your account and academic information used to personalise textbook-based answers.</div>', unsafe_allow_html=True)
    with st.container(border=True):
        profile_col1, profile_col2, profile_col3 = st.columns([1, 2, 2])
        with profile_col1:
            initials = "".join(part[0].upper() for part in user.get("name", "Student").split()[:2]) or "S"
            st.markdown(f"<div style='font-size:48px;text-align:center'>🎓</div><div style='text-align:center;font-weight:700'>{initials}</div>", unsafe_allow_html=True)
        with profile_col2:
            st.markdown(f"**{user.get('name', 'Student')}**")
            st.caption("Student Account")
        with profile_col3:
            st.write(user.get("email", "Email not available"))
            st.caption("Registered email")

    st.subheader("🎓 Academic Details")
    st.markdown('<div class="vtu-section-note">Choose your current VTU year, semester, branch and scheme.</div>', unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        selected_year = st.selectbox("Engineering Year", list(YEAR_SEMESTERS.keys()), key="academic_year")
    with col2:
        available_semesters = YEAR_SEMESTERS[selected_year]
        if st.session_state.get("academic_semester") not in available_semesters:
            st.session_state["academic_semester"] = available_semesters[0]
        selected_semester = st.selectbox("Semester", available_semesters, key="academic_semester")

    col3, col4 = st.columns(2)
    with col3:
        selected_branch = st.selectbox("Branch", BRANCHES, key="academic_branch")
    with col4:
        selected_scheme = st.selectbox("VTU Scheme", SCHEMES, key="academic_scheme")

    st.session_state["academic_details"] = (
        f"{selected_year}, {selected_semester}, {selected_branch}, {selected_scheme}"
    )
    st.info(f"Selected: {selected_year} | {selected_semester} | {selected_branch} | {selected_scheme}")
else:
    st.session_state["academic_details"] = ""


# =========================================================
# 8. ADMIN COMMON RESOURCE UPLOAD
# =========================================================

if role == "admin":
    st.divider()
    st.header("📚 Admin Textbook Management")
    st.write("Upload common textbooks and notes that students can access.")

    admin_col1, admin_col2 = st.columns(2)

    with admin_col1:
        admin_year = st.selectbox(
            "Select Engineering Year",
            list(YEAR_SEMESTERS.keys()),
            key="admin_year"
        )

    with admin_col2:
        admin_semesters = YEAR_SEMESTERS[admin_year]

        if st.session_state.get("admin_semester") not in admin_semesters:
            st.session_state["admin_semester"] = admin_semesters[0]

        admin_semester = st.selectbox(
            "Select Semester",
            admin_semesters,
            key="admin_semester"
        )

    admin_col3, admin_col4 = st.columns(2)

    with admin_col3:
        admin_branch = st.selectbox(
            "Select Branch",
            BRANCHES,
            key="admin_branch"
        )

    with admin_col4:
        admin_scheme = st.selectbox(
            "Select VTU Scheme",
            SCHEMES,
            key="admin_scheme"
        )

    admin_subject = st.text_input(
        "Enter Subject Name",
        key="admin_subject"
    )

    admin_file = st.file_uploader(
        "Upload Textbook or Notes (PDF/TXT)",
        type=["pdf", "txt"],
        key="admin_file"
    )

    if st.button("Upload Common Resource", type="primary"):
        if not admin_subject.strip():
            st.warning("Enter the subject name.")
        elif admin_file is None:
            st.warning("Select a PDF or TXT document.")
        else:
            saved_path = upload_resource(
                admin_file,
                admin_year,
                admin_semester,
                admin_branch,
                admin_scheme,
                admin_subject
            )
            st.success(
                f"Uploaded successfully for {admin_year} - "
                f"{admin_semester} - {admin_subject}."
            )
            st.caption(f"Saved file: {Path(saved_path).name}")

    st.divider()
    st.subheader("🗂️ Manage Uploaded Common Resources")
    st.caption("Review previously uploaded books and delete duplicate or outdated copies.")
    managed_resources = list_admin_resources()
    if not managed_resources:
        st.info("No common resources have been uploaded yet.")
    else:
        for resource_index, resource in enumerate(managed_resources):
            with st.expander(f"📘 {resource['subject']} — {resource['filename']} | {resource['year']} · {resource['semester']}"):
                st.write(f"**Branch:** {resource['branch']}  |  **Scheme:** {resource['scheme']}")
                st.caption(f"Stored file: {Path(resource['path']).name}")
                confirm_key = f"confirm_delete_admin_resource_{resource_index}"
                if st.checkbox("Confirm deletion of this resource", key=confirm_key):
                    if st.button("Delete this resource", key=f"delete_admin_resource_{resource_index}", type="primary"):
                        try:
                            Path(resource["path"]).unlink()
                            st.success(f"Deleted {resource['filename']} successfully.")
                            st.rerun()
                        except OSError as error:
                            st.error(f"Could not delete this resource: {error}")


# =========================================================
# 9. STUDENT: VIEW ADMIN BOOKS AND PRIVATE UPLOAD
# =========================================================

if role == "student":
    st.divider()
    st.header("📚 Available VTU Textbooks & Notes")
    st.write(
        "These are common resources uploaded by the administrator. "
        "Choose your academic details above to find matching materials."
    )

    all_admin_resources = list_admin_resources()

    if all_admin_resources:
        matching_resources = [
            item for item in all_admin_resources
            if item["year"] == selected_year
            and item["semester"] == selected_semester
            and item["branch"] == selected_branch
            and item["scheme"] == selected_scheme
        ]

        if matching_resources:
            st.success(
                f"{len(matching_resources)} common resource(s) available "
                "for your selected year, semester, branch and scheme."
            )

            for index, resource in enumerate(matching_resources):
                with st.expander(
                    f"📘 {resource['subject']} — {resource['filename']}"
                ):
                    st.write(f"**Year:** {resource['year']}")
                    st.write(f"**Semester:** {resource['semester']}")
                    st.write(f"**Branch:** {resource['branch']}")
                    st.write(f"**Scheme:** {resource['scheme']}")
                    st.write(f"**Subject:** {resource['subject']}")

                    try:
                        with open(resource["path"], "rb") as resource_file:
                            file_bytes = resource_file.read()

                        mime_type = (
                            "application/pdf"
                            if resource["extension"] == ".pdf"
                            else "text/plain"
                        )

                        st.download_button(
                            label=f"⬇️ Download {resource['filename']}",
                            data=file_bytes,
                            file_name=resource["filename"],
                            mime=mime_type,
                            key=f"admin_resource_download_{index}_{resource['path']}"
                        )
                    except OSError:
                        st.error("This resource could not be opened.")
        else:
            st.info(
                "No admin-uploaded resources match these academic details yet. "
                "Try another year, semester, branch or scheme, or check again "
                "after the administrator uploads the textbook."
            )
    else:
        st.info(
            "The administrator has not uploaded any common textbooks or notes yet."
        )

    st.divider()
    st.header("📖 My Private Textbooks and Notes")
    st.write(
        "Download a common textbook above, then upload it here. The AI features "
        "will use the files in your private library for your answers. Your files "
        "are visible only to your account."
    )

    matching_subjects = sorted({
        item["subject"] for item in all_admin_resources
        if item["year"] == selected_year
        and item["semester"] == selected_semester
        and item["branch"] == selected_branch
        and item["scheme"] == selected_scheme
    })
    existing_private = list_student_private_resources(
        user, selected_year, selected_semester, selected_branch, selected_scheme
    )
    existing_subjects = sorted({item["subject"] for item in existing_private})
    subject_options = sorted(set(matching_subjects + existing_subjects))
    subject_options.append("Other / Personal Notes")

    chosen_subject_option = st.selectbox(
        "Choose the subject for your private textbook and AI answers",
        subject_options if subject_options else ["Other / Personal Notes"],
        key="private_subject_choice"
    )
    if chosen_subject_option == "Other / Personal Notes":
        selected_subject = st.text_input(
            "Enter subject name for this resource",
            key="private_custom_subject",
            placeholder="Example: Engineering Mathematics"
        ).strip()
    else:
        selected_subject = chosen_subject_option

    st.session_state["active_private_subject"] = selected_subject

    personal_file = st.file_uploader(
        "Upload the downloaded textbook or your own PDF/TXT notes",
        type=["pdf", "txt"],
        key="personal_file"
    )

    if st.button("Upload to My Private Library", type="primary"):
        if not all([selected_year, selected_semester, selected_branch, selected_scheme]):
            st.warning("Complete your academic details first.")
        elif not (selected_subject or "").strip():
            st.warning("Choose or enter the subject name first.")
        elif personal_file is None:
            st.warning("Select a PDF or TXT document.")
        else:
            upload_resource(
                personal_file,
                selected_year,
                selected_semester,
                selected_branch,
                selected_scheme,
                selected_subject,
                user=user
            )
            st.success("Uploaded successfully to your private library. AI answers will now use this private copy.")
            st.rerun()

    st.subheader("My Uploaded Private Resources")
    private_resources = list_student_private_resources(
        user, selected_year, selected_semester, selected_branch, selected_scheme
    )
    if private_resources:
        for private_index, resource in enumerate(private_resources):
            with st.expander(f"📗 {resource['subject']} — {resource['filename']}"):
                st.caption(f"{resource['year']} · {resource['semester']} · {resource['branch']} · {resource['scheme']}")
                try:
                    with open(resource["path"], "rb") as resource_file:
                        private_bytes = resource_file.read()
                    st.download_button(
                        "Download my private copy",
                        data=private_bytes,
                        file_name=resource["filename"],
                        mime="application/pdf" if resource["extension"] == ".pdf" else "text/plain",
                        key=f"private_download_{private_index}_{resource['path']}"
                    )
                except OSError:
                    st.error("This private resource could not be opened.")
    else:
        st.info("You have not uploaded any private textbooks for these academic details yet. Upload a downloaded common textbook above to start asking textbook-based questions.")


# =========================================================
# 10. ACADEMIC FEATURE TABS
# =========================================================

st.markdown("### ✨ Your AI Study Tools")
st.markdown('<div class="vtu-section-note">Choose a tool below to learn, prepare for exams, evaluate answers or revisit your study history.</div>', unsafe_allow_html=True)
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "💬 Ask Your Doubt",
    "📝 Exam Answers",
    "📄 Answer Evaluation",
    "📚 PDF Notes",
    "🕘 History"
])


# =========================================================
# TAB 1: DOUBT-SOLVING CHATBOT
# =========================================================

with tab1:
    st.header("AI Doubt-Solving Chatbot")

    doubt = st.text_area(
        "Enter your VTU subject doubt",
        placeholder="Example: Explain the waterfall model."
    )

    style = st.radio(
        "Choose explanation style",
        ["VTU Textbook Style", "Easy Explanation"],
        horizontal=True
    )

    if st.button("Get Answer", key="doubt_button"):
        if not doubt.strip():
            st.warning("Enter your doubt.")
        elif not student_academic_details_valid():
            st.warning("Please select your academic details and choose a subject in My Private Textbooks and Notes.")
        else:
            with st.spinner("Searching your textbooks and preparing the answer..."):
                context = get_academic_context(
                    doubt,
                    selected_year,
                    selected_semester,
                    selected_branch,
                    selected_scheme,
                    selected_subject,
                    user
                )

                answer = ask_gemini(
                    f"""
Question: {doubt}
Answer style: {style}

If VTU Textbook Style is selected, write a structured academic answer
with a suitable definition, explanation, headings and examples.

If Easy Explanation is selected, explain the concept in simple words
with an easy example where possible.
""",
                    context
                )

                st.session_state["last_doubt"] = answer
                st.session_state["last_doubt_pages"] = context.get("pages", [])
                st.session_state["last_doubt_videos"] = []

                if (
                    answer
                    and not answer.startswith("I couldn't generate an answer")
                    and not answer.startswith("Gemini did not return")
                ):
                    youtube_key = os.getenv("YOUTUBE_API_KEY")
                    with st.spinner("Finding related educational videos..."):
                        st.session_state["last_doubt_videos"] = search_youtube_videos(
                            doubt, youtube_key or ""
                        )

                save_user_activity(user, "Doubt", doubt, answer)

    if st.session_state.get("last_doubt"):
        show_generation_error_or_answer(
            st.session_state["last_doubt"],
            "Generated Answer"
        )
        show_textbook_pages(st.session_state.get("last_doubt_pages", []))
        if (
            not st.session_state["last_doubt"].startswith("I couldn't generate an answer")
            and not st.session_state["last_doubt"].startswith("Gemini did not return")
        ):
            show_youtube_videos(
                st.session_state.get("last_doubt_videos", [])
            )


# =========================================================
# TAB 2: EXAM ANSWER GENERATION
# =========================================================

with tab2:
    st.header("Generate VTU Exam Answers")

    exam_question = st.text_area(
        "Enter your examination question",
        key="exam_question"
    )

    marks = st.selectbox(
        "Select maximum marks",
        [5, 8, 10],
        key="exam_marks"
    )

    if st.button("Generate Exam Answer"):
        if not student_academic_details_valid():
            st.warning("Please select your academic details and choose a subject in My Private Textbooks and Notes.")
        elif not exam_question.strip():
            st.warning("Enter your question.")
        else:
            with st.spinner("Preparing your VTU answer..."):
                context = get_academic_context(
                    exam_question,
                    selected_year,
                    selected_semester,
                    selected_branch,
                    selected_scheme,
                    selected_subject,
                    user
                )

                answer = ask_gemini(
                    f"""
Generate a VTU engineering examination answer.

Question: {exam_question}
Maximum marks: {marks}

Requirements:
- Use supplied textbook content as the main source when available.
- Match the depth and length to {marks} marks.
- Include a definition or introduction.
- Use clear headings and numbered points.
- Include examples and a text description of a diagram where useful.
- Finish with a conclusion where appropriate.
""",
                    context
                )

                st.session_state["exam_answer"] = answer
                st.session_state["exam_answer_pdf"] = create_pdf(answer)
                st.session_state["exam_answer_pages"] = context.get("pages", [])
                st.session_state["exam_answer_videos"] = []

                if (
                    answer
                    and not answer.startswith("I couldn't generate an answer")
                    and not answer.startswith("Gemini did not return")
                ):
                    youtube_key = os.getenv("YOUTUBE_API_KEY")
                    with st.spinner("Finding related educational videos..."):
                        st.session_state["exam_answer_videos"] = search_youtube_videos(
                            exam_question, youtube_key or ""
                        )

                save_user_activity(
                    user, "Exam Answer", exam_question, answer
                )

    if st.session_state.get("exam_answer"):
        show_generation_error_or_answer(
            st.session_state["exam_answer"],
            "Generated Exam Answer"
        )
        show_textbook_pages(st.session_state.get("exam_answer_pages", []))

        if not st.session_state["exam_answer"].startswith(
            "I couldn't generate an answer"
        ) and not st.session_state["exam_answer"].startswith(
            "Gemini did not return"
        ):
            show_youtube_videos(
                st.session_state.get("exam_answer_videos", [])
            )
            st.download_button(
                "Download Exam Answer PDF",
                data=st.session_state.get("exam_answer_pdf") or create_pdf(st.session_state["exam_answer"]),
                file_name="VTU_Exam_Answer.pdf",
                mime="application/pdf"
            )


# =========================================================
# TAB 3: ANSWER PAPER EVALUATION
# =========================================================

with tab3:
    st.header("AI Answer Paper Evaluation")

    st.write(
        "Upload the question paper and your handwritten answer paper. "
        "The scheme of evaluation is optional."
    )

    question_paper = st.file_uploader(
        "Upload Question Paper (Required)",
        type=["pdf", "png", "jpg", "jpeg"],
        key="question_paper"
    )

    scheme_file = st.file_uploader(
        "Upload Scheme of Evaluation (Optional)",
        type=["pdf", "png", "jpg", "jpeg"],
        key="scheme_file"
    )

    answer_paper = st.file_uploader(
        "Upload Handwritten Answer Paper (Required)",
        type=["pdf", "png", "jpg", "jpeg"],
        key="answer_paper"
    )

    if st.button("Evaluate Answer Paper"):
        if question_paper is None or answer_paper is None:
            st.warning("Upload both the question paper and answer paper.")
        else:
            with st.spinner("Reading and evaluating your answer paper..."):
                evaluation_prompt = """
You are an AI VTU engineering answer-paper evaluator.

Read the question paper and handwritten answer paper carefully.
Identify the actual parts, sections, questions and subquestions.
Do not assume every paper has five parts or a fixed total mark.

For each identifiable question:
- State the question number and subquestion if present.
- Identify the maximum marks shown in the question paper.
- Match the corresponding handwritten answer.
- Award a reasonable mark and explain why.
- Mention missing or incorrect concepts.

Use the uploaded scheme of evaluation if one is provided.
If no scheme is supplied, estimate marks using a reasonable rubric
and label all marks clearly as AI-ESTIMATED, not official VTU marks.

Show:
1. Part-wise totals, where parts exist.
2. Section-wise totals, where sections exist.
3. Question-wise maximum and awarded marks.
4. Feedback for each answer.
5. Missing concepts and improvement suggestions.
6. Total awarded marks and total maximum marks only when these can
   be reliably identified from the uploaded question paper.

If handwriting or a question is unreadable, say so instead of guessing.
These are AI-assisted estimates, not official VTU marks.
"""

                parts = [
                    types.Part.from_text(text=evaluation_prompt),
                    types.Part.from_bytes(
                        data=question_paper.getvalue(),
                        mime_type=question_paper.type
                    ),
                    types.Part.from_bytes(
                        data=answer_paper.getvalue(),
                        mime_type=answer_paper.type
                    )
                ]

                if scheme_file is not None:
                    parts.append(
                        types.Part.from_bytes(
                            data=scheme_file.getvalue(),
                            mime_type=scheme_file.type
                        )
                    )

                try:
                    response = client.models.generate_content(
                        model=MODEL,
                        contents=parts
                    )
                    report = getattr(response, "text", None) or (
                        "Gemini did not return an evaluation. Please try again."
                    )
                except Exception as error:
                    report = (
                        "I couldn't evaluate these files with Gemini.\n\n"
                        f"Error details: {error}"
                    )

                st.session_state["evaluation_report"] = report
                st.session_state["evaluation_pdf"] = create_pdf(report)
                save_user_activity(
                    user,
                    "Answer Evaluation",
                    "Answer Paper Evaluation",
                    report
                )

    if st.session_state.get("evaluation_report"):
        st.subheader("Evaluation Report")
        st.markdown(st.session_state["evaluation_report"])

        st.download_button(
            "Download Evaluation PDF",
            data=st.session_state.get("evaluation_pdf") or create_pdf(st.session_state["evaluation_report"]),
            file_name="VTU_Evaluation_Report.pdf",
            mime="application/pdf"
        )


# =========================================================
# TAB 4: PDF NOTES
# =========================================================

with tab4:
    st.header("Generate PDF Notes")

    note_mode = st.radio(
        "Choose method",
        [
            "Generate from Question",
            "Generate from Uploaded Document"
        ],
        key="note_mode"
    )

    if note_mode == "Generate from Question":
        topic = st.text_area(
            "Enter topic or question",
            key="notes_topic"
        )

        if st.button("Generate Notes"):
            if not student_academic_details_valid():
                st.warning("Please select your academic details and choose a subject in My Private Textbooks and Notes.")
            elif not topic.strip():
                st.warning("Enter a topic or question.")
            else:
                with st.spinner("Generating notes..."):
                    context = get_academic_context(
                        topic,
                        selected_year,
                        selected_semester,
                        selected_branch,
                        selected_scheme,
                        selected_subject,
                        user
                    )

                    notes = ask_gemini(
                        f"""
Prepare detailed VTU study notes for this topic:
{topic}

Use clear headings, definitions, explanations, examples,
important points and a short summary.
""",
                        context
                    )

                    st.session_state["generated_notes"] = notes
                    st.session_state["generated_notes_pdf"] = create_pdf(notes)
                    st.session_state["generated_notes_pages"] = context.get("pages", [])
                    save_user_activity(user, "PDF Notes", topic, notes)

    else:
        document = st.file_uploader(
            "Upload a PDF containing questions",
            type=["pdf"],
            key="notes_document"
        )

        if st.button("Generate Answers PDF"):
            if document is None:
                st.warning("Upload a PDF document.")
            else:
                with st.spinner("Reading and answering questions..."):
                    extracted = extract_uploaded_pdf_text(document)

                    if extracted.strip():
                        notes = ask_gemini(
                            f"""
Extract the questions from this document and answer each question
in a clear VTU examination format.

Document content:
{extracted}
"""
                        )

                        st.session_state["generated_notes"] = notes
                        st.session_state["generated_notes_pdf"] = create_pdf(notes)
                        st.session_state["generated_notes_pages"] = []
                        save_user_activity(
                            user,
                            "Uploaded Document Notes",
                            document.name,
                            notes
                        )
                    else:
                        st.error(
                            "No selectable text was found in this PDF. "
                            "Scanned PDFs need OCR support."
                        )

    if st.session_state.get("generated_notes"):
        show_generation_error_or_answer(
            st.session_state["generated_notes"],
            "Your Study Notes"
        )
        show_textbook_pages(st.session_state.get("generated_notes_pages", []))

        if not st.session_state["generated_notes"].startswith(
            "I couldn't generate an answer"
        ):
            st.download_button(
                "Download Study Notes PDF",
                data=st.session_state.get("generated_notes_pdf") or create_pdf(st.session_state["generated_notes"]),
                file_name="VTU_Study_Notes.pdf",
                mime="application/pdf"
            )


# =========================================================
# TAB 5: STUDENT / ADMIN ACTIVITY HISTORY
# =========================================================

with tab5:
    st.header("My Activity History")
    st.caption(
        f"Showing activities saved under your {role} account. "
        "Only your own history can be viewed or deleted here."
    )

    # Read record IDs as well as display fields so each entry can be deleted
    # safely using both its ID and the currently signed-in user's ID.
    history_rows = []
    history_db = Path("app_data.db")
    if history_db.exists():
        try:
            with sqlite3.connect(history_db) as connection:
                history_rows = connection.execute(
                    """SELECT id, activity_type, title, content, created_at
                       FROM activity_history
                       WHERE user_id = ?
                       ORDER BY created_at DESC, id DESC""",
                    (str(user["user_id"]),)
                ).fetchall()
        except sqlite3.Error as error:
            st.error(f"Could not load your history: {error}")

    if history_rows:
        st.write(f"**{len(history_rows)} saved activit{'y' if len(history_rows) == 1 else 'ies'}**")

        history_filter = st.selectbox(
            "Filter history",
            ["All activities"] + sorted({row[1] for row in history_rows if row[1]}),
            key="history_filter"
        )
        visible_rows = [
            row for row in history_rows
            if history_filter == "All activities" or row[1] == history_filter
        ]

        st.divider()
        for history_id, activity, title, content, date in visible_rows:
            heading = f"{activity or 'Activity'} — {title or 'Untitled'}"
            with st.expander(f"{heading}  |  {date}"):
                st.write(content or "No saved content for this activity.")
                if st.button(
                    "Delete this activity",
                    key=f"delete_history_{history_id}",
                    type="secondary"
                ):
                    if delete_one_history_item(user["user_id"], history_id):
                        st.success("Activity deleted from your history.")
                    else:
                        st.warning("This activity was already deleted or could not be found.")
                    st.rerun()

        st.divider()
        st.subheader("Clear history")
        st.caption(
            "You can delete individual activities above, or clear all history "
            "belonging to this account. This does not delete uploaded textbooks or resources."
        )
        confirm_clear = st.checkbox(
            "I understand that clearing history permanently deletes all my saved activity records.",
            key="confirm_clear_my_history"
        )
        if st.button(
            "Clear All My History",
            type="primary",
            disabled=not confirm_clear,
            key="clear_all_my_history"
        ):
            deleted_count = delete_all_user_history(user["user_id"])
            st.session_state.pop("confirm_clear_my_history", None)
            st.session_state.pop("history_filter", None)
            st.success(f"Cleared {deleted_count} history record(s) from your account.")
            st.rerun()
    else:
        st.info("No saved activities yet. Your generated answers and study activities will appear here.")


# =========================================================
# 11. FOOTER
# =========================================================

st.divider()
st.markdown(
    "<div style='text-align:center;padding:10px 0 2px;color:#91a4c2;font-size:12px;'>"
    "<strong style='color:#dce7fa;'>VTU Campus Knowledge Assistant</strong> · Built to make learning smarter"
    "</div>",
    unsafe_allow_html=True
)
