"""MySQL database layer for Smart Expense Analyzer."""

from contextlib import contextmanager
from datetime import datetime
import hashlib
import mysql.connector
from mysql.connector import Error

import config


def hash_password(password: str) -> str:
    """Return the SHA-256 hex digest of a plain-text password."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def _connect(include_db: bool = True):
    """Create and return a MySQL connection using environment config."""
    kwargs = {
        "host": config.DB_HOST,
        "user": config.DB_USER,
        "password": config.DB_PASSWORD or "",
    }
    if include_db:
        kwargs["database"] = config.DB_NAME
    return mysql.connector.connect(**kwargs)


@contextmanager
def get_cursor(dictionary: bool = False, commit: bool = False):
    """Context manager yielding a MySQL cursor and closing resources cleanly."""
    conn = _connect(include_db=True)
    cursor = conn.cursor(dictionary=dictionary)
    try:
        yield cursor
        if commit:
            conn.commit()
    except Exception:
        if commit:
            conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def init_db() -> None:
    """Create the database and all required tables if they do not exist."""
    conn = _connect(include_db=False)
    cursor = conn.cursor()
    try:
        db_name = config.DB_NAME.replace("`", "")
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}`")
        cursor.execute(f"USE `{db_name}`")
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                title VARCHAR(100) NOT NULL,
                amount DECIMAL(10, 2) NOT NULL,
                category VARCHAR(50) NOT NULL,
                date DATE NOT NULL,
                recurring TINYINT DEFAULT 0,
                notes TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS budgets (
                user_id INT PRIMARY KEY,
                amount DECIMAL(10, 2) DEFAULT 0.00,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS goals (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                name VARCHAR(100) NOT NULL,
                target DECIMAL(10, 2) NOT NULL,
                saved DECIMAL(10, 2) DEFAULT 0.00,
                deadline DATE NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def create_user(username: str, password: str) -> tuple[bool, str]:
    """Register a new user with a SHA-256 hashed password."""
    clean_username = username.strip()
    if not clean_username or not password:
        return False, "Username and password are required."

    hashed = hash_password(password)
    try:
        with get_cursor(commit=True) as cursor:
            cursor.execute(
                "INSERT INTO users (username, password, created_at) VALUES (%s, %s, %s)",
                (clean_username, hashed, datetime.now()),
            )
        return True, "Account created successfully."
    except Error as exc:
        if exc.errno == 1062:
            return False, "Username already exists."
        return False, f"Database error: {exc}"


def authenticate_user(username: str, password: str) -> dict | None:
    """Verify user credentials and return user dict if valid, else None."""
    clean_username = username.strip()
    if not clean_username or not password:
        return None

    hashed = hash_password(password)
    with get_cursor(dictionary=True) as cursor:
        cursor.execute(
            "SELECT id, username, password FROM users WHERE username = %s",
            (clean_username,),
        )
        user = cursor.fetchone()

    if user and user["password"] == hashed:
        return {"id": user["id"], "username": user["username"]}
    return None


def add_expense(
    user_id: int,
    title: str,
    amount: float,
    category: str,
    date_str: str,
    recurring: int,
    notes: str,
) -> int:
    """Insert a new expense record and return its ID."""
    with get_cursor(commit=True) as cursor:
        cursor.execute(
            """
            INSERT INTO expenses (user_id, title, amount, category, date, recurring, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (user_id, title.strip(), amount, category, date_str, int(bool(recurring)), notes.strip()),
        )
        return cursor.lastrowid


def get_expenses(
    user_id: int,
    search: str = "",
    category: str = "All Categories",
    date_str: str = "",
) -> list[dict]:
    """Fetch filtered expenses for a user ordered by newest date first."""
    query = (
        "SELECT id, title, amount, category, date, recurring, notes "
        "FROM expenses WHERE user_id = %s"
    )
    params: list = [user_id]

    if search.strip():
        query += " AND title LIKE %s"
        params.append(f"%{search.strip()}%")

    if category and category != "All Categories":
        query += " AND category = %s"
        params.append(category)

    if date_str.strip():
        query += " AND date = %s"
        params.append(date_str.strip())

    query += " ORDER BY date DESC, id DESC"

    with get_cursor(dictionary=True) as cursor:
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()

    for row in rows:
        row["amount"] = float(row["amount"])
    return rows


def get_expense_by_id(user_id: int, expense_id: int) -> dict | None:
    """Fetch a single expense belonging to the given user."""
    with get_cursor(dictionary=True) as cursor:
        cursor.execute(
            """
            SELECT id, title, amount, category, date, recurring, notes
            FROM expenses
            WHERE id = %s AND user_id = %s
            """,
            (expense_id, user_id),
        )
        row = cursor.fetchone()
    if row:
        row["amount"] = float(row["amount"])
    return row


