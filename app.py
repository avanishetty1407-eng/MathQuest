"""MathQuest – gamified maths quiz server.   Run:  python app.py   then open http://localhost:5000"""
import functools
import os

from flask import Flask, g, jsonify, render_template, request

import ai
from db import Database, now
from models import GRADES, Difficulty

app = Flask(__name__)
db = Database(os.getenv("MATHQUEST_DB", "mathquest.db"))
N_QUESTIONS = 5
POINTS = {1: 10, 2: 5}  # first try / second try


def auth(fn):
    @functools.wraps(fn)
    def wrapper(*a, **k):
        user = db.user_by_token(request.headers.get("Authorization", "").replace("Bearer ", ""))
        if not user:
            return jsonify(error="Please log in"), 401
        g.user = user
        return fn(*a, **k)
    return wrapper


def err(msg, code=400):
    return jsonify(error=msg), code


def own_quiz(qid):
    qz = db.get_quiz(qid)
    return qz if qz and qz["user_id"] == g.user["id"] else None


def view(qz, i):
    """What the browser may see for question i (answer is hidden until the question is resolved)."""
    q, p = qz["state"]["questions"][i], qz["state"]["progress"][i]
    wrong = p["attempts"] and not p["correct"]
    out = {"index": i, "total": len(qz["state"]["questions"]), "prompt": q["prompt"], "options": q["options"],
           "attempts": p["attempts"], "done": p["done"], "correct": p["correct"], "points": p["points"],
           "seconds": p["seconds"], "score": qz["score"], "status": qz["status"], "source": q["source"],
           "hint": q["hint"] if wrong else None}
    if p["done"]:
        out.update(answer=q["answer"], explanation=q["explanation"])
    return out


# ───────── pages & meta ─────────
@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/meta")
def meta():
    return jsonify(grades=[g_.meta() for g_ in GRADES.values()], difficulties=[d.value for d in Difficulty], ai=ai.available())


# ───────── auth ─────────
@app.post("/api/register")
def register():
    d = request.get_json(force=True)
    u, p = (d.get("username") or "").strip(), d.get("password") or ""
    if not (2 <= len(u) <= 20) or not u.replace("_", "").isalnum():
        return err("Username: 2-20 letters/numbers")
    if len(p) < 4:
        return err("Password needs at least 4 characters")
    uid = db.create_user(u, p)
    return (jsonify(token=db.new_token(uid), username=u) if uid else err("That username is taken", 409))


@app.post("/api/login")
def login():
    d = request.get_json(force=True)
    user = db.check_login((d.get("username") or "").strip(), d.get("password") or "")
    return jsonify(token=db.new_token(user["id"]), username=user["username"]) if user else err("Wrong username or password", 401)


@app.post("/api/logout")
@auth
def logout():
    db.drop_token(request.headers["Authorization"].replace("Bearer ", ""))
    return jsonify(ok=True)


@app.get("/api/me")
@auth
def me():
    return jsonify(username=g.user["username"], streak=db.streak(g.user["id"]), stats=db.stats(g.user["id"]))


# ───────── quiz lifecycle ─────────
@app.post("/api/quiz/start")
@auth
def start():
    d = request.get_json(force=True)
    try:
        grade, key, diff = int(d["grade"]), d["topic"], Difficulty(d["difficulty"]).value
        topic = GRADES[grade].topic(key)
    except (KeyError, ValueError):
        return err("Invalid grade, topic or difficulty")
    questions, source = [], "local"
    if d.get("use_ai") and ai.available():
        try:
            questions = ai.generate(grade, topic, diff, N_QUESTIONS, db.recent_mistake_prompts(g.user["id"], grade, key))
            source = "ai"
        except ai.AIError:
            questions = []
    if len(questions) < N_QUESTIONS:  # fill / fall back with the OOP question bank
        questions += topic.batch(diff, N_QUESTIONS - len(questions))
        source = "local" if source == "local" else "mixed"
    state = {"questions": questions, "progress": [{"attempts": [], "done": False, "correct": False, "points": 0, "seconds": 0}
                                                  for _ in questions]}
    qid = db.create_quiz(g.user["id"], grade, key, diff, source, state)
    return jsonify(quiz_id=qid, source=source, total=len(questions))


