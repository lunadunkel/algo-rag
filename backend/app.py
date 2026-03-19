import os
import sys
from datetime import datetime, timedelta, timezone
from typing import Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Header, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from jose import JWTError, jwt
from pydantic import BaseModel

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 72

# находим корневую папку проекта
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from database.db import DB
from rag.retriever import get_retriever
from backend.llm import get_ai_response

app = FastAPI(title="AlgoRag API")

# разрешаем запросы с фронтенда
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# подключение к бд
def get_db():
    db = DB(os.getenv("DB_PATH", os.path.join(BASE_DIR, "leetcode_rag.db")))
    db.connect()
    db.create_tables()
    db.migrate()
    return db


# создаём jwt токен для пользователя
def create_token(user_id):
    expire = datetime.now(timezone.utc) + timedelta(hours=TOKEN_EXPIRE_HOURS)
    return jwt.encode({"sub": str(user_id), "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)


# проверяем токен и достаём user_id
def decode_token(token):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return int(payload["sub"])
    except JWTError:
        raise HTTPException(status_code=401, detail="невалидный токен")


# dependency для fastapi — читает заголовок Authorization
async def auth(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="нет токена авторизации")
    return decode_token(authorization[7:])


# схемы запросов
class RegisterRequest(BaseModel):
    name: str
    email: str
    username: str
    password: str
    known_topics: list = []
    learning_style: str = "normal"


class LoginRequest(BaseModel):
    email: str
    password: str


class ChatRequest(BaseModel):
    message: str
    task_context: str = ""


# регистрация
@app.post("/api/register")
def register(body: RegisterRequest):
    db = get_db()
    try:
        user_id = db.register_user(
            email=body.email,
            password=body.password,
            name=body.name,
            username=body.username,
        )
        if user_id is None:
            raise HTTPException(status_code=409, detail="email или username уже занят")

        db.save_onboarding(user_id, body.known_topics, body.learning_style)
        token = create_token(user_id)
        profile = db.get_user_profile(user_id)
        print(f"новый пользователь: {body.email}")
        return {"ok": True, "token": token, "user": profile}
    finally:
        db.close()


# вход
@app.post("/api/login")
def login(body: LoginRequest):
    db = get_db()
    try:
        user_id = db.login_user(body.email, body.password)
        if user_id is None:
            raise HTTPException(status_code=401, detail="неверный email или пароль")
        token = create_token(user_id)
        profile = db.get_user_profile(user_id)
        print(f"вход: {body.email}")
        return {"ok": True, "token": token, "user": profile}
    finally:
        db.close()


# получить данные текущего пользователя
@app.get("/api/me")
def me(user_id: int = Depends(auth)):
    db = get_db()
    try:
        profile = db.get_user_profile(user_id)
        if not profile:
            raise HTTPException(status_code=404, detail="пользователь не найден")
        return profile
    finally:
        db.close()


# чат с ai-помощником
@app.post("/api/chat")
def chat(body: ChatRequest, user_id: int = Depends(auth)):
    db = get_db()
    try:
        profile = db.get_user_profile(user_id)
        if not profile:
            raise HTTPException(status_code=404, detail="пользователь не найден")

        # ищем похожие чанки в faiss
        retriever = get_retriever()
        rag_chunks = retriever.retrieve(body.message, k=5)
        print(f"найдено чанков: {len(rag_chunks)}")

        # отправляем запрос в mistral
        answer = get_ai_response(
            user_question=body.message,
            task_context=body.task_context,
            known_topics=profile["known_topics"],
            learning_style=profile["learning_style"],
            rag_chunks=rag_chunks,
        )

        # сохраняем историю
        query_id = db.save_query(user_id, body.message, answer)
        if query_id:
            db.save_chunks(query_id, rag_chunks)

        return {"ok": True, "answer": answer}
    finally:
        db.close()


# учебный план — порядок фиксирован
CURRICULUM = [
    {"id": "algorithms_intro", "title": "Что такое алгоритм",           "category": "Введение",         "tasks": 9, "url_topic": "algorithms",    "onb_key": None},
    {"id": "variables",        "title": "Переменные и типы данных",      "category": "Основы",           "tasks": 9, "url_topic": "variables",     "onb_key": "Переменные и типы"},
    {"id": "loops",            "title": "Циклы и условия",               "category": "Основы",           "tasks": 9, "url_topic": "loops",         "onb_key": "Циклы и условия"},
    {"id": "functions",        "title": "Функции",                       "category": "Основы",           "tasks": 9, "url_topic": "functions",     "onb_key": "Функции"},
    {"id": "recursion",        "title": "Рекурсия",                      "category": "Основы",           "tasks": 9, "url_topic": "recursion",     "onb_key": "Рекурсия"},
    {"id": "arrays",           "title": "Массивы: базовые операции",     "category": "Структуры данных", "tasks": 9, "url_topic": "arrays",        "onb_key": "Массивы"},
    {"id": "arrays2d",         "title": "Двумерные массивы",             "category": "Структуры данных", "tasks": 9, "url_topic": "arrays2d",      "onb_key": "Массивы"},
    {"id": "linked_lists",     "title": "Связные списки",                "category": "Структуры данных", "tasks": 9, "url_topic": "linked_lists",  "onb_key": "Связные списки"},
    {"id": "stacks_queues",    "title": "Стеки и очереди",               "category": "Структуры данных", "tasks": 9, "url_topic": "stacks",        "onb_key": "Стеки и очереди"},
    {"id": "hashtables",       "title": "Хэш-таблицы",                   "category": "Структуры данных", "tasks": 9, "url_topic": "hashtables",    "onb_key": "Хэш-таблицы"},
    {"id": "trees",            "title": "Деревья",                       "category": "Структуры данных", "tasks": 9, "url_topic": "trees",         "onb_key": "Деревья"},
    {"id": "graphs",           "title": "Графы",                         "category": "Алгоритмы",        "tasks": 9, "url_topic": "graphs",        "onb_key": "Графы"},
    {"id": "sorting",          "title": "Сортировки",                    "category": "Алгоритмы",        "tasks": 9, "url_topic": "sorting",       "onb_key": "Сортировки"},
    {"id": "binary_search",    "title": "Бинарный поиск",                "category": "Алгоритмы",        "tasks": 9, "url_topic": "binary_search", "onb_key": "Бинарный поиск"},
    {"id": "dp",               "title": "Динамическое программирование", "category": "Алгоритмы",        "tasks": 9, "url_topic": "dp",            "onb_key": "Динамическое программирование"},
    {"id": "greedy",           "title": "Жадные алгоритмы",              "category": "Алгоритмы",        "tasks": 9, "url_topic": "greedy",        "onb_key": "Жадные алгоритмы"},
]


def build_roadmap(known_topics, completed_topics):
    # объединяем темы из онбординга и реально пройденные
    done_set = set(known_topics) | set(completed_topics)
    current_found = False
    result = []

    for i, topic in enumerate(CURRICULUM):
        onb_key = topic["onb_key"]
        topic_id = topic["id"]
        url_topic = topic["url_topic"]

        # тема пройдена если совпадает onb_key, id или url_topic
        is_done = (
            (onb_key is not None and onb_key in done_set)
            or topic_id in done_set
            or url_topic in done_set
        )

        if is_done:
            status = "done"
        elif not current_found:
            status = "current"
            current_found = True
        else:
            status = "locked"

        result.append({**topic, "status": status, "number": i + 1})

    return result


@app.get("/api/roadmap")
def roadmap(user_id: int = Depends(auth)):
    db = get_db()
    try:
        profile = db.get_user_profile(user_id)
        if not profile:
            raise HTTPException(status_code=404, detail="пользователь не найден")
        topics = build_roadmap(profile["known_topics"], profile.get("completed_topics", []))
        return {"ok": True, "topics": topics}
    finally:
        db.close()


class CompleteTopicRequest(BaseModel):
    topic_key: str


@app.post("/api/progress/topic")
def complete_topic(body: CompleteTopicRequest, user_id: int = Depends(auth)):
    db = get_db()
    try:
        print(f"завершена тема: {body.topic_key}")
        db.complete_topic(user_id, body.topic_key)

        # возвращаем следующую тему
        profile = db.get_user_profile(user_id)
        topics = build_roadmap(profile["known_topics"], profile.get("completed_topics", []))
        next_topic = next((t for t in topics if t["status"] == "current"), None)
        return {"ok": True, "next_topic": next_topic}
    finally:
        db.close()


@app.get("/api/progress")
def progress(user_id: int = Depends(auth)):
    db = get_db()
    try:
        profile = db.get_user_profile(user_id)
        history = db.get_user_history(user_id, limit=20)
        return {"user": profile, "total_queries": len(history)}
    finally:
        db.close()


class UpdateProfileRequest(BaseModel):
    name: Optional[str] = None
    username: Optional[str] = None
    learning_style: Optional[str] = None


@app.put("/api/profile")
def update_profile(body: UpdateProfileRequest, user_id: int = Depends(auth)):
    db = get_db()
    try:
        db.update_profile(user_id, body.name, body.username, body.learning_style)
        profile = db.get_user_profile(user_id)
        return {"ok": True, "user": profile}
    finally:
        db.close()


@app.delete("/api/progress")
def reset_progress(user_id: int = Depends(auth)):
    db = get_db()
    try:
        db.reset_progress(user_id)
        return {"ok": True}
    finally:
        db.close()


# отдаём фронтенд
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
if os.path.isdir(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
