# Learniverse Connect — Python Edition

A Python/Flask + SQLite implementation of the uploaded Learniverse Connect application.

## Removed
- Lovable branding and `lovable-tagger` build dependency
- React/Vite/TypeScript frontend build requirement
- Supabase client, hosted authentication, and Supabase database dependency

## Features
- Student and faculty registration/login
- Role-based dashboards
- Faculty course creation and deletion
- Add and delete video lectures
- Add study materials by uploading a file or providing a URL
- Student course browsing, lecture links, and material access
- SQLite database created automatically on first run
- Password hashing and basic role/ownership checks

## Run on Windows
1. Install Python 3.10 or newer.
2. Extract this ZIP.
3. Open Command Prompt/PowerShell in the extracted `learniverse_python` folder.
4. Run:

```bash
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

5. Open http://127.0.0.1:5000

## Run on macOS/Linux
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```
Then open http://127.0.0.1:5000

## First use
Register an account and select either **Student** or **Faculty**. Faculty accounts can create and manage courses. Students can browse all published courses.

## Notes
- Uploaded files are stored in `uploads/`; the SQLite database is `learniverse.db`.
- The database is local to this project folder. Back it up along with `uploads/`.
- Change `SECRET_KEY` in your environment before deploying publicly.
- This is a local-development starter. For production deployment, add CSRF protection, stronger upload validation, HTTPS, rate limiting, and a production WSGI server.

## Preloaded sample courses

On the first run, Learniverse automatically adds six sample courses with example lectures and useful external learning links:

- Python Programming Fundamentals
- Artificial Intelligence & Machine Learning
- SQL & Database Management
- Full Stack Web Development
- Data Structures & Algorithms
- Cloud Computing Essentials

You can explore the courses after creating a student account.

### Demo faculty account

Use this account to manage the sample courses (add or remove lectures/materials, and create your own courses):

- **Email:** `faculty@learniverse.demo`
- **Password:** `Learniverse123!`

This is a local demonstration account. Change or remove it before deploying the project publicly.

The sample lecture links open YouTube search results for the relevant lesson, and the study-material links point to external learning documentation. An internet connection is needed to open those resources.
