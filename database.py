import sqlite3

class Database:
    def __init__(self, db_file):
        self.connection = sqlite3.connect(db_file)
        self.cursor = self.connection.cursor()
        self.create_tables()

    def create_tables(self):
        # Foydalanuvchilar jadvali
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            full_name TEXT,
            username TEXT,
            videos_watched INTEGER DEFAULT 0,
            tests_completed INTEGER DEFAULT 0,
            last_grade INTEGER
        )""")
        
        # Adminlar jadvali
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY
        )""")
        
        # Video darsliklar jadvali
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            file_id TEXT
        )""")
        
        # Testlar jadvali
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT,
            options TEXT,
            correct_option INTEGER
        )""")
        
        # Foydalanuvchi test natijalari (qayta ishlashni cheklash uchun)
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS test_results (
            user_id INTEGER,
            test_id INTEGER,
            grade INTEGER,
            PRIMARY KEY (user_id, test_id)
        )""")
        
        self.connection.commit()

    def add_user(self, user_id, full_name, username):
        self.cursor.execute("INSERT OR IGNORE INTO users (user_id, full_name, username) VALUES (?, ?, ?)", (user_id, full_name, username))
        self.connection.commit()

    def get_user(self, user_id):
        return self.cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()

    def update_user_stats(self, user_id, video=False, test=False, grade=None):
        if video:
            self.cursor.execute("UPDATE users SET videos_watched = videos_watched + 1 WHERE user_id = ?", (user_id,))
        if test:
            self.cursor.execute("UPDATE users SET tests_completed = tests_completed + 1, last_grade = ? WHERE user_id = ?", (grade, user_id))
        self.connection.commit()

    def get_all_users(self):
        return self.cursor.execute("SELECT * FROM users").fetchall()

    def add_admin(self, user_id):
        count = self.cursor.execute("SELECT COUNT(*) FROM admins").fetchone()[0]
        if count < 4:
            self.cursor.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (user_id,))
            self.connection.commit()
            return True
        return False

    def remove_admin(self, user_id):
        self.cursor.execute("DELETE FROM admins WHERE user_id = ?", (user_id,))
        self.connection.commit()

    def is_admin(self, user_id):
        return self.cursor.execute("SELECT * FROM admins WHERE user_id = ?", (user_id,)).fetchone() is not None

    def get_admins(self):
        return self.cursor.execute("SELECT user_id FROM admins").fetchall()

    def add_video(self, title, file_id):
        self.cursor.execute("INSERT INTO videos (title, file_id) VALUES (?, ?)", (title, file_id))
        self.connection.commit()

    def get_videos(self):
        return self.cursor.execute("SELECT * FROM videos").fetchall()

    def get_video_by_id(self, video_id):
        return self.cursor.execute("SELECT * FROM videos WHERE id = ?", (video_id,)).fetchone()

    def add_test(self, question, options, correct_option):
        self.cursor.execute("INSERT INTO tests (question, options, correct_option) VALUES (?, ?, ?)", (question, options, correct_option))
        self.connection.commit()

    def get_tests(self):
        return self.cursor.execute("SELECT * FROM tests").fetchall()

    def get_test_by_id(self, test_id):
        return self.cursor.execute("SELECT * FROM tests WHERE id = ?", (test_id,)).fetchone()

    def save_test_result(self, user_id, test_id, grade):
        self.cursor.execute("INSERT OR REPLACE INTO test_results (user_id, test_id, grade) VALUES (?, ?, ?)", (user_id, test_id, grade))
        self.connection.commit()

    def get_test_result(self, user_id, test_id):
        return self.cursor.execute("SELECT grade FROM test_results WHERE user_id = ? AND test_id = ?", (user_id, test_id)).fetchone()

    def get_stats(self):
        user_count = self.cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        active_test_takers = self.cursor.execute("SELECT COUNT(DISTINCT user_id) FROM test_results").fetchone()[0]
        return user_count, active_test_takers
