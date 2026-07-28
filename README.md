# Study Hall Management

Simple Flask app to manage study hall students/seats and fees.

Contents
- `app.py` — Flask application.
- `requirements.txt` — Python dependencies.
- `static/` — CSS files.
- `templates/` — HTML templates.

Setup (local)

1. Create and activate a virtual environment:

```powershell
python -m venv venv
& venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Configure MySQL credentials in `app.py` (or set up environment variables).

4. Run the app:

```powershell
python app.py
```

Prepare for GitHub

1. Initialize git locally and commit (this repository already contains a `.gitignore`).
2. Create a new repository on GitHub, then add the remote and push:

```bash
git remote add origin https://github.com/<your-username>/<repo-name>.git
git branch -M main
git push -u origin main
```

If you want, I can initialize the local git repo and make the initial commit for you.

License: choose an appropriate license before sharing (e.g., MIT).