def update_expense(
    user_id: int,
    expense_id: int,
    title: str,
    amount: float,
    category: str,
    date_str: str,
    recurring: int,
    notes: str,
) -> bool:
    """Update an existing expense record owned by the user."""
    with get_cursor(commit=True) as cursor:
        cursor.execute(
            """
            UPDATE expenses
            SET title = %s, amount = %s, category = %s, date = %s, recurring = %s, notes = %s
            WHERE id = %s AND user_id = %s
            """,
            (
                title.strip(),
                amount,
                category,
                date_str,
                int(bool(recurring)),
                notes.strip(),
                expense_id,
                user_id,
            ),
        )
        return cursor.rowcount > 0


def delete_expense(user_id: int, expense_id: int) -> bool:
    """Delete an expense record owned by the user."""
    with get_cursor(commit=True) as cursor:
        cursor.execute(
            "DELETE FROM expenses WHERE id = %s AND user_id = %s",
            (expense_id, user_id),
        )
        return cursor.rowcount > 0


def get_monthly_spent(
    user_id: int, year: int | None = None, month: int | None = None
) -> float:
    """Return total spent by the user in the specified (or current) month."""
    now = datetime.now()
    target_year = year if year is not None else now.year
    target_month = month if month is not None else now.month

    with get_cursor() as cursor:
        cursor.execute(
            """
            SELECT COALESCE(SUM(amount), 0)
            FROM expenses
            WHERE user_id = %s AND YEAR(date) = %s AND MONTH(date) = %s
            """,
            (user_id, target_year, target_month),
        )
        result = cursor.fetchone()
    return float(result[0]) if result else 0.0


def get_expenses_by_category(user_id: int) -> list[tuple[str, float]]:
    """Return total spending grouped by category for the user."""
    with get_cursor() as cursor:
        cursor.execute(
            """
            SELECT category, COALESCE(SUM(amount), 0) AS total
            FROM expenses
            WHERE user_id = %s
            GROUP BY category
            ORDER BY total DESC
            """,
            (user_id,),
        )
        rows = cursor.fetchall()
    return [(row[0], float(row[1])) for row in rows if float(row[1]) > 0]


def get_monthly_spending_series(user_id: int) -> list[tuple[str, float]]:
    """Return monthly spending totals ordered chronologically as (YYYY-MM, total)."""
    with get_cursor() as cursor:
        cursor.execute(
            """
            SELECT DATE_FORMAT(date, '%Y-%m') AS month_key, COALESCE(SUM(amount), 0) AS total
            FROM expenses
            WHERE user_id = %s
            GROUP BY month_key
            ORDER BY month_key ASC
            """,
            (user_id,),
        )
        rows = cursor.fetchall()
    return [(row[0], float(row[1])) for row in rows]


def set_budget(user_id: int, amount: float) -> None:
    """Insert or update the user's monthly budget."""
    with get_cursor(commit=True) as cursor:
        cursor.execute(
            """
            INSERT INTO budgets (user_id, amount)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE amount = VALUES(amount)
            """,
            (user_id, amount),
        )


def get_budget(user_id: int) -> float:
    """Return the user's monthly budget amount, defaulting to 0.0."""
    with get_cursor() as cursor:
        cursor.execute("SELECT amount FROM budgets WHERE user_id = %s", (user_id,))
        row = cursor.fetchone()
    return float(row[0]) if row else 0.0


def add_goal(
    user_id: int, name: str, target: float, saved: float, deadline: str
) -> int:
    """Create a new savings goal and return its ID."""
    with get_cursor(commit=True) as cursor:
        cursor.execute(
            """
            INSERT INTO goals (user_id, name, target, saved, deadline)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (user_id, name.strip(), target, saved, deadline),
        )
        return cursor.lastrowid


def get_goals(user_id: int) -> list[dict]:
    """Fetch all savings goals for the user ordered by deadline."""
    with get_cursor(dictionary=True) as cursor:
        cursor.execute(
            """
            SELECT id, name, target, saved, deadline
            FROM goals
            WHERE user_id = %s
            ORDER BY deadline ASC, id DESC
            """,
            (user_id,),
        )
        rows = cursor.fetchall()
    for row in rows:
        row["target"] = float(row["target"])
        row["saved"] = float(row["saved"])
    return rows


def update_goal_saved(user_id: int, goal_id: int, saved: float) -> bool:
    """Update the saved amount for a user's savings goal."""
    with get_cursor(commit=True) as cursor:
        cursor.execute(
            """
            UPDATE goals
            SET saved = %s
            WHERE id = %s AND user_id = %s
            """,
            (saved, goal_id, user_id),
        )
        return cursor.rowcount > 0


def delete_goal(user_id: int, goal_id: int) -> bool:
    """Delete a savings goal owned by the user."""
    with get_cursor(commit=True) as cursor:
        cursor.execute(
            "DELETE FROM goals WHERE id = %s AND user_id = %s",
            (goal_id, user_id),
        )
        return cursor.rowcount > 0
