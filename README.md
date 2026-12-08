# MathQuest — Gamified Math Quiz Engine (Classes 8–10)

A browser-based maths quiz application built with **Python, Flask, SQLite and vanilla JavaScript**. No Node.js or frontend build step is required.

## Run locally

1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Install dependencies and start the server:

   ```bash
   python -m pip install -r requirements.txt
   python app.py
   ```

4. Open **http://127.0.0.1:5000** in your browser.
5. Create an account, then log in.

The SQLite database (`mathquest.db`) is created automatically in the working directory.

### Windows quick start

Double-click `run.bat`, or run it from Command Prompt. It installs requirements and starts the app.

### Use with multiple players

Open the app in separate browser tabs and create/log in to different accounts. Each tab stores its own login token in `sessionStorage`. To use on another device on the same Wi-Fi network, run the server on a computer and open `http://<server-lan-ip>:5000` on the other device. Keep the host computer and server running.

## Features

- Five-question quizzes for Classes 8, 9 and 10.
- Algebra and Geometry topics; Easy, Medium and Hard difficulty.
- First attempt earns 10 points; second attempt after a hint earns 5 points; otherwise 0.
- Per-question elapsed-time tracking, previous/next navigation and quit.
- Explanation after each resolved question.
- AI question generation using the Anthropic Messages API, with local question-bank fallback.
- Mistake history grouped by difficulty.
- Daily and best streaks, player stats and leaderboard.
- Separate player accounts and persistent SQLite storage.

## Optional AI question generation

Set `ANTHROPIC_API_KEY` in the server environment before starting the app. Without it, the app uses its built-in question bank.

**Windows PowerShell:**
```powershell
$env:ANTHROPIC_API_KEY = "your-api-key"
python app.py
```

**macOS/Linux:**
```bash
export ANTHROPIC_API_KEY="your-api-key"
python app.py
```

Do not commit or share your API key. AI generation can fail due to network/API errors; MathQuest automatically fills the quiz with local questions.

## Project structure

- `app.py` — Flask routes and quiz logic
- `db.py` — SQLite persistence, authentication and stats
- `models.py` — Grade/topic classes and local question bank
- `ai.py` — optional AI question generation
- `templates/index.html` — complete frontend
- `requirements.txt` — Python dependencies

## Add a topic

Create a subclass of `Topic` in `models.py`, implement `easy()`, `medium()` and `hard()` so each returns an `mcq(...)`, then register the topic in `GRADES`.

## Troubleshooting

- **`No module named flask`:** run `python -m pip install -r requirements.txt`.
- **Port 5000 is already in use:** set `PORT` to another port before starting.
- **AI option is disabled:** configure `ANTHROPIC_API_KEY` and restart the server.
- **Reset local player data:** stop the server and delete `mathquest.db` (this permanently deletes local accounts, quizzes and history).