@app.get("/api/quiz/<int:qid>/question/<int:i>")
@auth
def question(qid, i):
    qz = own_quiz(qid)
    if not qz or not 0 <= i < len(qz["state"]["questions"]):
        return err("Not found", 404)
    # save the time spent on the question we are leaving (back/next navigation)
    frm, sec = request.args.get("from", type=int), request.args.get("sec", type=int)
    if frm is not None and sec is not None and 0 <= frm < len(qz["state"]["progress"]):
        p = qz["state"]["progress"][frm]
        if not p["done"] and qz["status"] == "active":
            p["seconds"] = max(p["seconds"], min(sec, 3600))
    qz["current"] = i
    db.save_quiz(qz)
    return jsonify(view(qz, i))


@app.post("/api/quiz/<int:qid>/answer")
@auth
def answer(qid):
    qz, d = own_quiz(qid), request.get_json(force=True)
    if not qz or qz["status"] != "active":
        return err("Quiz is not active", 409)
    i, choice = d.get("index"), d.get("choice")
    st = qz["state"]
    if (not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(st["questions"])
            or not isinstance(choice, int) or isinstance(choice, bool) or choice not in range(4)):
        return err("Bad answer")
    q, p = st["questions"][i], st["progress"][i]
    if p["done"]:
        return jsonify(view(qz, i))
    p["attempts"].append(choice)
    p["seconds"] = max(p["seconds"], min(int(d.get("seconds") or 0), 3600))
    if choice == q["answer"]:
        p.update(done=True, correct=True, points=POINTS[len(p["attempts"])])
    else:
        if len(p["attempts"]) == 1:  # record the mistake once, under the quiz difficulty
            db.add_mistake(g.user["id"], qid, qz["grade"], qz["topic"], qz["difficulty"], q, q["options"][choice])
        if len(p["attempts"]) >= 2:
            p.update(done=True, correct=False, points=0)
    qz["score"] = sum(x["points"] for x in st["progress"])
    if all(x["done"] for x in st["progress"]):
        qz["status"], qz["finished_at"] = "completed", now()
    db.log_activity(g.user["id"])
    db.save_quiz(qz)
    out = view(qz, i)
    out["finished"] = qz["status"] == "completed"
    out["streak"] = db.streak(g.user["id"])
    return jsonify(out)


@app.post("/api/quiz/<int:qid>/quit")
@auth
def quit_quiz(qid):
    qz = own_quiz(qid)
    if not qz:
        return err("Not found", 404)
    if qz["status"] == "active":
        qz["status"], qz["finished_at"] = "quit", now()
        db.save_quiz(qz)
    return jsonify(ok=True, score=qz["score"])


@app.get("/api/quiz/<int:qid>/result")
@auth
def result(qid):
    qz = own_quiz(qid)
    if not qz:
        return err("Not found", 404)
    st = qz["state"]
    rows = [{"prompt": q["prompt"], "correct_answer": q["options"][q["answer"]] if p["done"] else None, "points": p["points"],
             "seconds": p["seconds"], "done": p["done"]} for q, p in zip(st["questions"], st["progress"])]
    return jsonify(score=qz["score"], max=10 * len(rows), status=qz["status"], rows=rows, source=qz["source"],
                   time=sum(r["seconds"] for r in rows), streak=db.streak(g.user["id"]))


# ───────── history & social ─────────
@app.get("/api/mistakes")
@auth
def mistakes():
    return jsonify(db.mistakes(g.user["id"]))


@app.get("/api/leaderboard")
@auth
def leaderboard():
    return jsonify(db.leaderboard())


if __name__ == "__main__":
    print("AI question generation:", "ON" if ai.available() else "OFF (set ANTHROPIC_API_KEY to enable)")
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=False)
