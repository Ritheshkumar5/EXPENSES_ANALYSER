"""AI Financial Advisor window for Smart Expense Analyzer."""

from datetime import date
import os
import threading
import tkinter as tk
from dotenv import load_dotenv
import customtkinter as ctk
from mysql.connector import Error as MySQLError

import config
import database

try:
    import google.generativeai as genai
except ImportError:
    genai = None

BG_COLOR = "#1A1A2E"
CARD_COLOR = "#16213E"
ACCENT_COLOR = "#0F3460"
ACCENT_HOVER = "#1A4A8A"
INPUT_BG = "#111930"
BORDER_COLOR = "#253356"
TEXT_PRIMARY = "#FFFFFF"
TEXT_MUTED = "#A0AEC0"
WARNING_ORANGE = "#F59E0B"
SUCCESS_GREEN = "#10B981"

FONT_FAMILY = "Segoe UI"
ADVISOR_WIDTH = 900
ADVISOR_HEIGHT = 650

MISSING_KEY_MESSAGE = "AI Advisor ku GEMINI_API_KEY thevai. .env la add pannunga"


def _center_window(window, width: int = ADVISOR_WIDTH, height: int = ADVISOR_HEIGHT) -> None:
    """Center a window on screen with the requested dimensions."""
    window.update_idletasks()
    screen_w = window.winfo_screenwidth()
    screen_h = window.winfo_screenheight()
    x = max((screen_w - width) // 2, 0)
    y = max((screen_h - height) // 2, 0)
    window.geometry(f"{width}x{height}+{x}+{y}")


def fetch_user_financial_data(user_id: int) -> dict:
    """Fetch spending, budget, goals, and recurring expenses for user_id only."""
    today = date.today()
    cur_year, cur_month = today.year, today.month
    if cur_month == 1:
        prev_year, prev_month = cur_year - 1, 12
    else:
        prev_year, prev_month = cur_year, cur_month - 1

    with database.get_cursor(dictionary=True) as cursor:
        cursor.execute(
            """
            SELECT COALESCE(SUM(amount), 0) AS total
            FROM expenses
            WHERE user_id = %s AND YEAR(date) = %s AND MONTH(date) = %s
            """,
            (user_id, cur_year, cur_month),
        )
        this_month_spent = float(cursor.fetchone()["total"])

        cursor.execute(
            """
            SELECT COALESCE(SUM(amount), 0) AS total
            FROM expenses
            WHERE user_id = %s AND YEAR(date) = %s AND MONTH(date) = %s
            """,
            (user_id, prev_year, prev_month),
        )
        last_month_spent = float(cursor.fetchone()["total"])

        cursor.execute(
            """
            SELECT category, COALESCE(SUM(amount), 0) AS total
            FROM expenses
            WHERE user_id = %s
            GROUP BY category
            ORDER BY total DESC
            LIMIT 5
            """,
            (user_id,),
        )
        top_categories = [
            {"category": row["category"], "total": float(row["total"])}
            for row in cursor.fetchall()
        ]

        cursor.execute(
            """
            SELECT category, COALESCE(SUM(amount), 0) AS total
            FROM expenses
            WHERE user_id = %s AND YEAR(date) = %s AND MONTH(date) = %s
            GROUP BY category
            ORDER BY total DESC
            """,
            (user_id, cur_year, cur_month),
        )
        this_month_categories = [
            {"category": row["category"], "total": float(row["total"])}
            for row in cursor.fetchall()
        ]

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
        all_categories = [
            {"category": row["category"], "total": float(row["total"])}
            for row in cursor.fetchall()
        ]

        cursor.execute(
            """
            SELECT title, amount, category, date
            FROM expenses
            WHERE user_id = %s
            ORDER BY amount DESC, date DESC
            LIMIT 5
            """,
            (user_id,),
        )
        biggest_expenses = [
            {
                "title": row["title"],
                "amount": float(row["amount"]),
                "category": row["category"],
                "date": str(row["date"]),
            }
            for row in cursor.fetchall()
        ]

        cursor.execute(
            "SELECT amount FROM budgets WHERE user_id = %s",
            (user_id,),
        )
        budget_row = cursor.fetchone()
        monthly_budget = float(budget_row["amount"]) if budget_row else 0.0

        cursor.execute(
            """
            SELECT name, target, saved, deadline
            FROM goals
            WHERE user_id = %s
            ORDER BY deadline ASC, id DESC
            """,
            (user_id,),
        )
        goals = [
            {
                "name": row["name"],
                "target": float(row["target"]),
                "saved": float(row["saved"]),
                "deadline": str(row["deadline"]),
            }
            for row in cursor.fetchall()
        ]

        cursor.execute(
            """
            SELECT title, amount, category, date
            FROM expenses
            WHERE user_id = %s AND recurring = 1
            ORDER BY amount DESC, date DESC
            """,
            (user_id,),
        )
        recurring_expenses = [
            {
                "title": row["title"],
                "amount": float(row["amount"]),
                "category": row["category"],
                "date": str(row["date"]),
            }
            for row in cursor.fetchall()
        ]

    return {
        "this_month_spent": this_month_spent,
        "last_month_spent": last_month_spent,
        "monthly_budget": monthly_budget,
        "top_categories": top_categories,
        "this_month_categories": this_month_categories,
        "all_categories": all_categories,
        "biggest_expenses": biggest_expenses,
        "goals": goals,
        "recurring_expenses": recurring_expenses,
    }


def _format_data_context(data: dict) -> str:
    """Format user financial snapshot into clean structured text for Gemini."""
    lines = [
        f"Total Spent This Month: ${data['this_month_spent']:,.2f}",
        f"Total Spent Last Month: ${data['last_month_spent']:,.2f}",
        f"Monthly Budget: ${data['monthly_budget']:,.2f}",
        "",
        "Top 5 Categories by Amount:",
    ]
    if data["top_categories"]:
        for item in data["top_categories"]:
            lines.append(f"- {item['category']}: ${item['total']:,.2f}")
    else:
        lines.append("- No category expenses recorded")

    lines.append("")
    lines.append("Top 5 Biggest Expenses:")
    if data["biggest_expenses"]:
        for exp in data["biggest_expenses"]:
            lines.append(
                f"- {exp['title']} (${exp['amount']:,.2f}, {exp['category']}, {exp['date']})"
            )
    else:
        lines.append("- No expenses recorded")

    lines.append("")
    lines.append("Goals:")
    if data["goals"]:
        for g in data["goals"]:
            pct = (g["saved"] / g["target"] * 100) if g["target"] > 0 else 0.0
            lines.append(
                f"- {g['name']}: Saved ${g['saved']:,.2f} / Target ${g['target']:,.2f} "
                f"({pct:.1f}%), Deadline {g['deadline']}"
            )
    else:
        lines.append("- No savings goals set")

    lines.append("")
    lines.append("Recurring Expenses:")
    if data["recurring_expenses"]:
        for rec in data["recurring_expenses"]:
            lines.append(
                f"- {rec['title']} (${rec['amount']:,.2f}, {rec['category']}, {rec['date']})"
            )
    else:
        lines.append("- No recurring expenses recorded")

    return "\n".join(lines)


def build_gemini_prompt(data: dict, mode: str) -> str:
    """Build a Tanglish financial advisor prompt based on the selected action."""
    context = _format_data_context(data)

    base_instruction = (
        "You are a friendly, practical personal finance advisor for a Tamil user. "
        "Reply in simple Tamil + English mix (Tanglish), easy to read, using clear headings and bullet points. "
        "Base your advice strictly on the user's real numbers below.\n\n"
        f"USER FINANCIAL DATA:\n{context}\n\n"
    )

    if mode == "save_money":
        return (
            base_instruction
            + "User asks: 'How to Save Money?'\n"
            "Give practical, specific money-saving tips in Tanglish based on their top categories, "
            "biggest expenses, and recurring expenses. Mention exact numbers from their data."
        )

    if mode == "budget_check":
        return (
            base_instruction
            + "User asks: 'Is My Budget Good?'\n"
            "Review their Monthly Budget vs Total Spent This Month and Last Month in Tanglish. "
            "Tell them clearly whether their budget is realistic, where they overspent, and what next month's budget should be."
        )

    if mode == "goal_plan":
        return (
            base_instruction
            + "User asks: 'Goal Plan?'\n"
            "Give a step-by-step Tanglish savings plan to reach their goals before the deadlines, "
            "showing roughly how much to save per month and where to cut expenses to fund the goals."
        )

    return (
        base_instruction
        + "Provide a complete analysis in Tanglish with these exact 5 sections:\n"
        "1. Spending Summary - Evlo spend panniruka\n"
        "2. Overspending Alert - Entha category la over spend\n"
        "3. 3 Money Saving Tips - Practical tips\n"
        "4. Budget Suggestion - Next month ku evlo budget vechalam\n"
        "5. Goal Advice - Goal reach panna evlo save pannanum"
    )


def generate_fallback_advice(data: dict, mode: str = "analyze", header_note: str = MISSING_KEY_MESSAGE) -> str:
    """Generate local Python Tanglish advice when GEMINI_API_KEY is missing or unavailable."""
    this_month = data["this_month_spent"]
    last_month = data["last_month_spent"]
    budget = data["monthly_budget"]

    cat_source = data["this_month_categories"] or data["all_categories"]
    total_cat_spend = sum(item["total"] for item in cat_source)
    cat_map = {item["category"]: item["total"] for item in cat_source}

    alerts: list[str] = []
    if total_cat_spend > 0:
        food_pct = (cat_map.get("Food & Dining", 0.0) / total_cat_spend) * 100
        ent_pct = (cat_map.get("Entertainment", 0.0) / total_cat_spend) * 100
        if food_pct > 30:
            alerts.append(f"- Food & Dining ({food_pct:.1f}%): Food la konjam kammi pannunga da")
        if ent_pct > 20:
            alerts.append(f"- Entertainment ({ent_pct:.1f}%): Entertainment la over da")

    if budget > 0 and this_month > budget:
        alerts.append(
            f"- Budget Alert (${this_month:,.2f} / ${budget:,.2f}): Budget cross pannita da"
        )

    if not alerts:
        if total_cat_spend == 0:
            alerts.append("- Innum expenses add pannala. Expenses add pannuna accurate alert tharuven.")
        else:
            alerts.append("- Super! Food (>30%), Entertainment (>20%), or Budget limit edhuvum cross aagala.")

    top_cat_text = (
        f"{data['top_categories'][0]['category']} (${data['top_categories'][0]['total']:,.2f})"
        if data["top_categories"]
        else "No data"
    )
    suggested_budget = max(this_month, last_month) * 0.9 if max(this_month, last_month) > 0 else 500.0

    lines = [
        f"[Local Offline Mode] {header_note}",
        "=" * 68,
        "",
    ]

    if mode == "save_money":
        lines.extend(
            [
                "HOW TO SAVE MONEY (Tanglish Offline Tips)",
                f"- Ungaloda top spending category: {top_cat_text}. Idhula 10%-15% cut panna nalla savings kidaikum.",
                "- Recurring expenses ah monthly check pannunga; use pannatha subscriptions cancel pannunga.",
                "- Food & Dining / Shopping ku weekly limit set panni follow pannunga.",
            ]
        )
        if alerts:
            lines.append("")
            lines.append("Alerts:")
            lines.extend(alerts)
        return "\n".join(lines)

    if mode == "budget_check":
        lines.extend(
            [
                "IS MY BUDGET GOOD? (Tanglish Budget Review)",
                f"- Current Monthly Budget: ${budget:,.2f}",
                f"- This Month Spent: ${this_month:,.2f} | Last Month Spent: ${last_month:,.2f}",
            ]
        )
        if budget <= 0:
            lines.append("- Budget innum set pannala. Next month ku around "
                         f"${suggested_budget:,.2f} budget set pannunga.")
        elif this_month > budget:
            lines.append("- Budget cross pannita da! Unnecessary expenses ah udane stop pannunga.")
        elif this_month > budget * 0.8:
            lines.append("- 80% ku mela budget use pannita. Month end varaikum careful ah irunga.")
        else:
            lines.append("- Budget control la iruku. Idhe maari maintain pannunga!")
        lines.append("")
        lines.extend(alerts)
        return "\n".join(lines)

    if mode == "goal_plan":
        lines.append("GOAL PLAN (Tanglish Savings Plan)")
        if not data["goals"]:
            lines.append("- Innum goals add pannala. Goals tab la poi oru savings goal add pannunga.")
        else:
            today = date.today()
            for g in data["goals"]:
                remaining = max(g["target"] - g["saved"], 0.0)
                try:
                    y, m, d = (int(p) for p in g["deadline"].split("-"))
                    dl = date(y, m, d)
                    months_left = max((dl.year - today.year) * 12 + (dl.month - today.month), 1)
                except Exception:
                    months_left = 1
                monthly_need = remaining / months_left
                lines.append(
                    f"- {g['name']}: Remaining ${remaining:,.2f} | Target date {g['deadline']} "
                    f"-> Roughly ${monthly_need:,.2f}/month save pannanum."
                )
        return "\n".join(lines)

    # Default full 5-part analysis
    lines.extend(
        [
            "1. Spending Summary - Evlo spend panniruka",
            f"   - This Month: ${this_month:,.2f} | Last Month: ${last_month:,.2f}",
            f"   - Monthly Budget: ${budget:,.2f} | Top Category: {top_cat_text}",
            "",
            "2. Overspending Alert - Entha category la over spend",
            *[f"   {a}" for a in alerts],
            "",
            "3. 3 Money Saving Tips - Practical tips",
            f"   - Tip 1: Top category ({top_cat_text}) la weekly cap vekkunga.",
            f"   - Tip 2: Recurring expenses ({len(data['recurring_expenses'])} items) review panni unwanted ah cancel pannunga.",
            "   - Tip 3: Salary/income vandha udane savings goal ku separate amount transfer pannidunga.",
            "",
            "4. Budget Suggestion - Next month ku evlo budget vechalam",
            f"   - Suggested Monthly Budget: ${suggested_budget:,.2f} (recent spending la irundhu ~10% savings target).",
            "",
            "5. Goal Advice - Goal reach panna evlo save pannanum",
        ]
    )

    if data["goals"]:
        today = date.today()
        for g in data["goals"]:
            remaining = max(g["target"] - g["saved"], 0.0)
            try:
                y, m, d = (int(p) for p in g["deadline"].split("-"))
                dl = date(y, m, d)
                months_left = max((dl.year - today.year) * 12 + (dl.month - today.month), 1)
            except Exception:
                months_left = 1
            lines.append(
                f"   - {g['name']}: Remaining ${remaining:,.2f} -> Month ku ${remaining / months_left:,.2f} save pannunga."
            )
    else:
        lines.append("   - Goals innum set pannala. First oru target goal create pannunga.")

    return "\n".join(lines)


class AIAdvisorWindow(ctk.CTkToplevel):
    """CustomTkinter window for AI Financial Advisor powered by Gemini."""

    def __init__(self, parent, user_id: int, db_connection=None):
        super().__init__(parent)
        self.user_id = user_id
        self.db_connection = db_connection
        self._is_loading = False
        self._action_buttons: list[ctk.CTkButton] = []

        self.title("AI Financial Advisor")
        self.configure(fg_color=BG_COLOR)
        self.resizable(True, True)
        self.minsize(780, 560)
        _center_window(self, ADVISOR_WIDTH, ADVISOR_HEIGHT)

        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Top Header Card
        top_card = ctk.CTkFrame(
            self,
            fg_color=CARD_COLOR,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        top_card.grid(row=0, column=0, padx=20, pady=(20, 12), sticky="ew")

        ctk.CTkLabel(
            top_card,
            text="AI Financial Advisor",
            font=ctk.CTkFont(family=FONT_FAMILY, size=20, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(side="left", padx=20, pady=16)

        self.analyze_btn = ctk.CTkButton(
            top_card,
            text="Analyze My Spending",
            height=38,
            corner_radius=8,
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            command=lambda: self._run_analysis("analyze"),
        )
        self.analyze_btn.pack(side="right", padx=20, pady=14)
        self._action_buttons.append(self.analyze_btn)

        # Quick Prompt Buttons Card
        quick_card = ctk.CTkFrame(
            self,
            fg_color=CARD_COLOR,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        quick_card.grid(row=1, column=0, padx=20, pady=(0, 12), sticky="ew")
        quick_card.grid_columnconfigure((0, 1, 2), weight=1)

        quick_specs = [
            ("How to Save Money?", "save_money"),
            ("Is My Budget Good?", "budget_check"),
            ("Goal Plan?", "goal_plan"),
        ]
        for col, (label, mode) in enumerate(quick_specs):
            btn = ctk.CTkButton(
                quick_card,
                text=label,
                height=36,
                corner_radius=8,
                fg_color=INPUT_BG,
                hover_color=ACCENT_COLOR,
                border_width=1,
                border_color=BORDER_COLOR,
                font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
                command=lambda m=mode: self._run_analysis(m),
            )
            btn.grid(row=0, column=col, padx=10, pady=12, sticky="ew")
            self._action_buttons.append(btn)

        # Output Card + Loading Status
        output_card = ctk.CTkFrame(
            self,
            fg_color=CARD_COLOR,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        output_card.grid(row=2, column=0, padx=20, pady=(0, 20), sticky="nsew")
        output_card.grid_columnconfigure(0, weight=1)
        output_card.grid_rowconfigure(1, weight=1)

        status_row = ctk.CTkFrame(output_card, fg_color="transparent")
        status_row.grid(row=0, column=0, padx=18, pady=(14, 6), sticky="ew")

        ctk.CTkLabel(
            status_row,
            text="Advisor Insights (Tanglish)",
            font=ctk.CTkFont(family=FONT_FAMILY, size=15, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(side="left")

        self.status_label = ctk.CTkLabel(
            status_row,
            text="Ready",
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            text_color=TEXT_MUTED,
        )
        self.status_label.pack(side="right")

        self.output_box = ctk.CTkTextbox(
            output_card,
            font=ctk.CTkFont(family=FONT_FAMILY, size=14),
            fg_color=INPUT_BG,
            text_color=TEXT_PRIMARY,
            border_width=1,
            border_color=BORDER_COLOR,
            wrap="word",
        )
        self.output_box.grid(row=1, column=0, padx=18, pady=(0, 18), sticky="nsew")
        self._set_output_text(
            "Click 'Analyze My Spending' or choose one of the quick buttons above to get personalized Tanglish financial advice."
        )

    def _set_output_text(self, text: str) -> None:
        self.output_box.configure(state="normal")
        self.output_box.delete("1.0", "end")
        self.output_box.insert("1.0", text)
        self.output_box.configure(state="disabled")

    def _set_loading(self, loading: bool) -> None:
        self._is_loading = loading
        state = "disabled" if loading else "normal"
        for btn in self._action_buttons:
            btn.configure(state=state)
        if loading:
            self.status_label.configure(text="AI Yosikuthu...", text_color=WARNING_ORANGE)
            self._set_output_text("AI Yosikuthu...\n\nUngaloda expenses, budget, and goals analyze pannitu iruku...")
        else:
            self.status_label.configure(text="Done", text_color=SUCCESS_GREEN)

    def _run_analysis(self, mode: str) -> None:
        if self._is_loading:
            return
        self._set_loading(True)
        worker = threading.Thread(target=self._worker_analyze, args=(mode,), daemon=True)
        worker.start()

    def _worker_analyze(self, mode: str) -> None:
        load_dotenv(config.BASE_DIR / ".env", override=False)
        api_key = (os.getenv("GEMINI_API_KEY") or "").strip()

        try:
            data = fetch_user_financial_data(self.user_id)
        except MySQLError as exc:
            self._finish_on_ui(f"Database error while loading your financial data: {exc}", is_error=True)
            return
        except Exception as exc:
            self._finish_on_ui(f"Unexpected error loading data: {exc}", is_error=True)
            return

        if not api_key:
            fallback = generate_fallback_advice(data, mode=mode, header_note=MISSING_KEY_MESSAGE)
            self._finish_on_ui(fallback, status_text="Offline Advice (No API Key)")
            return

        if genai is None:
            fallback = generate_fallback_advice(
                data,
                mode=mode,
                header_note="google-generativeai package install aagala. Offline advice kaamikuthu.",
            )
            self._finish_on_ui(fallback, status_text="Offline Advice")
            return

        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-1.5-flash")
            prompt = build_gemini_prompt(data, mode)
            response = model.generate_content(prompt)
            advice_text = (getattr(response, "text", "") or "").strip()
            if not advice_text:
                advice_text = generate_fallback_advice(
                    data,
                    mode=mode,
                    header_note="AI response empty ah vandhuchu. Offline advice kaamikuthu.",
                )
            self._finish_on_ui(advice_text, status_text="AI Advice Ready")
        except Exception:
            fallback = generate_fallback_advice(
                data,
                mode=mode,
                header_note="Gemini API connect aagala. Local offline analysis kaamikuthu.",
            )
            self._finish_on_ui(fallback, status_text="Offline Fallback")

    def _finish_on_ui(
        self, text: str, status_text: str = "Done", is_error: bool = False
    ) -> None:
        def _apply():
            if not self.winfo_exists():
                return
            self._set_loading(False)
            self._set_output_text(text)
            self.status_label.configure(
                text=status_text,
                text_color="#E94560" if is_error else SUCCESS_GREEN,
            )

        self.after(0, _apply)


def open_ai_advisor(parent, user_id: int, db_connection=None) -> AIAdvisorWindow:
    """Open or focus the AI Financial Advisor window for the given user."""
    existing = getattr(parent, "ai_advisor_window", None)
    if existing is not None and existing.winfo_exists():
        existing.focus()
        return existing

    advisor = AIAdvisorWindow(parent, user_id, db_connection=db_connection)
    parent.ai_advisor_window = advisor
    return advisor
