import sqlite3
import hashlib
import json


class DB:
    def __init__(self, db_path="leetcode_rag.db"):
        self.db_path = db_path
        self.conn = None
        self.cursor = None

    def connect(self):
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row
            self.cursor = self.conn.cursor()
            return True
        except Exception as e:
            print(f"ошибка подключения к бд: {e}")
            return False

    def migrate(self):
        # добавляем новые колонки если их ещё нет
        migrations = [
            "ALTER TABLE users ADD COLUMN name TEXT",
            "ALTER TABLE users ADD COLUMN username TEXT",
            "ALTER TABLE user_settings ADD COLUMN known_topics TEXT DEFAULT '[]'",
            "ALTER TABLE user_settings ADD COLUMN learning_style TEXT DEFAULT 'normal'",
            "ALTER TABLE user_settings ADD COLUMN completed_topics TEXT DEFAULT '[]'",
        ]
        for sql in migrations:
            try:
                self.cursor.execute(sql)
            except Exception:
                pass  # колонка уже есть, пропускаем
        self.conn.commit()

    def create_tables(self):
        # создаём таблицы если не существуют
        queries = [
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                username TEXT UNIQUE,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS user_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER REFERENCES users(id),
                language TEXT DEFAULT 'python',
                known_topics TEXT DEFAULT '[]',
                learning_style TEXT DEFAULT 'normal'
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS queries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER REFERENCES users(id),
                question TEXT NOT NULL,
                answer TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query_id INTEGER REFERENCES queries(id),
                problem_title TEXT,
                difficulty TEXT,
                content TEXT,
                similarity REAL
            )
            """
        ]
        for query in queries:
            self.cursor.execute(query)
        self.conn.commit()

    def hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()

    def user_exists(self, email):
        self.cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
        return self.cursor.fetchone() is not None

    def username_exists(self, username):
        self.cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        return self.cursor.fetchone() is not None

    def register_user(self, email, password, name=None, username=None):
        try:
            if self.user_exists(email):
                return None
            if username and self.username_exists(username):
                return None

            password_hash = self.hash_password(password)
            self.cursor.execute(
                "INSERT INTO users (email, password_hash, name, username) VALUES (?, ?, ?, ?)",
                (email, password_hash, name, username)
            )
            user_id = self.cursor.lastrowid

            # создаём настройки для нового пользователя
            self.cursor.execute(
                "INSERT INTO user_settings (user_id) VALUES (?)",
                (user_id,)
            )
            self.conn.commit()
            print(f"зарегистрирован пользователь: {email}")
            return user_id
        except Exception as e:
            self.conn.rollback()
            print(f"ошибка регистрации: {e}")
            return None

    def login_user(self, email_or_username, password):
        try:
            password_hash = self.hash_password(password)
            self.cursor.execute(
                """SELECT id FROM users
                   WHERE (email = ? OR username = ?) AND password_hash = ?""",
                (email_or_username, email_or_username, password_hash)
            )
            result = self.cursor.fetchone()
            return result[0] if result else None
        except Exception as e:
            print(f"ошибка входа: {e}")
            return None

    def save_onboarding(self, user_id, known_topics, learning_style):
        try:
            topics_json = json.dumps(known_topics, ensure_ascii=False)
            self.cursor.execute(
                "UPDATE user_settings SET known_topics = ?, learning_style = ? WHERE user_id = ?",
                (topics_json, learning_style, user_id)
            )
            self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            print(f"ошибка сохранения онбординга: {e}")

    def get_user_profile(self, user_id):
        try:
            self.cursor.execute(
                """SELECT u.id, u.name, u.username, u.email,
                          s.known_topics, s.learning_style, s.language,
                          s.completed_topics
                   FROM users u
                   LEFT JOIN user_settings s ON s.user_id = u.id
                   WHERE u.id = ?""",
                (user_id,)
            )
            row = self.cursor.fetchone()
            if not row:
                return None
            return {
                "id": row[0],
                "name": row[1],
                "username": row[2],
                "email": row[3],
                "known_topics": json.loads(row[4] or "[]"),
                "learning_style": row[5] or "normal",
                "language": row[6] or "python",
                "completed_topics": json.loads(row[7] or "[]"),
            }
        except Exception as e:
            print(f"ошибка получения профиля: {e}")
            return None

    def complete_topic(self, user_id, topic_key):
        # добавляем тему в список пройденных
        try:
            self.cursor.execute(
                "SELECT completed_topics FROM user_settings WHERE user_id = ?",
                (user_id,)
            )
            row = self.cursor.fetchone()
            completed = json.loads(row[0] or "[]") if row else []

            if topic_key not in completed:
                completed.append(topic_key)
                self.cursor.execute(
                    "UPDATE user_settings SET completed_topics = ? WHERE user_id = ?",
                    (json.dumps(completed, ensure_ascii=False), user_id)
                )
                self.conn.commit()
                print(f"тема {topic_key} отмечена как пройденная")
        except Exception as e:
            self.conn.rollback()
            print(f"ошибка complete_topic: {e}")

    def save_query(self, user_id, question, answer=None):
        try:
            self.cursor.execute(
                "INSERT INTO queries (user_id, question, answer) VALUES (?, ?, ?)",
                (user_id, question, answer)
            )
            query_id = self.cursor.lastrowid
            self.conn.commit()
            return query_id
        except Exception as e:
            self.conn.rollback()
            print(f"ошибка сохранения запроса: {e}")
            return None

    def save_chunks(self, query_id, chunks):
        try:
            for chunk in chunks:
                self.cursor.execute(
                    """INSERT INTO chunks (query_id, problem_title, difficulty, content, similarity)
                       VALUES (?, ?, ?, ?, ?)""",
                    (
                        query_id,
                        chunk.get("title", ""),
                        chunk.get("difficulty", ""),
                        chunk.get("content", chunk.get("text", ""))[:1000],
                        chunk.get("similarity", 0)
                    )
                )
            self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            print(f"ошибка сохранения чанков: {e}")

    def get_user_history(self, user_id, limit=10):
        try:
            self.cursor.execute(
                """SELECT id, question, answer, created_at
                   FROM queries
                   WHERE user_id = ?
                   ORDER BY created_at DESC
                   LIMIT ?""",
                (user_id, limit)
            )
            return self.cursor.fetchall()
        except Exception as e:
            print(f"ошибка получения истории: {e}")
            return []

    def get_user_settings(self, user_id):
        try:
            self.cursor.execute(
                "SELECT language FROM user_settings WHERE user_id = ?",
                (user_id,)
            )
            return self.cursor.fetchone()
        except Exception as e:
            print(f"ошибка: {e}")
            return None

    def update_settings(self, user_id, language=None):
        try:
            if language:
                self.cursor.execute(
                    "UPDATE user_settings SET language = ? WHERE user_id = ?",
                    (language, user_id)
                )
                self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            print(f"ошибка обновления настроек: {e}")

    def update_profile(self, user_id, name=None, username=None, learning_style=None):
        try:
            if name is not None and username is not None:
                self.cursor.execute(
                    "UPDATE users SET name = ?, username = ? WHERE id = ?",
                    (name, username, user_id)
                )
            elif name is not None:
                self.cursor.execute(
                    "UPDATE users SET name = ? WHERE id = ?",
                    (name, user_id)
                )
            elif username is not None:
                self.cursor.execute(
                    "UPDATE users SET username = ? WHERE id = ?",
                    (username, user_id)
                )
            if learning_style is not None:
                self.cursor.execute(
                    "UPDATE user_settings SET learning_style = ? WHERE user_id = ?",
                    (learning_style, user_id)
                )
            self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            print(f"ошибка обновления профиля: {e}")

    def reset_progress(self, user_id):
        try:
            # сначала удаляем чанки связанные с запросами пользователя
            self.cursor.execute(
                "DELETE FROM chunks WHERE query_id IN (SELECT id FROM queries WHERE user_id = ?)",
                (user_id,)
            )
            self.cursor.execute(
                "DELETE FROM queries WHERE user_id = ?",
                (user_id,)
            )
            self.conn.commit()
            print(f"прогресс пользователя {user_id} сброшен")
        except Exception as e:
            self.conn.rollback()
            print(f"ошибка сброса прогресса: {e}")

    def close(self):
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
