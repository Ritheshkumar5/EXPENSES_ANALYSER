"""Seed script to populate 20 demo users with expenses, budgets, and goals."""

from datetime import date, datetime, timedelta
import hashlib
import os
import random
from pathlib import Path

from dotenv import load_dotenv
import mysql.connector

import database

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

DEMO_PASSWORD_PLAIN = "demo123"

CATEGORIES = [
    "Food & Dining",
    "Transportation",
    "Groceries",
    "Bills & Utilities",
    "Entertainment",
    "Shopping",
    "Health & Fitness",
    "Education",
    "Rent",
    "Travel",
]

SAMPLE_TITLES = {
    "Food & Dining": ["Lunch Combo", "Coffee Shop", "Dinner Out", "Bakery Snacks"],
    "Transportation": ["Metro Pass", "Fuel Refill", "Cab Ride", "Bus Ticket"],
    "Groceries": ["Supermarket Run", "Fresh Produce", "Weekly Groceries", "Dairy & Bread"],
    "Bills & Utilities": ["Electricity Bill", "Internet Plan", "Water Bill", "Mobile Recharge"],
    "Entertainment": ["Movie Tickets", "Streaming Plan", "Concert Pass", "Bowling Night"],
    "Shopping": ["Running Shoes", "Casual Shirt", "Desk Lamp", "Headphones"],
    "Health & Fitness": ["Gym Membership", "Pharmacy", "Yoga Class", "Vitamins"],
    "Education": ["Online Course", "Technical Book", "Workshop Fee", "Notebook Set"],
    "Rent": ["Monthly Rent", "Apartment Maintenance"],
    "Travel": ["Train Ticket", "Weekend Stay", "Flight Booking", "Toll Charges"],
}

GOAL_NAMES = [
    "Emergency Fund",
    "New Laptop",
    "Vacation Trip",
    "Home Setup",
    "Bike Down Payment",
    "Higher Studies Fund",
]


def sha256_hash(password: str) -> str:
    """Return SHA-256 (SHA-2) hex digest of password."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def get_connection():
    """Connect to MySQL using credentials from .env."""
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD") or "",
        database=os.getenv("DB_NAME", "expense_tracker_db"),
    )


def seed_demo_data(user_count: int = 20) -> None:
    """Insert demo users, 5 random expenses, 1 budget, and 1 goal per user."""
    database.init_db()

    conn = get_connection()
    cursor = conn.cursor()
    hashed_pw = sha256_hash(DEMO_PASSWORD_PLAIN)
    today = date.today()

    users_created = 0
    expenses_created = 0
    budgets_created = 0
    goals_created = 0

    try:
        for idx in range(1, user_count + 1):
            username = f"demo_user_{idx}"

            cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
            existing = cursor.fetchone()
            if existing:
                continue

            cursor.execute(
                "INSERT INTO users (username, password, created_at) VALUES (%s, %s, %s)",
                (username, hashed_pw, datetime.now()),
            )
            user_id = cursor.lastrowid
            users_created += 1

            # 5 random expenses spread across the past 60 days
            for _ in range(5):
                category = random.choice(CATEGORIES)
                title = random.choice(SAMPLE_TITLES[category])
                if category == "Rent":
                    amount = round(random.uniform(350.0, 950.0), 2)
                else:
                    amount = round(random.uniform(8.0, 220.0), 2)
                exp_date = today - timedelta(days=random.randint(0, 60))
                recurring = 1 if category in ("Rent", "Bills & Utilities") and random.random() < 0.6 else 0
                notes = f"Demo expense for {category}"

                cursor.execute(
                    """
                    INSERT INTO expenses (user_id, title, amount, category, date, recurring, notes)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (user_id, title, amount, category, exp_date, recurring, notes),
                )
                expenses_created += 1

            # 1 monthly budget
            budget_amount = round(random.uniform(900.0, 2800.0), 2)
            cursor.execute(
                "INSERT INTO budgets (user_id, amount) VALUES (%s, %s)",
                (user_id, budget_amount),
            )
            budgets_created += 1

            # 1 savings goal
            goal_name = random.choice(GOAL_NAMES)
            target_amount = round(random.uniform(1000.0, 6000.0), 2)
            saved_amount = round(random.uniform(100.0, target_amount * 0.75), 2)
            deadline = today + timedelta(days=random.randint(60, 365))
            cursor.execute(
                """
                INSERT INTO goals (user_id, name, target, saved, deadline)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (user_id, goal_name, target_amount, saved_amount, deadline),
            )
            goals_created += 1

        conn.commit()
        print(
            f"Demo seeding complete: {users_created} users, "
            f"{expenses_created} expenses, {budgets_created} budgets, "
            f"{goals_created} goals inserted."
        )
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    seed_demo_data(20)
