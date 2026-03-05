"""Extract date/year text from file.db urls_0~urls_39 into date.db done table."""

import csv
import os
import re
import sqlite3
from typing import Dict, List, Optional, Set, Tuple

from openai import OpenAI

FILE_DB = "file.db"
DATE_DB = "date.db"
REGEX_CSV = "regex.csv"
YEAR_REGEX_CSV = "year_regex.csv"
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=BASE_URL) if DEEPSEEK_API_KEY else None

DEFAULT_YEAR_REGEX = r"\b(19\d{2}|20\d{2})\b"
REGEX: List[str] = []
YEAR_REGEX: List[str] = [DEFAULT_YEAR_REGEX]
YEAR_REGEX_BY_DATE_REGEX: Dict[str, str] = {}
YEAR_REGEX_GEN_FAILED: Set[str] = set()
COMPILED_REGEX: Dict[str, re.Pattern[str]] = {}


def load_regex_from_csv() -> None:
    global REGEX
    REGEX = []
    if not os.path.exists(REGEX_CSV):
        return

    with open(REGEX_CSV, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            pattern = (row.get("pattern") or "").strip()
            if pattern:
                REGEX.append(pattern)


def save_regex_to_csv(pattern: str) -> None:
    if pattern in REGEX:
        return

    file_exists = os.path.exists(REGEX_CSV)
    with open(REGEX_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["pattern"])
        writer.writerow([pattern])
    REGEX.append(pattern)


def load_year_regex_from_csv() -> None:
    global YEAR_REGEX, YEAR_REGEX_BY_DATE_REGEX, YEAR_REGEX_GEN_FAILED
    YEAR_REGEX = [DEFAULT_YEAR_REGEX]
    YEAR_REGEX_BY_DATE_REGEX = {}
    YEAR_REGEX_GEN_FAILED = set()
    if not os.path.exists(YEAR_REGEX_CSV):
        return

    with open(YEAR_REGEX_CSV, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            pattern = (row.get("pattern") or "").strip()
            date_pattern = (row.get("date_pattern") or "").strip()
            year_pattern = (row.get("year_pattern") or "").strip()

            if date_pattern and year_pattern:
                YEAR_REGEX_BY_DATE_REGEX[date_pattern] = year_pattern
                if year_pattern not in YEAR_REGEX:
                    YEAR_REGEX.append(year_pattern)
            elif pattern and pattern not in YEAR_REGEX:
                YEAR_REGEX.append(pattern)


def save_year_regex_to_csv(year_pattern: str, date_pattern: Optional[str] = None) -> None:
    if date_pattern:
        if YEAR_REGEX_BY_DATE_REGEX.get(date_pattern) == year_pattern:
            return
        YEAR_REGEX_BY_DATE_REGEX[date_pattern] = year_pattern

    if year_pattern not in YEAR_REGEX:
        YEAR_REGEX.append(year_pattern)

    file_exists = os.path.exists(YEAR_REGEX_CSV)
    with open(YEAR_REGEX_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["date_pattern", "year_pattern"])
        writer.writerow([date_pattern or "", year_pattern])


def ensure_done_year_column(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(done)")
    columns = [col[1] for col in cur.fetchall()]
    if "year" not in columns:
        cur.execute("ALTER TABLE done ADD COLUMN year INTEGER")
        conn.commit()


def init_date_db() -> None:
    conn = sqlite3.connect(DATE_DB)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS done (
            id INTEGER,
            total_url TEXT,
            extracted_date TEXT,
            raw_list TEXT,
            status TEXT,
            source_table TEXT,
            year INTEGER
        )
        """
    )
    conn.commit()
    ensure_done_year_column(conn)
    conn.close()


def table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    cur = conn.cursor()
    cur.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=? LIMIT 1",
        (table_name,),
    )
    return cur.fetchone() is not None


def fetch_processed_ids() -> Set[int]:
    conn = sqlite3.connect(DATE_DB)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT id FROM done")
    rows = cur.fetchall()
    conn.close()
    return {int(row[0]) for row in rows if row and row[0] is not None}


def fetch_pending_records() -> List[Tuple[int, str, str, str, str]]:
    """Read (id, host, url, list, source_table) from urls_0~urls_39.

    Skip duplicated ids both already in date.db.done and repeated across urls_* tables.
    """
    processed_ids = fetch_processed_ids()
    seen_ids = set(processed_ids)
    result: List[Tuple[int, str, str, str, str]] = []

    conn = sqlite3.connect(FILE_DB)
    cur = conn.cursor()

    for idx in range(40):
        table_name = f"urls_{idx}"
        if not table_exists(conn, table_name):
            continue

        cur.execute(f'SELECT id, host, url, "list" FROM {table_name}')
        for row in cur:
            if len(row) != 4:
                continue
            record_id, host, url, list_text = row
            if record_id is None or record_id in seen_ids:
                continue
            seen_ids.add(record_id)
            result.append((int(record_id), str(host or ""), str(url or ""), str(list_text or ""), table_name))

    conn.close()
    return result


def extract_year(text: str, year_pattern: Optional[str]) -> Optional[int]:
    if not text or not year_pattern:
        return None

    year_match = try_match_with_pattern(year_pattern, text)
    if not year_match:
        return None

    normalized = re.search(r"(19\d{2}|20\d{2})", year_match)
    if normalized:
        return int(normalized.group(1))

    return None


def insert_done_rows(rows: List[Tuple[int, str, str, str, str, str, Optional[int]]]) -> None:
    if not rows:
        return
    conn = sqlite3.connect(DATE_DB)
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO done (id, total_url, extracted_date, raw_list, status, source_table, year)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()
    conn.close()


def generate_regex_via_deepseek(text: str) -> Optional[str]:
    if not client:
        print("未设置 DEEPSEEK_API_KEY，跳过模型生成。")
        return None

    prompt = f"""
你是一个严格的 Python 正则表达式生成器。

任务：
从下面文本中识别“日期时间格式”（至少包括年份信息），
并生成一个可以用于 Python re.search() 的正则表达式。

输出规则：
1. 只输出正则表达式
2. 不要解释
3. 不要代码块
4. 不要换行
5. 表达式必须可直接用于 Python re.search()

文本：
{text}
"""

    try:
        resp = client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": "You are a regex generator."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            stream=False,
        )
        pattern = resp.choices[0].message.content.strip()
        pattern = pattern.replace("```", "").splitlines()[0].strip()
        return pattern or None
    except Exception as e:
        print("调用 DeepSeek 出错：", e)
        return None


def generate_year_regex_via_deepseek(date_text: str) -> Optional[str]:
    if not client:
        print("未设置 DEEPSEEK_API_KEY，跳过年份模型生成。")
        return None

    prompt = f"""
你是一个严格的 Python 正则表达式生成器。

任务：
从下面“已抽取出的日期文本”中识别年份，
并生成一个可以用于 Python re.search() 的年份正则表达式。

输出规则：
1. 只输出正则表达式
2. 不要解释
3. 不要代码块
4. 不要换行
5. 匹配结果必须包含4位年份
6. 禁止输出具体年份数字（例如 19960702 或 1996）
7. 只允许输出可泛化的正则（例如：(?:19|20)\d{2}）

日期文本：
{date_text}
"""

    try:
        resp = client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": "You are a regex generator."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            stream=False,
        )
        pattern = resp.choices[0].message.content.strip()
        pattern = pattern.replace("```", "").splitlines()[0].strip()
        if not pattern:
            return None

        # 防止模型仅返回具体数字（如 19960702 / 1996），导致无法泛化。
        if re.fullmatch(r"\d{4,}", pattern):
            return DEFAULT_YEAR_REGEX

        return pattern
    except Exception as e:
        print("调用 DeepSeek 生成年份正则出错：", e)
        return None


def ensure_year_regex_for_date_pattern(date_pattern: str, date_text: str) -> Optional[str]:
    if not date_pattern:
        return None

    existed = YEAR_REGEX_BY_DATE_REGEX.get(date_pattern)
    if existed:
        return existed

    if date_pattern in YEAR_REGEX_GEN_FAILED:
        return None

    new_year_pattern = generate_year_regex_via_deepseek(date_text)
    if not new_year_pattern:
        YEAR_REGEX_GEN_FAILED.add(date_pattern)
        return None

    if try_match_with_pattern(new_year_pattern, date_text):
        save_year_regex_to_csv(new_year_pattern, date_pattern=date_pattern)
        return new_year_pattern

    YEAR_REGEX_GEN_FAILED.add(date_pattern)
    return None


def try_match_with_pattern(pattern: str, text: str) -> Optional[str]:
    compiled = COMPILED_REGEX.get(pattern)
    if not compiled:
        try:
            compiled = re.compile(pattern)
        except re.error:
            return None
        COMPILED_REGEX[pattern] = compiled

    match = compiled.search(text)
    return match.group() if match else None


def process_all_records() -> None:
    load_regex_from_csv()
    load_year_regex_from_csv()
    print(f"Loaded {len(REGEX)} regex patterns.")
    print(f"Loaded {len(YEAR_REGEX_BY_DATE_REGEX)} mapped year regex patterns.")
    print("Year-regex generation will be attempted only once per date regex pattern.")

    init_date_db()
    rows = fetch_pending_records()
    print(f"Found {len(rows)} new rows from urls_0~urls_39.")

    processed_count = 0
    pending_inserts: List[Tuple[int, str, str, str, str, str, Optional[int]]] = []

    for record_id, host, url, list_text, source_table in rows:
        print("=" * 60)
        print(f"Processing id={record_id}, table={source_table}, host={host}, url={url}")

        total_url = f"{host.rstrip('/')}/{url.lstrip('/')}"
        matched_value = None
        matched_date_pattern: Optional[str] = None

        for pat in REGEX:
            mv = try_match_with_pattern(pat, list_text)
            if mv:
                matched_value = mv
                matched_date_pattern = pat
                print(f"Matched by existing regex: {pat} -> {mv}")
                break

        if not matched_value:
            print("No existing regex matched. Calling DeepSeek...")
            new_pat = generate_regex_via_deepseek(list_text)
            if new_pat:
                mv = try_match_with_pattern(new_pat, list_text)
                if mv:
                    matched_value = mv
                    matched_date_pattern = new_pat
                    save_regex_to_csv(new_pat)
                    print("New pattern matched and saved to regex.csv.")
                else:
                    print("DeepSeek pattern did not match sample; discarded.")
            else:
                print("DeepSeek did not return a usable pattern.")

        if matched_value:
            year_pattern = ensure_year_regex_for_date_pattern(matched_date_pattern or "", matched_value)
            year_value = extract_year(matched_value, year_pattern) or extract_year(list_text, year_pattern)
            pending_inserts.append((record_id, total_url, matched_value, list_text, "SUCCESS", source_table, year_value))
            print(f"Inserted SUCCESS: {matched_value}, year={year_value}")
        else:
            year_value = None
            pending_inserts.append((record_id, total_url, list_text, list_text, "FAIL", source_table, year_value))
            print(f"Inserted FAIL (no match). year={year_value}")

        processed_count += 1

    insert_done_rows(pending_inserts)
    print(f"All rows processed. processed_count={processed_count}")


if __name__ == "__main__":
    try:
        process_all_records()
    except KeyboardInterrupt:
        print("\n检测到 Ctrl+C，中断处理并安全退出。")
        raise SystemExit(130)
