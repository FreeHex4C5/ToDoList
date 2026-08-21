import http.server
import socketserver
import pathlib
import urllib.parse
from db import init_db, hash_password, get_current_time_str, DB_PATH
import sqlite3

PORT = 8060
STATIC_DIR = pathlib.Path("static").resolve()

class MyHandler(http.server.SimpleHTTPRequestHandler):

    # -----------------------------
    # REDIRECT HELPER
    # -----------------------------
    def redirect(self, url):
        self.send_response(302)
        self.send_header("Location", url)
        self.end_headers()

    # -----------------------------
    # GET ROUTES
    # -----------------------------
    def do_GET(self):
        if self.path == "/" or self.path == "":
            self.redirect("/login.html")
            return
        elif self.path == "/tasks":
            self.handle_get_tasks()
        elif self.path == "/logout":
            self.handle_logout()
        else:
            return super().do_GET()

    # -----------------------------
    # POST ROUTES
    # -----------------------------
    def do_POST(self):
        if self.path == "/signup":
            self.handle_signup()
        elif self.path == "/login":
            self.handle_login()
        elif self.path == "/add_task":
            self.handle_add_task()
        elif self.path == "/edit_task":
            self.handle_edit_task()
        elif self.path == "/done_task":
            self.handle_done_task()
        elif self.path == "/delete_task":
            self.handle_delete_task()
        else:
            self.send_error(404, "Not Found")

    # -----------------------------
    # SIGNUP
    # -----------------------------
    def handle_signup(self):
        length = int(self.headers.get('Content-Length'))
        body = self.rfile.read(length).decode("utf-8")

        data = urllib.parse.parse_qs(body)
        username = data.get("username", [""])[0]
        password = data.get("password", [""])[0]

        if not username or not password:
            self.respond_text("نام کاربری و رمز عبور لازم است.")
            return

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                (username, hash_password(password), get_current_time_str())
            )
            conn.commit()
            self.redirect("/login.html")
        except sqlite3.IntegrityError:
            self.respond_text("این نام کاربری قبلاً ثبت شده است.")
        finally:
            conn.close()

    # -----------------------------
    # LOGIN
    # -----------------------------
    def handle_login(self):
        length = int(self.headers.get('Content-Length'))
        body = self.rfile.read(length).decode("utf-8")

        data = urllib.parse.parse_qs(body)
        username = data.get("username", [""])[0]
        password = data.get("password", [""])[0]

        if not username or not password:
            self.respond_text("نام کاربری و رمز عبور لازم است.")
            return

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()
        conn.close()

        if row is None:
            self.respond_text("کاربر پیدا نشد.")
            return

        user_id, password_hash_db = row

        if hash_password(password) != password_hash_db:
            self.respond_text("رمز عبور اشتباه است.")
            return

        session_value = str(user_id)

        self.send_response(302)
        self.send_header("Set-Cookie", f"session={session_value}; Path=/")
        self.send_header("Location", "/manage_tasks.html")
        self.end_headers()

    # -----------------------------
    # LOGOUT
    # -----------------------------
    def handle_logout(self):
        self.send_response(302)
        self.send_header("Set-Cookie", "session=; Path=/; Max-Age=0")
        self.send_header("Location", "/login.html")
        self.end_headers()

    # -----------------------------
    # ADD TASK
    # -----------------------------
    def handle_add_task(self):
        user_id = self.get_user_id()
        if not user_id:
            self.redirect("/login.html")
            return

        length = int(self.headers.get('Content-Length'))
        body = self.rfile.read(length).decode("utf-8")

        data = urllib.parse.parse_qs(body)
        title = data.get("title", [""])[0]
        description = data.get("description", [""])[0]

        if not title:
            self.respond_text("عنوان Task لازم است.")
            return

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO tasks (user_id, title, description, created_at) VALUES (?, ?, ?, ?)",
            (user_id, title, description, get_current_time_str())
        )

        conn.commit()
        conn.close()

        self.redirect("/manage_tasks.html")

    # -----------------------------
    # EDIT TASK
    # -----------------------------
    def handle_edit_task(self):
        user_id = self.get_user_id()
        if not user_id:
            self.redirect("/login.html")
            return

        length = int(self.headers.get('Content-Length'))
        body = self.rfile.read(length).decode("utf-8")
        data = urllib.parse.parse_qs(body)

        task_id = data.get("id", [""])[0]
        title = data.get("title", [""])[0]
        description = data.get("description", [""])[0]

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute(
            "UPDATE tasks SET title = ?, description = ?, updated_at = ? WHERE id = ? AND user_id = ?",
            (title, description, get_current_time_str(), task_id, user_id)
        )

        conn.commit()
        conn.close()

        self.redirect("/manage_tasks.html")

    # -----------------------------
    # DONE TASK
    # -----------------------------
    def handle_done_task(self):
        user_id = self.get_user_id()
        if not user_id:
            self.redirect("/login.html")
            return

        length = int(self.headers.get('Content-Length'))
        body = self.rfile.read(length).decode("utf-8")
        data = urllib.parse.parse_qs(body)

        task_id = data.get("id", [""])[0]

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute(
            "UPDATE tasks SET is_done = 1, updated_at = ? WHERE id = ? AND user_id = ?",
            (get_current_time_str(), task_id, user_id)
        )

        conn.commit()
        conn.close()

        self.redirect("/manage_tasks.html")

    # -----------------------------
    # DELETE TASK
    # -----------------------------
    def handle_delete_task(self):
        user_id = self.get_user_id()
        if not user_id:
            self.redirect("/login.html")
            return

        length = int(self.headers.get('Content-Length'))
        body = self.rfile.read(length).decode("utf-8")
        data = urllib.parse.parse_qs(body)

        task_id = data.get("id", [""])[0]

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute(
            "DELETE FROM tasks WHERE id = ? AND user_id = ?",
            (task_id, user_id)
        )

        conn.commit()
        conn.close()

        self.redirect("/manage_tasks.html")

    # -----------------------------
    # GET TASKS
    # -----------------------------
    def handle_get_tasks(self):
        user_id = self.get_user_id()
        if not user_id:
            self.redirect("/login.html")
            return

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute(
            "SELECT id, title, description, is_done FROM tasks WHERE user_id = ? ORDER BY id DESC",
            (user_id,)
        )
        rows = cursor.fetchall()
        conn.close()

        output = ""
        for task in rows:
            tid, title, desc, done = task
            status = "✔️ انجام شده" if done else "❗ انجام نشده"
            output += f"{tid}|{title}|{desc}|{status}\n"

        if not output:
            output = "EMPTY"

        self.respond_text(output)

    # -----------------------------
    # HELPERS
    # -----------------------------
    def get_user_id(self):
        cookie = self.headers.get("Cookie")
        if not cookie or "session=" not in cookie:
            return None
        try:
            return int(cookie.split("session=")[-1].split(";")[0])
        except:
            return None

    def respond_text(self, text):
        encoded = text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def translate_path(self, path):
        return str(STATIC_DIR / path.lstrip("/"))

def main():
    init_db()
    print(f"Server running at http://localhost:{PORT}")
    with socketserver.TCPServer(("", PORT), MyHandler) as httpd:
        httpd.serve_forever()

if __name__ == "__main__":
    main()
