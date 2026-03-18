import sqlite3
from datetime import datetime
import hashlib
import os

class DB:
    def __init__(self, db_path="leetcode_rag.db"):
        self.db_path = db_path
        self.conn = None
        self.cursor = None
    
    def connect(self):
        """Подключение к SQLite"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row  # Чтобы получать результаты как словари
            self.cursor = self.conn.cursor()
            print("Подключено к базе данных (SQLite)")
            return True
        except Exception as e:
            print(f"Ошибка: {e}")
            return False
    
    def close(self):
        """Закрытие подключения"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        print("Подключение закрыто")
    
    def create_tables(self):
        """Создание таблиц"""
        queries = [
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS user_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER REFERENCES users(id),
                language TEXT DEFAULT 'python'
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
        print("Таблицы созданы")
    
    def hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()
    
    def user_exists(self, email):
        """Проверка, существует ли пользователь"""
        self.cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
        return self.cursor.fetchone() is not None
    
    def register_user(self, email, password):
        try:
            if self.user_exists(email):
                print(f"Пользователь {email} уже существует")
                return self.login_user(email, password)  # Возвращаем его ID
            
            password_hash = self.hash_password(password)
            self.cursor.execute(
                "INSERT INTO users (email, password_hash) VALUES (?, ?)",
                (email, password_hash)
            )
            user_id = self.cursor.lastrowid
            
            self.cursor.execute(
                "INSERT INTO user_settings (user_id) VALUES (?)",
                (user_id,)
            )
            self.conn.commit()
            print(f"Пользователь зарегистрирован: {email}")
            return user_id
        except Exception as e:
            self.conn.rollback()
            print(f"Ошибка: {e}")
            return None
    
    def login_user(self, email, password):
        try:
            password_hash = self.hash_password(password)
            self.cursor.execute(
                "SELECT id FROM users WHERE email = ? AND password_hash = ?",
                (email, password_hash)
            )
            result = self.cursor.fetchone()
            return result[0] if result else None
        except Exception as e:
            print(f"Ошибка: {e}")
            return None
    
    def save_query(self, user_id, question, answer=None):
        try:
            self.cursor.execute(
                "INSERT INTO queries (user_id, question, answer) VALUES (?, ?, ?)",
                (user_id, question, answer)
            )
            query_id = self.cursor.lastrowid
            self.conn.commit()
            print(f"Запрос сохранен: ID={query_id}")
            return query_id
        except Exception as e:
            self.conn.rollback()
            print(f"Ошибка: {e}")
            return None
    
    def save_chunks(self, query_id, chunks):
        try:
            for chunk in chunks:
                self.cursor.execute(
                    """
                    INSERT INTO chunks (query_id, problem_title, difficulty, content, similarity)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        query_id,
                        chunk.get('title', ''),
                        chunk.get('difficulty', ''),
                        chunk.get('content', '')[:1000],
                        chunk.get('similarity', 0)
                    )
                )
            self.conn.commit()
            print(f"Сохранено {len(chunks)} чанков")
        except Exception as e:
            self.conn.rollback()
            print(f"Ошибка: {e}")
    
    def get_user_history(self, user_id, limit=10):
        try:
            self.cursor.execute(
                """
                SELECT id, question, answer, created_at 
                FROM queries 
                WHERE user_id = ? 
                ORDER BY created_at DESC 
                LIMIT ?
                """,
                (user_id, limit)
            )
            return self.cursor.fetchall()
        except Exception as e:
            print(f"Ошибка: {e}")
            return []
    
    def get_user_settings(self, user_id):
        try:
            self.cursor.execute(
                "SELECT language FROM user_settings WHERE user_id = ?",
                (user_id,)
            )
            return self.cursor.fetchone()
        except Exception as e:
            print(f"Ошибка: {e}")
            return None
    
    def update_settings(self, user_id, language=None):
        try:
            if language:
                self.cursor.execute(
                    "UPDATE user_settings SET language = ? WHERE user_id = ?",
                    (language, user_id)
                )
                self.conn.commit()
                print("Настройки обновлены")
        except Exception as e:
            self.conn.rollback()
            print(f"Ошибка: {e}")