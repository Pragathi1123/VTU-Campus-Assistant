# VTU Campus Assistant 🎓🤖

An AI-powered academic learning platform designed to help VTU
engineering students study from their textbooks, prepare for
examinations, clear doubts, and evaluate written answers.

**GitHub Repository:**
https://github.com/Pragathi1123/VTU-Campus-Assistant

## ✨ Features

### 👩‍🎓 Student Portal

-   Student registration and login.
-   Student profile and academic information.
-   Access to learning resources shared by the administrator.
-   Download shared textbooks and notes.
-   Upload resources to a personal library.
-   Ask academic doubts using AI and textbook context.
-   Generate VTU-style examination answers.
-   Find related educational YouTube videos.
-   Generate PDF notes.
-   View personal learning history.

### 👨‍💼 Admin Portal

-   Secure administrator login.
-   Upload and manage shared academic resources.
-   Organise resources by academic details such as year, semester,
    branch, scheme, and subject.
-   Make shared resources available to students.

### 🧠 AI-Powered Learning

-   Textbook-based question answering.
-   Exam-oriented answer generation.
-   Answer-paper evaluation using AI.
-   PDF notes generation.
-   Related educational video discovery through the YouTube Data API.

## 🛠️ Technology Stack

-   **Python** -- application logic.
-   **Streamlit** -- interactive web application.
-   **Google Gemini API** -- AI-powered responses and evaluation.
-   **SQLite** -- application data storage.
-   **PyMuPDF (fitz)** -- PDF text and page processing.
-   **FPDF** -- PDF report generation.
-   **YouTube Data API v3** -- related educational video search.
-   **HTML and CSS** -- interface styling.

## 📁 Project Structure

The main project files include:

``` text
VTU-Campus-Assistant/
│
├── app.py                 # Main Streamlit application
├── auth.py                # Authentication functions
├── database.py            # Database operations
├── requirements.txt       # Python dependencies
├── .env                   # Local secrets (DO NOT upload)
├── .gitignore             # Files excluded from Git
└── README.md              # Project documentation
```

Your project may also create local database and resource-storage folders
when it runs. These should not be committed if they contain private user
data or generated uploads.

## ⚙️ Run Locally

### 1. Clone the repository

``` bash
git clone https://github.com/Pragathi1123/VTU-Campus-Assistant.git
cd VTU-Campus-Assistant
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

``` powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

``` bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root. Add the API keys and
administrator configuration variables expected by the application.

``` env
GEMINI_API_KEY=your_gemini_api_key
YOUTUBE_API_KEY=your_youtube_api_key
```

If your `auth.py` uses additional administrator environment variables,
add those locally too.

**Never commit `.env` or publish API keys.**

### 5. Start the application

``` bash
streamlit run app.py
```

The application will open in your browser, usually at
`http://localhost:8501`.

## 🔑 API Configuration

This project uses external APIs:

-   **Google Gemini API:** Create and manage a key through Google AI
    Studio.
-   **YouTube Data API v3:** Enable the YouTube Data API v3 in a Google
    Cloud project and create an API key.

Keep API keys private. For hosted deployment, configure secrets through
the hosting provider and ensure the application reads those secrets
securely. Do not place keys directly in source code.

## ☁️ Deployment

The application can be deployed using [Streamlit Community
Cloud](https://share.streamlit.io/).

1.  Push the project to GitHub.
2.  Sign in to Streamlit Community Cloud using GitHub.
3.  Select **Create app**.
4.  Choose this repository, the `main` branch, and `app.py` as the
    entrypoint.
5.  Add the required secrets in the app's deployment settings.
6.  Deploy and review the application logs if startup errors occur.

See the official [Streamlit deployment
guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app).

**Important storage note:** This project currently uses local SQLite and
local file storage. On hosted platforms, local files may not be durable
across restarts or redeployments. A production deployment that must
retain student accounts, history, and uploaded textbooks should use a
persistent database and durable shared file storage. Do not treat a
basic demo deployment as permanent storage.

## 🔐 Security Notes

-   Keep `.env` out of Git.
-   Never hard-code API keys or passwords.
-   Use strong administrator credentials.
-   Do not commit local databases containing real student information.
-   Review access controls before sharing the deployed application
    publicly.
-   Use persistent, access-controlled storage for real student data.

## 🎯 Project Objective

The objective of VTU Campus Assistant is to make academic learning more
accessible by combining textbook-based AI assistance, examination
preparation tools, answer evaluation, and educational resources in one
platform.

## 👩‍💻 Developed As

An academic project built using Python, Streamlit, SQLite, and Google
Gemini API.

------------------------------------------------------------------------

**VTU Campus Assistant -- Learn smarter. Prepare better.**
