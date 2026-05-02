from flask import Flask, render_template_string, redirect, url_for, request, flash, session
import sqlite3, os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "secret123"

DB = "profiles.db"
UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED = {"jpg", "jpeg", "png"}


# ── Helper functions ──────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED


def setup():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                username       TEXT NOT NULL UNIQUE,
                display_name   TEXT NOT NULL,
                image_filename TEXT DEFAULT 'default.png'
            )
        """)
        # Demo account
        conn.execute("INSERT OR IGNORE INTO users (username, display_name) VALUES ('demo','Demo User')")
        conn.commit()


# ── Page Templates ────────────────────────────────────

LOGIN_PAGE = """
<!DOCTYPE html>
<html>
<head>
  <title>Login</title>
  <style>
    body { font-family: Arial; display: flex; justify-content: center; padding-top: 80px; background: #f0f2f5; }
    .box { background: white; padding: 30px; border-radius: 10px; width: 320px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
    h2 { margin-bottom: 20px; }
    input[type=text] { width: 100%; padding: 10px; margin-bottom: 15px; border: 1px solid #ccc; border-radius: 6px; box-sizing: border-box; }
    button { width: 100%; padding: 10px; background: #4A90E2; color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 15px; }
    button:hover { background: #357ABD; }
    .error { background: #f8d7da; color: #721c24; padding: 10px; border-radius: 6px; margin-bottom: 15px; font-size: 14px; }
    p { font-size: 13px; color: #888; margin-top: 15px; }
  </style>
</head>
<body>
  <div class="box">
    <h2>🔐 Login</h2>
    {% for msg in get_flashed_messages() %}
      <div class="error">{{ msg }}</div>
    {% endfor %}
    <form method="POST">
      <input type="text" name="username" placeholder="Enter username" required>
      <button type="submit">Login</button>
    </form>
    <p>Demo account username: <strong>demo</strong></p>
  </div>
</body>
</html>
"""

DASHBOARD_PAGE = """
<!DOCTYPE html>
<html>
<head>
  <title>Dashboard</title>
  <style>
    body { font-family: Arial; display: flex; justify-content: center; padding-top: 60px; background: #f0f2f5; }
    .box { background: white; padding: 30px; border-radius: 10px; width: 360px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); text-align: center; }
    img { width: 120px; height: 120px; border-radius: 50%; object-fit: cover; border: 3px solid #4A90E2; margin-bottom: 15px; }
    h2 { margin-bottom: 5px; }
    p { color: #888; font-size: 14px; margin-bottom: 20px; }
    a { display: inline-block; margin: 5px; padding: 9px 18px; border-radius: 6px; text-decoration: none; font-size: 14px; }
    .edit { background: #4A90E2; color: white; }
    .logout { background: #eee; color: #333; }
    .success { background: #d4edda; color: #155724; padding: 10px; border-radius: 6px; margin-bottom: 15px; font-size: 14px; }
  </style>
</head>
<body>
  <div class="box">
    {% for msg in get_flashed_messages() %}
      <div class="success">{{ msg }}</div>
    {% endfor %}
    <img src="{{ url_for('static', filename='uploads/' + user['image_filename']) }}"
         onerror="this.src='https://ui-avatars.com/api/?name={{ user['display_name'] }}&size=120'">
    <h2>{{ user['display_name'] }}</h2>
    <p>@{{ user['username'] }}</p>
    <a class="edit" href="{{ url_for('edit') }}">✏️ Edit Profile</a>
    <a class="logout" href="{{ url_for('logout') }}">🚪 Logout</a>
  </div>
</body>
</html>
"""

EDIT_PAGE = """
<!DOCTYPE html>
<html>
<head>
  <title>Edit Profile</title>
  <style>
    body { font-family: Arial; display: flex; justify-content: center; padding-top: 60px; background: #f0f2f5; }
    .box { background: white; padding: 30px; border-radius: 10px; width: 360px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
    h2 { margin-bottom: 20px; }
    label { display: block; font-weight: bold; margin-bottom: 5px; font-size: 14px; color: #555; }
    input[type=text], input[type=file] { width: 100%; padding: 10px; margin-bottom: 15px; border: 1px solid #ccc; border-radius: 6px; box-sizing: border-box; }
    .row { display: flex; gap: 10px; }
    button { flex: 1; padding: 10px; background: #4A90E2; color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 14px; }
    button:hover { background: #357ABD; }
    a.cancel { flex: 1; padding: 10px; background: #eee; color: #333; border-radius: 6px; text-decoration: none; font-size: 14px; text-align: center; }
    .error { background: #f8d7da; color: #721c24; padding: 10px; border-radius: 6px; margin-bottom: 15px; font-size: 14px; }
    small { color: #888; font-weight: normal; }
  </style>
</head>
<body>
  <div class="box">
    <h2>✏️ Edit Profile</h2>
    {% for msg in get_flashed_messages() %}
      <div class="error">{{ msg }}</div>
    {% endfor %}
    <form method="POST" enctype="multipart/form-data">
      <label>Display Name</label>
      <input type="text" name="display_name" value="{{ user['display_name'] }}" required>

      <label>Profile Picture <small>(jpg, jpeg, png only)</small></label>
      <input type="file" name="profile_image" accept=".jpg,.jpeg,.png">

      <div class="row">
        <button type="submit">💾 Save</button>
        <a class="cancel" href="{{ url_for('dashboard') }}">Cancel</a>
      </div>
    </form>
  </div>
</body>
</html>
"""


# ── Routes ─────────────────────────────────────────────

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        with get_db() as conn:
            user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user:
            session["user_id"] = user["id"]
            return redirect(url_for("dashboard"))
        flash("Username not found. Try: demo")
    return render_template_string(LOGIN_PAGE)


@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))
    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    return render_template_string(DASHBOARD_PAGE, user=user)


@app.route("/edit", methods=["GET", "POST"])
def edit():
    if "user_id" not in session:
        return redirect(url_for("login"))

    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()

    if request.method == "POST":
        display_name = request.form.get("display_name", "").strip()
        file = request.files.get("profile_image")

        # Validate name
        if not display_name:
            flash("Display name cannot be empty.")
            return render_template_string(EDIT_PAGE, user=user)

        image_filename = None

        # Handle file upload
        if file and file.filename:
            if not allowed_file(file.filename):
                flash("Only .jpg, .jpeg, or .png files are allowed.")
                return render_template_string(EDIT_PAGE, user=user)

            ext = file.filename.rsplit(".", 1)[1].lower()
            safe_name = secure_filename(f"user_{session['user_id']}.{ext}")
            file.save(os.path.join(UPLOAD_FOLDER, safe_name))
            image_filename = safe_name

        # Save to database
        with get_db() as conn:
            if image_filename:
                conn.execute(
                    "UPDATE users SET display_name = ?, image_filename = ? WHERE id = ?",
                    (display_name, image_filename, session["user_id"])
                )
            else:
                conn.execute(
                    "UPDATE users SET display_name = ? WHERE id = ?",
                    (display_name, session["user_id"])
                )
            conn.commit()

        flash("Profile updated successfully! ✓")
        return redirect(url_for("dashboard"))

    return render_template_string(EDIT_PAGE, user=user)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ── Run ────────────────────────────────────────────────

if __name__ == "__main__":
    setup()
    print("\n  ✓ Open your browser and go to: http://127.0.0.1:5000")
    print("  ✓ Login with username: demo\n")
    app.run(debug=True)