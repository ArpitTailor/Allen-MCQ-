# Allen's Keynotes — AI-Powered Unlimited MCQ Practice Platform

A complete, mobile-first Progressive Web App (PWA) built with **React + Tailwind CSS + Framer Motion** and **Python Flask + MongoDB**, designed to help homeopathy students prepare for examinations through unlimited, textbook-grounded Multiple-Choice Questions (MCQs) extracted from **H.C. Allen's Keynotes**.

---

## Features

1. **Intelligent 552-Page PDF Processing (`backend/pdf_processor/`)**
   - Reads every page using `pdfplumber` (or `PyMuPDF` when installed) with automatic **OCR fallback** (`pypdfium2` + `pytesseract`) for scanned pages.
   - Automatically filters out publisher, ISBN, copyright, and table-of-contents boilerplate pages.
   - Organizes extracted textbook knowledge into 9 structured categories:
     - Materia Medica
     - Individual Remedies
     - Keynote Symptoms
     - Mental Generals
     - Physical Generals
     - Modalities (Aggravation / Amelioration)
     - Comparisons and Relations
     - Repertorial Index
     - Bowel Nosodes
   - Preserves exact PDF page numbers and source chunk references in MongoDB.

2. **Unlimited AI MCQ Generation & Grounding Verification (`backend/mcq_generator/`)**
   - Continuously generates new verified batches of 4-option (`A`–`D`) MCQs across chapters, remedies, topics, and difficulty levels (`easy`, `medium`, `hard`, `mixed`).
   - Supports **Google Gemini**, **Groq**, **OpenAI-compatible LLMs**, plus a built-in **PDF-grounded deterministic NLP fallback engine** when no external LLM API key is configured.
   - Enforces single correct answer, deduplication (`content_hash`), per-user `question_history` tracking, and strict PDF-grounding verification before storing in MongoDB.

3. **Modern Mobile-First Examination & PWA Experience (`frontend/`)**
   - **Home Dashboard**: Welcome banner, **Start Practising** & **Continue Practice**, accuracy/attempt cards, quick subject & difficulty selectors, **Your Learning Progress** charts, and practice history.
   - **Practice Interface**: Large readable question cards, instant Green (`✓`) / Red (`✗`) feedback, question locking after answer selection, smooth automatic scrolling to the next question, Previous/Next controls, and automatic continuous batch loading in **Unlimited Practice Mode**.
   - **Show Explanation**: Expandable simple-English textbook explanation on every question, covering why the answer is right, why distractors are wrong, the remedy, keynote quote, and original PDF page number.
   - **Submit Test & Performance Report**: Confirmation prompt, circular accuracy chart, total attempted / correct / wrong / unanswered counts, filterable review, **Retry Incorrect Questions**, **Download / Print Result**.
   - **PWA**: Installable on Android & iOS (`manifest.json`, custom PNG icons, splash screen, offline caching via `sw.js`).

---

## Project Structure

```text
├── backend/
│   ├── app.py                   # Flask application factory & health endpoint
│   ├── config.py                # Environment configuration
│   ├── ingest_pdf.py            # CLI script to ingest Allen's Keynotes.pdf
│   ├── requirements.txt
│   ├── .env.example
│   ├── database/mongo.py        # MongoDB / Atlas connection & 8 collection indexes
│   ├── models/schemas.py        # Categories, constants & serializers
│   ├── pdf_processor/           # Page extractor, OCR fallback, Allen's parser & async pipeline
│   ├── mcq_generator/           # LLM client, verifier, local grounded generator & batch engine
│   ├── routes/                  # Flask blueprints (/api/auth, /api/pdf, /api/topics, /api/mcq, /api/user)
│   ├── services/                # Auth & user progress services
│   └── tests/                   # Pytest suite against real MongoDB
└── frontend/
    ├── public/                  # manifest.json, sw.js, icons/
    └── src/
        ├── components/          # QuestionCard, ProgressCharts, TopHeader, BottomNav, Modals
        ├── pages/               # Dashboard, Settings, Practice, Result, History, PdfManager
        ├── hooks/               # usePWAInstall
        ├── services/            # API client & offline MCQ/explanation cache
        └── styles/              # Tailwind CSS & print styles
```

---

## MongoDB Collections

1. `users`
2. `pdf_documents`
3. `extracted_content`
4. `topics`
5. `questions`
6. `question_history`
7. `test_attempts`
8. `user_progress`

---

## Installation & Local Setup

### 1. Backend Setup (Python + Flask + MongoDB)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `backend/.env`:
- Set `MONGO_URI` to your **MongoDB Atlas** connection string (`mongodb+srv://...`) or local MongoDB (`mongodb://localhost:27017/`).
- Optionally add `GEMINI_API_KEY`, `GROQ_API_KEY`, or `OPENAI_API_KEY` (leave blank to use the built-in PDF-grounded engine).
- Set strong `SECRET_KEY` and `JWT_SECRET_KEY`.

Place **`Allen's Keynotes.pdf`** in `backend/uploads/Allen's Keynotes.pdf` (or upload it directly in the **PDF Source** tab in the web app).

Optional CLI ingestion (pre-extracts all 552 pages and generates initial verified MCQs):

```powershell
python ingest_pdf.py --pdf "./uploads/Allen's Keynotes.pdf" --pregenerate 30
```

Start the Flask API server:

```powershell
python app.py
```

### 2. Frontend Setup (React + Tailwind CSS + PWA)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` on desktop or your local network IP on mobile.

### 3. Run Automated Backend Tests

```powershell
python -m pytest backend/tests/test_pipeline_and_api.py -v
```

---

## Production Deployment

### Backend (Render / Railway / Fly.io / VPS)
1. Set environment variables (`MONGO_URI` pointing to MongoDB Atlas, `JWT_SECRET_KEY`, `SECRET_KEY`, `CORS_ORIGINS=https://your-frontend-domain.com`, and your LLM API key).
2. Start with Waitress or Gunicorn:
   ```bash
   waitress-serve --host=0.0.0.0 --port=5000 app:app
   ```

### Frontend (Vercel / Netlify / Cloudflare Pages)
1. Set `VITE_API_BASE_URL=https://your-backend-domain.com/api`.
2. Build command: `npm run build`, output directory: `dist`.
3. Serve over HTTPS so Service Worker offline caching and Android/iOS PWA installation activate automatically.

---

## Educational & Copyright Notice

This software is strictly an educational examination-preparation tool for homeopathy students. It does not offer medical diagnosis, clinical advice, or personalized prescriptions, and does not redistribute the complete uploaded textbook publicly.

