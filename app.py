from flask import Flask, render_template, Response, request, redirect, url_for, session, flash
import cv2
import os
import sqlite3
import numpy as np
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = 'smartattend_secret_key_2025'   # Change this in production!

# ─────────────────────────────────────────────
#  Admin credentials (hardcoded for simplicity)
#  Replace with DB-backed auth for production
# ─────────────────────────────────────────────
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'admin123'

# ─────────────────────────────────────────────
#  Load Haar Cascade
# ─────────────────────────────────────────────
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
)

# ─────────────────────────────────────────────
#  Load face dataset  (folder: image/)
#  File name format:  PersonName.jpg  (or .png)
# ─────────────────────────────────────────────
path = 'image'
images = []
names  = []

if not os.path.exists(path):
    print("❌  'image' folder not found. Create it and add face photos.")
else:
    for file in os.listdir(path):
        img = cv2.imread(f"{path}/{file}")
        if img is not None:
            images.append(img)
            names.append(file.split('.')[0])
    print(f"✅  Loaded {len(images)} face(s): {names}")

# Prevent duplicate attendance entries within one server session
marked_names = set()


# ─────────────────────────────────────────────
#  Helper: login_required decorator
# ─────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'logged_in' not in session:
            flash('Please log in to access the dashboard.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ─────────────────────────────────────────────
#  Face comparison utility
# ─────────────────────────────────────────────
def compare_faces(face1, face2):
    face1 = cv2.resize(face1, (100, 100))
    face2 = cv2.resize(face2, (100, 100))
    face1 = cv2.cvtColor(face1, cv2.COLOR_BGR2GRAY)
    face2 = cv2.cvtColor(face2, cv2.COLOR_BGR2GRAY)
    return np.linalg.norm(face1 - face2)


# ─────────────────────────────────────────────
#  Database: mark attendance
# ─────────────────────────────────────────────
def mark_attendance(name):
    if name not in marked_names:
        now  = datetime.now()
        date = now.strftime("%Y-%m-%d")
        time = now.strftime("%H:%M:%S")

        conn   = sqlite3.connect("attendance.db")
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                date TEXT,
                time TEXT
            )
        """)
        cursor.execute(
            "INSERT INTO attendance (name, date, time) VALUES (?, ?, ?)",
            (name, date, time)
        )
        conn.commit()
        conn.close()

        marked_names.add(name)
        print(f"📋  Marked attendance: {name} at {time}")


# ─────────────────────────────────────────────
#  Camera stream generator
# ─────────────────────────────────────────────
def generate_frames():
    # CAP_DSHOW works on Windows; remove it on Linux/Mac
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    while True:
        success, img = cap.read()

        if not success or img is None:
            print("⚠️  Camera frame failed, retrying…")
            continue

        gray  = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            face      = img[y:y+h, x:x+w]
            best_match = "Unknown"
            min_diff  = float('inf')

            for i, stored_img in enumerate(images):
                diff = compare_faces(face, stored_img)
                if diff < min_diff:
                    min_diff   = diff
                    best_match = names[i]

            if min_diff < 3000:
                label = best_match.upper()
                mark_attendance(label)
                color = (0, 255, 0)   # green for known face
            else:
                label = "Unknown"
                color = (0, 0, 255)   # red for unknown

            cv2.rectangle(img, (x, y), (x+w, y+h), color, 2)
            cv2.putText(img, label, (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)

        ret, buffer = cv2.imencode('.jpg', img)
        frame = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')


# ═════════════════════════════════════════════
#  ROUTES
# ═════════════════════════════════════════════

# ── Root: redirect based on auth state ───────
@app.route('/')
def index():
    if 'logged_in' in session:
        return redirect(url_for('home'))
    return redirect(url_for('login'))


# ── Login ─────────────────────────────────────
@app.route('/login', methods=['GET', 'POST'])
def login():
    # Already logged in → go to dashboard
    if 'logged_in' in session:
        return redirect(url_for('home'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['logged_in'] = True
            session['username']  = username
            flash(f'Welcome back, {username.capitalize()}!', 'success')
            return redirect(url_for('home'))
        else:
            flash('Invalid username or password. Please try again.', 'error')
            return redirect(url_for('login'))

    return render_template('login.html')


# ── Logout ────────────────────────────────────
@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('login'))


# ── Dashboard / Home ──────────────────────────
@app.route('/home')
@login_required
def home():
    # Pull stats for the dashboard cards
    conn   = sqlite3.connect("attendance.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, date TEXT, time TEXT
        )
    """)

    today = datetime.now().strftime("%Y-%m-%d")

    # Total records
    cursor.execute("SELECT COUNT(*) FROM attendance")
    total_records = cursor.fetchone()[0]

    # Marked today
    cursor.execute("SELECT COUNT(*) FROM attendance WHERE date = ?", (today,))
    today_count = cursor.fetchone()[0]

    # Unique people ever recorded
    cursor.execute("SELECT COUNT(DISTINCT name) FROM attendance")
    unique_count = cursor.fetchone()[0]

    # Recent 5 recognitions for sidebar log
    cursor.execute(
        "SELECT name, time FROM attendance ORDER BY id DESC LIMIT 5"
    )
    recent_rows = cursor.fetchall()
    recent_attendance = [{'name': r[0], 'time': r[1]} for r in recent_rows]

    conn.close()

    # Attendance percentage (today vs registered faces)
    total_registered = len(names) if names else 1
    attendance_pct   = min(int((today_count / total_registered) * 100), 100)

    return render_template(
        'index.html',
        username         = session.get('username', 'Admin'),
        total_records    = total_records,
        today_count      = today_count,
        unique_count     = unique_count,
        attendance_pct   = attendance_pct,
        total_registered = total_registered,
        recent_attendance= recent_attendance,
        now              = datetime.now(),
    )


# ── Live video stream ─────────────────────────
@app.route('/video')
@login_required
def video():
    return Response(
        generate_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


# ── Attendance table ──────────────────────────
@app.route('/view')
@login_required
def view():
    conn   = sqlite3.connect("attendance.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, date TEXT, time TEXT
        )
    """)
    cursor.execute("SELECT name, date, time FROM attendance ORDER BY id DESC")
    data = cursor.fetchall()

    today = datetime.now().strftime("%Y-%m-%d")
    cursor.execute("SELECT COUNT(*) FROM attendance WHERE date = ?", (today,))
    today_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(DISTINCT name) FROM attendance")
    unique_count = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "view.html",
        data         = data,
        today_count  = today_count,
        unique_count = unique_count,
        today        = today,
    )


# ═════════════════════════════════════════════
#  RUN
# ═════════════════════════════════════════════
if __name__ == "__main__":
    app.run(debug=True)
