import requests
import time
import pandas as pd
from bs4 import BeautifulSoup
import concurrent.futures

# обращаемся напрямую к базе данных через GraphQL
GRAPHQL_URL = "https://leetcode.com/graphql"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
    "Content-Type": "application/json",
}

# настройки скорости
# 5 потоков 
MAX_WORKERS = 5 

def clean_html(raw_html):
    # Очищает текст от HTML-тегов
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    return soup.get_text(separator="\n").strip()

def fetch_graphql(query, variables, retries=3):
    """Единая функция для запросов с защитой от блокировки 429 (если слишком много запросов)"""
    for attempt in range(retries):
        try:
            response = requests.post(GRAPHQL_URL, json={"query": query, "variables": variables}, 
                                     headers=HEADERS)
            
            # Если сликшом много запросов на LeetCode
            if response.status_code == 429:
                #print(f"\n[!] Слишком много запросов. Пауза 5 сек (Попытка {attempt + 1}/{retries})...")
                time.sleep(5)
                continue
                
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            time.sleep(3) # Пауза при ошибке сети
            
    return None # Если после всех попыток не получилось

def get_all_problem_slugs():
    
    # Скачивает список всех задач с платформы.
    # LeetCode отдает задачи порциями (пагинация), поэтому используем цикл while.
    
    print("Собираем список всех задач с LeetCode...")
    slugs = []
    skip = 0
    limit = 100
    # titleSlug Уникальный идентификатор задачи в URL
    #  isPaidOnly   # Флаг: платная задача или нет
    query = """
    query problemsetQuestionList($categorySlug: String, $limit: Int, $skip: Int, $filters: QuestionListFilterInput) {
      problemsetQuestionList: questionList(categorySlug: $categorySlug limit: $limit skip: $skip filters: $filters) {
        questions: data {
          titleSlug 
          isPaidOnly
        }
      }
    }
    """
    
    while True:
        variables = {"categorySlug": "", "skip": skip, "limit": limit, "filters": {}}
        data = fetch_graphql(query, variables)
        
        if not data:
            print("Ошибка получения списка задач.")
            break
            
        questions = data["data"]["problemsetQuestionList"]["questions"]
        if not questions:
            break
            
        for q in questions:
            # Берем только бесплатные задачи
            if not q["isPaidOnly"]:
                slugs.append(q["titleSlug"])
                
        skip += limit
        print(f"Собрано {len(slugs)} ссылок...")
        time.sleep(1)
        
    return slugs

def process_single_problem(slug):
    """Функция, которую выполняет каждый отдельный поток. Скачивает условие + решение."""
    # Запрос условия задачи
    query_details = """
    query questionData($titleSlug: String!) {
      question(titleSlug: $titleSlug) {
        title
        difficulty
        content
      }
    }
    """
    data_details = fetch_graphql(query_details, {"titleSlug": slug})
    
    if not data_details or not data_details.get("data", {}).get("question"):
        return None

    question_data = data_details["data"]["question"]
    title = question_data.get("title", slug)
    difficulty = question_data.get("difficulty", "Unknown")
    content = clean_html(question_data.get("content", ""))

    # Запрос популярного решения на Python 3
    query_solution = """
    query communitySolutions($questionSlug: String!, $skip: Int!, $first: Int!, $languageTags: [String!]) {
      questionSolutions(
        filters: {questionSlug: $questionSlug, skip: $skip, first: $first, languageTags: $languageTags}
      ) {
        solutions {
          title
          post {
            content
          }
        }
      }
    }
    """
    data_sol = fetch_graphql(query_solution, {
        "questionSlug": slug, "skip": 0, "first": 1, "languageTags": ["python3"]
    })

    solution_text = "Решение на Python 3 не найдено"
    
    if data_sol and "data" in data_sol and "questionSolutions" in data_sol["data"]:
        solutions = data_sol["data"]["questionSolutions"].get("solutions", [])
        if solutions:
            raw_solution = solutions[0]["post"]["content"]
            solution_text = f"Заголовок: {solutions[0]['title']}\n\n{clean_html(raw_solution)}"

    return {
        "Название": title,
        "Сложность": difficulty,
        "Условие_задачи": content,
        "Решение_и_объяснение": solution_text,
        "Ссылка": f"https://leetcode.com/problems/{slug}/"
    }

def main():
    # сохраняем результат
    csv_filename = "leetcode_all_problems_fast.csv"
    
    slugs = get_all_problem_slugs()
    total_tasks = len(slugs)
    print(f"\nВсего найдено задач для парсинга: {total_tasks}")
    print(f"многопоточный парсинг ({MAX_WORKERS} потоков)...")
    
    # Создаем пустой файл с заголовками
    columns = ["Название", "Сложность", "Условие_задачи", "Решение_и_объяснение", "Ссылка"]
    pd.DataFrame(columns=columns).to_csv(csv_filename, index=False, encoding="utf-8-sig")
    
    completed_count = 0

    # Запускаем пул потоков
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Отдаем все задачи потокам
        future_to_slug = {executor.submit(process_single_problem, slug): slug for slug in slugs}
        
        # as_completed выдает результат сразу, как только любой поток закончил работу над задачей
        for future in concurrent.futures.as_completed(future_to_slug):
            slug = future_to_slug[future]
            completed_count += 1
            
            try:
                record = future.result()
                if record:
                    # Записываем результат в файл (это происходит в главном потоке, так что файл в безопасности)
                    df_row = pd.DataFrame([record])
                    df_row.to_csv(csv_filename, mode='a', header=False, index=False, encoding="utf-8-sig")
                    print(f"[{completed_count}/{total_tasks}] Успешно: {record['Название']} ({record['Сложность']})")
                else:
                    print(f"[{completed_count}/{total_tasks}] ⚠️ Ошибка загрузки данных для: {slug}")
                    
            except Exception as e:
                print(f"[{completed_count}/{total_tasks}] ❌ Критическая ошибка в потоке для {slug}: {e}")

    print("\n Многопоточный парсинг всех задач успешно завершен")
    print(f"Данные сохранены в файл: {csv_filename}")

if __name__ == "__main__":
    import warnings
    warnings.simplefilter(action='ignore', category=FutureWarning)
    main()