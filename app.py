
from flask import Flask, request, redirect, session, render_template_string
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = "moodmate_secret_202"

DB = "moodmate_new.db"

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = connect()
    con.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS moods(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            mood TEXT NOT NULL,
            created_at TEXT
        )
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS tasks(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            task TEXT NOT NULL,
            done INTEGER DEFAULT 0,
            created_at TEXT
        )
    """)
    con.commit()
    con.close()

init_db()

PAGE = """
<!DOCTYPE html>
<html>
<head>
<title>MoodMate</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{
    margin:0;
    font-family:Arial;
    background:#f5f0ff;
    color:#30244a;
}
header{
    background:#7546b8;
    color:white;
    padding:20px;
    text-align:center;
}
.container{
    max-width:650px;
    margin:25px auto;
    padding:15px;
}
.card{
    background:white;
    padding:20px;
    margin:15px 0;
    border-radius:15px;
    box-shadow:0 3px 12px #ddd;
}
input,button{
    padding:12px;
    margin:6px 0;
    border-radius:8px;
    border:1px solid #ccc;
    width:100%;
    box-sizing:border-box;
}
button{
    background:#7546b8;
    color:white;
    border:0;
    cursor:pointer;
}
a{color:#7546b8;}
.task{
    display:flex;
    justify-content:space-between;
    gap:10px;
    align-items:center;
}
.task form{margin:0;}
.task button{width:auto;}
small{color:#777;}
</style>
</head>
<body>
<header>
<h1>💜 MoodMate</h1>
<p>Your Mood. Your Study. Your Success.</p>
</header>
<div class="container">
{{ content|safe }}
</div>
</body>
</html>
"""

def page(content):
    return render_template_string(PAGE, content=content)

@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        con = connect()
        user = con.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username,password)
        ).fetchone()
        con.close()

        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect("/home")

        return page("""
        <div class="card">
        <h2>Invalid username or password</h2>
        <a href="/">Try Again</a>
        </div>
        """)

    if session.get("user_id"):
        return redirect("/home")

    return page("""
    <div class="card">
    <h2>Login</h2>
    <form method="POST">
    <input name="username" placeholder="Username" required>
    <input name="password" type="password" placeholder="Password" required>
    <button>Login</button>
    </form>
    <p>New user? <a href="/register">Create Account</a></p>
    </div>
    """)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        if not username or not password:
            return "Enter username and password"

        try:
            con = connect()
            con.execute(
                "INSERT INTO users(username,password) VALUES(?,?)",
                (username,password)
            )
            con.commit()
            con.close()
            return redirect("/")
        except sqlite3.IntegrityError:
            return "Username already exists. <a href='/register'>Try again</a>"

    return page("""
    <div class="card">
    <h2>Create Account</h2>
    <form method="POST">
    <input name="username" placeholder="Username" required>
    <input name="password" type="password" placeholder="Password" required>
    <button>Register</button>
    </form>
    <a href="/">Back to Login</a>
    </div>
    """)

@app.route("/home", methods=["GET","POST"])
def home():
    if not session.get("user_id"):
        return redirect("/")

    uid = session["user_id"]
    con = connect()

    if request.method == "POST":
        mood = request.form.get("mood")
        if mood:
            con.execute(
                "INSERT INTO moods(user_id,mood,created_at) VALUES(?,?,?)",
                (uid,mood,datetime.now().strftime("%Y-%m-%d %H:%M"))
            )
            con.commit()

    moods = con.execute(
        "SELECT * FROM moods WHERE user_id=? ORDER BY id DESC LIMIT 1",
        (uid,)
    ).fetchone()

    tasks = con.execute(
        "SELECT * FROM tasks WHERE user_id=? ORDER BY id DESC",
        (uid,)
    ).fetchall()

    total = con.execute(
        "SELECT COUNT(*) FROM tasks WHERE user_id=?",
        (uid,)
    ).fetchone()[0]

    completed = con.execute(
        "SELECT COUNT(*) FROM tasks WHERE user_id=? AND done=1",
        (uid,)
    ).fetchone()[0]

    con.close()

    suggestions = {
        "Happy":"Great! Start a new topic today.",
        "Sad":"Take a small break and study slowly.",
        "Stressed":"Try one small task at a time.",
        "Tired":"Rest a little and revise easy topics.",
        "Motivated":"Perfect time to complete your goals!"
    }

    mood = moods["mood"] if moods else "Not selected"
    suggestion = suggestions.get(mood, "Choose your mood to get a suggestion.")

    task_html = ""
    for t in tasks:
        status = "✅ " if t["done"] else "⬜ "
        task_html += f"""
        <div class="task">
        <span>{status}{t['task']}</span>
        <form method="POST" action="/toggle/{t['id']}">
        <button>Change</button>
        </form>
        <form method="POST" action="/delete/{t['id']}">
        <button>Delete</button>
        </form>
        </div><hr>
        """

    content = f"""
    <div class="card">
    <h2>Welcome, {session['username']}! 👋</h2>
    <a href="/logout">Logout</a>
    </div>

    <div class="card">
    <h2>How are you feeling today?</h2>
    <form method="POST">
    <button name="mood" value="Happy">😊 Happy</button>
    <button name="mood" value="Sad">😔 Sad</button>
    <button name="mood" value="Stressed">😣 Stressed</button>
    <button name="mood" value="Tired">😴 Tired</button>
    <button name="mood" value="Motivated">🔥 Motivated</button>
    </form>
    <p>Current mood: <b>{mood}</b></p>
    <p>{suggestion}</p>
    </div>

    <div class="card">
    <h2>📚 My Study Tasks</h2>
    <form method="POST" action="/add">
    <input name="task" placeholder="Enter your task" required>
    <button>Add Task</button>
    </form>
    {task_html if task_html else "<p>No tasks yet. Add your first task!</p>"}
    </div>

    <div class="card">
    <h2>📊 My Progress</h2>
    <h3>{completed} / {total} tasks completed</h3>
    <p>Keep learning. Small steps matter!</p>
    <a href="/timer">Open Study Timer</a>
    </div>
    """
    return page(content)

@app.route("/add", methods=["POST"])
def add():
    if not session.get("user_id"):
        return redirect("/")
    task = request.form.get("task","").strip()
    if task:
        con = connect()
        con.execute(
            "INSERT INTO tasks(user_id,task,created_at) VALUES(?,?,?)",
            (session["user_id"],task,datetime.now().isoformat())
        )
        con.commit()
        con.close()
    return redirect("/home")

@app.route("/toggle/<int:task_id>", methods=["POST"])
def toggle(task_id):
    if not session.get("user_id"):
        return redirect("/")
    con = connect()
    con.execute(
        "UPDATE tasks SET done=1-done WHERE id=? AND user_id=?",
        (task_id,session["user_id"])
    )
    con.commit()
    con.close()
    return redirect("/home")

@app.route("/delete/<int:task_id>", methods=["POST"])
def delete(task_id):
    if not session.get("user_id"):
        return redirect("/")
    con = connect()
    con.execute(
        "DELETE FROM tasks WHERE id=? AND user_id=?",
        (task_id,session["user_id"])
    )
    con.commit()
    con.close()
    return redirect("/home")

@app.route("/timer")
def timer():
    if not session.get("user_id"):
        return redirect("/")
    return page("""
    <div class="card">
    <h2>⏱️ Study Timer</h2>
    <h1 id="time">25:00</h1>
    <button onclick="startTimer()">Start</button>
    <button onclick="pauseTimer()">Pause</button>
    <button onclick="resetTimer()">Reset</button>
    <a href="/home">Back Home</a>
    </div>
    <script>
    let seconds=1500, interval=null;
    function show(){
        document.getElementById("time").innerText=
        String(Math.floor(seconds/60)).padStart(2,"0")+":"+
        String(seconds%60).padStart(2,"0");
    }
    function startTimer(){
        if(interval) return;
        interval=setInterval(()=>{
            if(seconds>0){seconds--;show();}
            else{pauseTimer();alert("Study session completed!");}
        },1000);
    }
    function pauseTimer(){
        clearInterval(interval);
        interval=null;
    }
    function resetTimer(){
        pauseTimer();seconds=1500;show();
    }
    show();
    </script>
    """)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(host="127.0.0.1",port=5000,debug=True)
