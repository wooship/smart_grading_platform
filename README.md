# Smart Grading Platform

An AI-powered intelligent exam and homework grading system built with Flask.

## Overview

Smart Grading Platform leverages AI to automate the entire exam grading workflow — from uploading scanned exam sheets, automatically splitting individual questions, extracting standard answers from answer keys, to grading student responses and generating detailed PDF reports. Teachers can review and adjust AI-assigned scores through an intuitive web interface.

## Features

- **Smart Image Splitting** - AI automatically identifies and segments individual questions from exam sheets
- **AI-Powered Grading** - AI evaluates student answers with high accuracy, providing scores and constructive feedback
- **Answer Key Extraction** - Automatically extracts standard answers and scoring rubrics from uploaded answer key documents (PDF/image/text)
- **Multi-Format Support** - Accepts PDF, JPG, and PNG file uploads
- **Real-time Progress** - Live progress tracking with detailed status updates throughout the grading pipeline
- **Human-in-the-Loop Review** - Enhanced review interface for manual score corrections and batch operations
- **PDF Reports** - Export professional-grade PDF reports with detailed per-question results
- **API Key Load Balancing** - Supports multiple API keys for higher throughput and reliability
- **Proxy Support** - Built-in network proxy configuration with retry mechanisms for flexible deployment

## Tech Stack

- **Backend**: Flask (Python)
- **AI Engine**: AI vision & language models (via `google-genai` SDK)
- **Storage**: In-memory + JSON file persistence
- **PDF**: ReportLab, PyMuPDF, pdfplumber, pypdf
- **Frontend**: HTML, Tailwind CSS, Vanilla JavaScript

## Quick Start

### 1. Setup

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file in the project root:

```env
# AI API Key (required for real AI grading)
GOOGLE_API_KEY=your_api_key_here

# Optional: Additional API keys for load balancing
GOOGLE_API_KEY_1=your_second_key
GOOGLE_API_KEY_2=your_third_key

# Flask secret key
SECRET_KEY=your_secret_key_here

# Proxy configuration (optional)
HTTP_PROXY=http://127.0.0.1:7890
HTTPS_PROXY=http://127.0.0.1:7890
NO_PROXY=localhost,127.0.0.1
```

### 3. Run

```bash
python app.py
```

The application is available at `http://localhost:5001`

## Project Structure

```
smart_grading_platform/
├── app.py                    # Main Flask application (routes, background grading)
├── config.py                 # Configuration settings (API keys, model params)
├── requirements.txt          # Python dependencies
├── .env                      # Environment variables
│
├── services/
│   ├── gemini_service.py     # AI model integration (splitting, grading, answer extraction)
│   └── pdf_service.py        # PDF report generation
│
├── utils/
│   ├── network.py            # Network utilities (proxy, retry, timeout)
│   └── README.md             # Network module documentation
│
├── templates/                # HTML templates
│   ├── index.html            # Exam upload page
│   ├── rubric.html           # Answer key upload page
│   ├── grading.html          # Grading progress page
│   ├── review_enhanced.html  # Enhanced review interface
│   └── report.html           # Report page
│
├── static/
│   └── uploads/              # Uploaded files and generated results
│
└── examples/
    └── 自动批改作文/           # Essay grading example (Chinese)
```

## Usage Flow

1. **Upload Exam** — Upload a photo or PDF of the exam/answer sheet
2. **Auto Split** — AI analyzes the page layout and crops each question into separate images
3. **Upload Answer Key** — Upload the standard answer document (PDF/image/text)
4. **Answer Extraction** — AI extracts standard answers and max scores per question
5. **AI Grading** — AI grades each student answer against the rubric, returning score, feedback, and confidence
6. **Human Review** — Review AI-assigned grades, correct scores, and batch-approve results
7. **Export Report** — Download a formatted PDF report with per-question breakdowns

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_API_KEY` | Primary AI API key | Required |
| `GOOGLE_API_KEY_1` | Secondary API key (load balancing) | Optional |
| `GOOGLE_API_KEY_2` | Tertiary API key (load balancing) | Optional |
| `SECRET_KEY` | Flask session secret key | `default_secret_key_for_dev` |
| `HTTP_PROXY` / `HTTPS_PROXY` | Network proxy | Optional |

### AI Model Parameters (config.py)

| Parameter | Description | Default |
|-----------|-------------|---------|
| `GEMINI_MODEL_NAME` | AI model identifier | `gemini-3-flash-preview` |
| `GEMINI_TEMPERATURE` | Model temperature | `0.01` |
| `GEMINI_MAX_TOKENS` | Max output tokens | `8192` |

## Mock Mode

When no valid API key is configured, the system falls back to mock mode with simulated grading results, allowing you to test the full UI workflow without consuming API quota.

## Architecture Highlights

- **Background Processing**: Image splitting and grading run in background threads to keep the UI responsive
- **JSON Persistence**: All grading results are saved to JSON files as the source of truth
- **Retry Mechanism**: All AI API calls are wrapped with configurable retry decorators
- **Load Balancing**: Multiple API keys are rotated automatically for higher throughput
- **Confidence Scoring**: Each graded answer includes a confidence score; low-confidence results are flagged for manual review

## License

MIT
