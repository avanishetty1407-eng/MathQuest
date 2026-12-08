"""SQLite persistence: users, per-tab login tokens, quizzes, mistake history and daily-streak activity."""
import hashlib
import json
import secrets
import sqlite3
from datetime import date, datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE COLLATE NOCASE, salt TEXT, pw_hash TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS tokens(token TEXT PRIMARY KEY, user_id INTEGER, created_at TEXT);
CREATE TABLE IF NOT EXISTS quizzes(id INTEGER PRIMARY KEY, user_id INTEGER, grade INTEGER, topic TEXT, difficulty TEXT,
    source TEXT, state TEXT, current INTEGER DEFAULT 0, score INTEGER DEFAULT 0, status TEXT DEFAULT 'active',
    started_at TEXT, finished_at TEXT);
CREATE TABLE IF NOT EXISTS mistakes(id INTEGER PRIMARY KEY, user_id INTEGER, quiz_id INTEGER, grade INTEGER, topic TEXT,
    difficulty TEXT, prompt TEXT, chosen TEXT, correct TEXT, hint TEXT, explanation TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS activity(user_id INTEGER, day TEXT, PRIMARY KEY(user_id, day));
"""


def now():
    return datetime.now().isoformat(timespec="seconds")


class Database:
    def __init__(self, path="mathquest.db"):
        self.path = path
        with self._conn() as c:
            c.executescript(SCHEMA)

    def _conn(self):
        c = sqlite3.connect(self.path)
        c.row_factory = sqlite3.Row
        return c

    def q(self, sql, args=()):
        c = self._conn()
        try:
            return [dict(r) for r in c.execute(sql, args).fetchall()]
        finally:
            c.close()

    def x(self, sql, args=()):
        c = self._conn()
        try:
            cur = c.execute(sql, args)
            c.commit()
            return cur.lastrowid
        finally:
            c.close()

    # ── users / auth ──
    @staticmethod
    def _hash(pw, salt):
        return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 120_000).hex()

    def create_user(self, username, password):
        salt = secrets.token_hex(16)
        try:
            return self.x("INSERT INTO users(username,salt,pw_hash,created_at) VALUES(?,?,?,?)",
                          (username, salt, self._hash(password, salt), now()))
        except sqlite3.IntegrityError:
            return None

    def check_login(self, username, password):
        r = self.q("SELECT * FROM users WHERE username=?", (username,))
        if r and secrets.compare_digest(r[0]["pw_hash"], self._hash(password, r[0]["salt"])):
            return r[0]
        return None

    def new_token(self, uid):
        t = secrets.token_urlsafe(24)
        self.x("INSERT INTO tokens VALUES(?,?,?)", (t, uid, now()))
        return t

    def user_by_token(self, token):
        r = self.q("SELECT u.id,u.username FROM tokens t JOIN users u ON u.id=t.user_id WHERE t.token=?", (token,))
        return r[0] if r else None

    def drop_token(self, token):
        self.x("DELETE FROM tokens WHERE token=?", (token,))

    # ── quizzes ──
    def create_quiz(self, uid, grade, topic, difficulty, source, state):
        return self.x("INSERT INTO quizzes(user_id,grade,topic,difficulty,source,state,started_at) VALUES(?,?,?,?,?,?,?)",
                      (uid, grade, topic, difficulty, source, json.dumps(state), now()))

    def get_quiz(self, qid):
        r = self.q("SELECT * FROM quizzes WHERE id=?", (qid,))
        if not r:
            return None
        r[0]["state"] = json.loads(r[0]["state"])
        return r[0]

    def save_quiz(self, qz):
        self.x("UPDATE quizzes SET state=?,current=?,score=?,status=?,finished_at=? WHERE id=?",
               (json.dumps(qz["state"]), qz["current"], qz["score"], qz["status"], qz.get("finished_at"), qz["id"]))

    # ── mistakes ──
    def add_mistake(self, uid, qid, grade, topic, difficulty, q, chosen):
        self.x("INSERT INTO mistakes(user_id,quiz_id,grade,topic,difficulty,prompt,chosen,correct,hint,explanation,created_at)"
               " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
               (uid, qid, grade, topic, difficulty, q["prompt"], chosen, q["options"][q["answer"]], q["hint"], q["explanation"], now()))

    def mistakes(self, uid):
        out = {"easy": [], "medium": [], "hard": []}
        for r in self.q("SELECT * FROM mistakes WHERE user_id=? ORDER BY id DESC LIMIT 200", (uid,)):
            out[r["difficulty"]].append(r)
        return out

    def recent_mistake_prompts(self, uid, grade, topic, n=4):
        return [r["prompt"] for r in self.q(
            "SELECT prompt FROM mistakes WHERE user_id=? AND grade=? AND topic=? ORDER BY id DESC LIMIT ?", (uid, grade, topic, n))]

    # ── streaks & stats ──
    def log_activity(self, uid):
        self.x("INSERT OR IGNORE INTO activity VALUES(?,?)", (uid, date.today().isoformat()))

    def streak(self, uid):
        days = sorted(date.fromisoformat(r["day"]) for r in self.q("SELECT day FROM activity WHERE user_id=?", (uid,)))
        s, today = set(days), date.today()
        d = today if today in s else today - timedelta(1)
        cur = 0
        while d in s:
            cur += 1
            d -= timedelta(1)
        longest = run = 0
        prev = None
        for d in days:
            run = run + 1 if prev and (d - prev).days == 1 else 1
            longest, prev = max(longest, run), d
        return {"current": cur, "longest": longest, "done_today": today in s}

    def stats(self, uid):
        rows = self.q("SELECT state,score,status FROM quizzes WHERE user_id=? AND status!='active'", (uid,))
        answered = correct = 0
        for r in rows:
            for p in json.loads(r["state"])["progress"]:
                if p["done"]:
                    answered += 1
                    correct += p["points"] == 10
        return {"quizzes": sum(r["status"] == "completed" for r in rows), "points": sum(r["score"] for r in rows),
                "accuracy": round(100 * correct / answered) if answered else 0}

    def leaderboard(self):
        rows = self.q("SELECT u.id,u.username,COALESCE(SUM(q.score),0) points,COUNT(q.id) quizzes FROM users u "
                      "LEFT JOIN quizzes q ON q.user_id=u.id AND q.status!='active' GROUP BY u.id ORDER BY points DESC LIMIT 20")
        for r in rows:
            r["streak"] = self.streak(r["id"])["current"]
            del r["id"]
        return rows
