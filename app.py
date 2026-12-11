"""Main GUI application for Smart Expense Analyzer."""

from datetime import date, datetime
import tkinter as tk
from tkinter import messagebox, ttk

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from mysql.connector import Error as MySQLError
from tkcalendar import DateEntry

import ai_advisor
import database

# Appearance configuration
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# Design system constants
BG_COLOR = "#1A1A2E"
CARD_COLOR = "#16213E"
ACCENT_COLOR = "#0F3460"
ACCENT_HOVER = "#1A4A8A"
DELETE_COLOR = "#E94560"
DELETE_HOVER = "#C73650"
WARNING_ORANGE = "#F59E0B"
SUCCESS_GREEN = "#10B981"
INPUT_BG = "#111930"
BORDER_COLOR = "#253356"
TEXT_PRIMARY = "#FFFFFF"
TEXT_MUTED = "#A0AEC0"

FONT_FAMILY = "Segoe UI"
WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 700

EXPENSE_CATEGORIES = [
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

CHART_COLORS = [
    "#3B82F6",
    "#10B981",
    "#F59E0B",
    "#E94560",
    "#8B5CF6",
    "#06B6D4",
    "#EC4899",
    "#84CC16",
    "#F97316",
    "#6366F1",
]


def center_window(window, width: int = WINDOW_WIDTH, height: int = WINDOW_HEIGHT) -> None:
    """Resize and center a Tk or CTk window on the screen."""
    window.update_idletasks()
    screen_w = window.winfo_screenwidth()
    screen_h = window.winfo_screenheight()
    x = max((screen_w - width) // 2, 0)
    y = max((screen_h - height) // 2, 0)
    window.geometry(f"{width}x{height}+{x}+{y}")


def font_heading(size: int = 20) -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight="bold")


def font_label(size: int = 14, bold: bool = False) -> ctk.CTkFont:
    return ctk.CTkFont(
        family=FONT_FAMILY,
        size=size,
        weight="bold" if bold else "normal",
    )


def create_date_entry(parent, initial_date: date | None = None) -> DateEntry:
    """Create a dark-styled tkcalendar DateEntry widget."""
    entry = DateEntry(
        parent,
        date_pattern="yyyy-mm-dd",
        background=ACCENT_COLOR,
        foreground=TEXT_PRIMARY,
        borderwidth=1,
        headersbackground=ACCENT_COLOR,
        headersforeground=TEXT_PRIMARY,
        selectbackground="#2563EB",
        selectforeground=TEXT_PRIMARY,
        normalbackground=CARD_COLOR,
        normalforeground=TEXT_PRIMARY,
        weekendbackground=BG_COLOR,
        weekendforeground=TEXT_MUTED,
        othermonthbackground="#111629",
        othermonthforeground="#64748B",
        font=(FONT_FAMILY, 12),
        width=16,
    )
    if initial_date is not None:
        entry.set_date(initial_date)
    return entry


def parse_positive_amount(raw: str, field_name: str = "Amount", allow_zero: bool = False) -> float:
    """Validate and parse a monetary amount string."""
    try:
        value = float(raw.strip())
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a valid number.") from exc

    if allow_zero:
        if value < 0:
            raise ValueError(f"{field_name} cannot be negative.")
    else:
        if value <= 0:
            raise ValueError(f"{field_name} must be greater than zero.")
    return round(value, 2)


def validate_date_str(date_str: str) -> str:
    """Ensure a date string matches YYYY-MM-DD."""
    cleaned = date_str.strip()
    datetime.strptime(cleaned, "%Y-%m-%d")
    return cleaned


class SignupWindow(ctk.CTkToplevel):
    """Registration window for creating a new user account."""

    def __init__(self, master: "LoginWindow"):
        super().__init__(master)
        self.login_window = master
        self.title("Smart Expense Analyzer - Sign Up")
        self.configure(fg_color=BG_COLOR)
        self.resizable(True, True)
        self.minsize(800, 560)
        center_window(self, WINDOW_WIDTH, WINDOW_HEIGHT)
        self.protocol("WM_DELETE_WINDOW", self._back_to_login)

        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color=BG_COLOR)
        container.pack(fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        card = ctk.CTkFrame(
            container,
            fg_color=CARD_COLOR,
            corner_radius=14,
            border_width=1,
            border_color=BORDER_COLOR,
            width=440,
        )
        card.grid(row=0, column=0, padx=30, pady=30)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="Create Account",
            font=font_heading(22),
            text_color=TEXT_PRIMARY,
        ).grid(row=0, column=0, padx=36, pady=(32, 6), sticky="w")

        ctk.CTkLabel(
            card,
            text="Register to start tracking your expenses and goals.",
            font=font_label(13),
            text_color=TEXT_MUTED,
        ).grid(row=1, column=0, padx=36, pady=(0, 22), sticky="w")

        ctk.CTkLabel(card, text="Username", font=font_label(14), text_color=TEXT_PRIMARY).grid(
            row=2, column=0, padx=36, pady=(0, 6), sticky="w"
        )
        self.username_entry = ctk.CTkEntry(
            card,
            width=368,
            height=40,
            placeholder_text="Enter username",
            font=font_label(14),
            fg_color=INPUT_BG,
            border_color=BORDER_COLOR,
        )
        self.username_entry.grid(row=3, column=0, padx=36, pady=(0, 14), sticky="ew")

        ctk.CTkLabel(card, text="Password", font=font_label(14), text_color=TEXT_PRIMARY).grid(
            row=4, column=0, padx=36, pady=(0, 6), sticky="w"
        )
        self.password_entry = ctk.CTkEntry(
            card,
            width=368,
            height=40,
            placeholder_text="Enter password",
            show="*",
            font=font_label(14),
            fg_color=INPUT_BG,
            border_color=BORDER_COLOR,
        )
        self.password_entry.grid(row=5, column=0, padx=36, pady=(0, 14), sticky="ew")

        ctk.CTkLabel(
            card, text="Confirm Password", font=font_label(14), text_color=TEXT_PRIMARY
        ).grid(row=6, column=0, padx=36, pady=(0, 6), sticky="w")
        self.confirm_entry = ctk.CTkEntry(
            card,
            width=368,
            height=40,
            placeholder_text="Re-enter password",
            show="*",
            font=font_label(14),
            fg_color=INPUT_BG,
            border_color=BORDER_COLOR,
        )
        self.confirm_entry.grid(row=7, column=0, padx=36, pady=(0, 24), sticky="ew")
        self.confirm_entry.bind("<Return>", lambda _event: self._handle_signup())

        ctk.CTkButton(
            card,
            text="Create Account",
            height=42,
            corner_radius=8,
            font=font_label(14, bold=True),
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            command=self._handle_signup,
        ).grid(row=8, column=0, padx=36, pady=(0, 12), sticky="ew")

        ctk.CTkButton(
            card,
            text="Back to Login",
            height=38,
            corner_radius=8,
            font=font_label(13),
            fg_color="transparent",
            border_width=1,
            border_color=BORDER_COLOR,
            hover_color="#1F2D4D",
            command=self._back_to_login,
        ).grid(row=9, column=0, padx=36, pady=(0, 30), sticky="ew")

        self.username_entry.focus_set()

    def _handle_signup(self) -> None:
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        confirm = self.confirm_entry.get()

        if not username or not password or not confirm:
            messagebox.showerror("Validation Error", "All fields are required.", parent=self)
            return

        if len(username) > 50:
            messagebox.showerror(
                "Validation Error", "Username must be 50 characters or fewer.", parent=self
            )
            return

        if password != confirm:
            messagebox.showerror(
                "Validation Error", "Passwords do not match.", parent=self
            )
            return

        try:
            ok, msg = database.create_user(username, password)
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Could not register user: {exc}", parent=self)
            return

        if ok:
            messagebox.showinfo("Success", msg, parent=self)
            self._back_to_login()
        else:
            messagebox.showerror("Sign Up Failed", msg, parent=self)

    def _back_to_login(self) -> None:
        self.destroy()
        self.login_window.deiconify()
        center_window(self.login_window, WINDOW_WIDTH, WINDOW_HEIGHT)


class EditExpenseDialog(ctk.CTkToplevel):
    """Modal dialog for editing an existing expense."""

    def __init__(self, master, user_id: int, expense: dict, on_saved):
        super().__init__(master)
        self.user_id = user_id
        self.expense = expense
        self.on_saved = on_saved

        self.title("Edit Expense")
        self.configure(fg_color=BG_COLOR)
        self.resizable(True, True)
        self.minsize(480, 540)
        center_window(self, 540, 580)
        self.transient(master)
        self.grab_set()

        self._build_ui()

    def _build_ui(self) -> None:
        card = ctk.CTkFrame(
            self,
            fg_color=CARD_COLOR,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        card.pack(fill="both", expand=True, padx=24, pady=24)
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            card, text="Edit Expense", font=font_heading(20), text_color=TEXT_PRIMARY
        ).grid(row=0, column=0, columnspan=2, padx=24, pady=(20, 18), sticky="w")

        ctk.CTkLabel(card, text="Title", font=font_label(14)).grid(
            row=1, column=0, padx=(24, 12), pady=8, sticky="w"
        )
        self.title_entry = ctk.CTkEntry(
            card, height=36, font=font_label(14), fg_color=INPUT_BG, border_color=BORDER_COLOR
        )
        self.title_entry.insert(0, self.expense["title"])
        self.title_entry.grid(row=1, column=1, padx=(0, 24), pady=8, sticky="ew")

        ctk.CTkLabel(card, text="Amount", font=font_label(14)).grid(
            row=2, column=0, padx=(24, 12), pady=8, sticky="w"
        )
        self.amount_entry = ctk.CTkEntry(
            card, height=36, font=font_label(14), fg_color=INPUT_BG, border_color=BORDER_COLOR
        )
        self.amount_entry.insert(0, f"{self.expense['amount']:.2f}")
        self.amount_entry.grid(row=2, column=1, padx=(0, 24), pady=8, sticky="ew")

        ctk.CTkLabel(card, text="Category", font=font_label(14)).grid(
            row=3, column=0, padx=(24, 12), pady=8, sticky="w"
        )
        self.category_menu = ctk.CTkOptionMenu(
            card,
            values=EXPENSE_CATEGORIES,
            height=36,
            font=font_label(14),
            fg_color=INPUT_BG,
            button_color=ACCENT_COLOR,
            button_hover_color=ACCENT_HOVER,
        )
        if self.expense["category"] in EXPENSE_CATEGORIES:
            self.category_menu.set(self.expense["category"])
        self.category_menu.grid(row=3, column=1, padx=(0, 24), pady=8, sticky="ew")

        ctk.CTkLabel(card, text="Date", font=font_label(14)).grid(
            row=4, column=0, padx=(24, 12), pady=8, sticky="w"
        )
        exp_date = self.expense["date"]
        if isinstance(exp_date, datetime):
            exp_date = exp_date.date()
        elif isinstance(exp_date, str):
            exp_date = datetime.strptime(exp_date, "%Y-%m-%d").date()
        self.date_entry = create_date_entry(card, initial_date=exp_date)
        self.date_entry.grid(row=4, column=1, padx=(0, 24), pady=8, sticky="w")

        self.recurring_var = ctk.IntVar(value=1 if self.expense["recurring"] else 0)
        self.recurring_cb = ctk.CTkCheckBox(
            card,
            text="Recurring Expense",
            variable=self.recurring_var,
            font=font_label(14),
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
        )
        self.recurring_cb.grid(row=5, column=1, padx=(0, 24), pady=10, sticky="w")

        ctk.CTkLabel(card, text="Notes", font=font_label(14)).grid(
            row=6, column=0, padx=(24, 12), pady=8, sticky="nw"
        )
        self.notes_box = ctk.CTkTextbox(
            card, height=110, font=font_label(13), fg_color=INPUT_BG, border_width=1, border_color=BORDER_COLOR
        )
        self.notes_box.insert("1.0", self.expense.get("notes") or "")
        self.notes_box.grid(row=6, column=1, padx=(0, 24), pady=8, sticky="nsew")
        card.grid_rowconfigure(6, weight=1)

        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.grid(row=7, column=0, columnspan=2, padx=24, pady=(16, 20), sticky="e")

        ctk.CTkButton(
            btn_row,
            text="Cancel",
            width=110,
            height=38,
            corner_radius=8,
            fg_color="transparent",
            border_width=1,
            border_color=BORDER_COLOR,
            hover_color="#1F2D4D",
            font=font_label(14),
            command=self.destroy,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row,
            text="Save Changes",
            width=140,
            height=38,
            corner_radius=8,
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            font=font_label(14, bold=True),
            command=self._save,
        ).pack(side="left")

    def _save(self) -> None:
        title = self.title_entry.get().strip()
        if not title:
            messagebox.showerror("Validation Error", "Title is required.", parent=self)
            return
        try:
            amount = parse_positive_amount(self.amount_entry.get(), "Amount")
            date_str = validate_date_str(self.date_entry.get())
        except ValueError as exc:
            messagebox.showerror("Validation Error", str(exc), parent=self)
            return

        category = self.category_menu.get()
        recurring = self.recurring_var.get()
        notes = self.notes_box.get("1.0", "end-1c").strip()

        try:
            database.update_expense(
                self.user_id,
                self.expense["id"],
                title,
                amount,
                category,
                date_str,
                recurring,
                notes,
            )
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Failed to update expense: {exc}", parent=self)
            return

        self.on_saved()
        self.destroy()


class ChartsWindow(ctk.CTkToplevel):
    """Separate window displaying expense analytics with matplotlib."""

    def __init__(self, master, user_id: int, username: str):
        super().__init__(master)
        self.user_id = user_id
        self.username = username

        self.title(f"Smart Expense Analyzer - Charts ({username})")
        self.configure(fg_color=BG_COLOR)
        self.resizable(True, True)
        self.minsize(900, 600)
        center_window(self, WINDOW_WIDTH, WINDOW_HEIGHT)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._figure: Figure | None = None
        self._canvas: FigureCanvasTkAgg | None = None

        self._build_ui()
        self._render_charts()

    def _build_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color=CARD_COLOR, corner_radius=12, border_width=1, border_color=BORDER_COLOR)
        header.pack(fill="x", padx=20, pady=(20, 12))

        ctk.CTkLabel(
            header,
            text="Expense Analytics Charts",
            font=font_heading(20),
            text_color=TEXT_PRIMARY,
        ).pack(side="left", padx=20, pady=14)

        ctk.CTkButton(
            header,
            text="Close",
            width=100,
            height=34,
            corner_radius=8,
            fg_color=DELETE_COLOR,
            hover_color=DELETE_HOVER,
            font=font_label(13, bold=True),
            command=self._on_close,
        ).pack(side="right", padx=(8, 20), pady=14)

        ctk.CTkButton(
            header,
            text="Refresh",
            width=110,
            height=34,
            corner_radius=8,
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            font=font_label(13, bold=True),
            command=self._render_charts,
        ).pack(side="right", padx=8, pady=14)

        self.chart_container = ctk.CTkFrame(
            self, fg_color=CARD_COLOR, corner_radius=12, border_width=1, border_color=BORDER_COLOR
        )
        self.chart_container.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    def _render_charts(self) -> None:
        for widget in self.chart_container.winfo_children():
            widget.destroy()

        if self._figure is not None:
            import matplotlib.pyplot as plt
            plt.close(self._figure)
            self._figure = None

        try:
            cat_data = database.get_expenses_by_category(self.user_id)
            monthly_data = database.get_monthly_spending_series(self.user_id)
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Unable to load chart data: {exc}", parent=self)
            return

        fig = Figure(figsize=(10.5, 5.4), dpi=100, facecolor=CARD_COLOR)
        self._figure = fig

        ax_pie = fig.add_subplot(1, 2, 1)
        ax_bar = fig.add_subplot(1, 2, 2)

        # Pie Chart: Expenses by Category
        ax_pie.set_facecolor(CARD_COLOR)
        ax_pie.set_title("Expenses by Category", color=TEXT_PRIMARY, fontsize=14, fontweight="bold", pad=16)
        if cat_data:
            labels = [item[0] for item in cat_data]
            values = [item[1] for item in cat_data]
            colors = [CHART_COLORS[i % len(CHART_COLORS)] for i in range(len(labels))]
            wedges, _texts, autotexts = ax_pie.pie(
                values,
                labels=None,
                autopct="%1.1f%%",
                startangle=140,
                colors=colors,
                pctdistance=0.75,
                wedgeprops={"edgecolor": CARD_COLOR, "linewidth": 1.5},
            )
            for autotext in autotexts:
                autotext.set_color(TEXT_PRIMARY)
                autotext.set_fontsize(9)
                autotext.set_fontweight("bold")
            legend = ax_pie.legend(
                wedges,
                [f"{lbl} (${val:,.2f})" for lbl, val in cat_data],
                loc="lower center",
                bbox_to_anchor=(0.5, -0.22),
                ncol=2,
                frameon=False,
                fontsize=8.5,
            )
            for text in legend.get_texts():
                text.set_color(TEXT_MUTED)
        else:
            ax_pie.text(
                0.5,
                0.5,
                "No expense data available",
                ha="center",
                va="center",
                color=TEXT_MUTED,
                fontsize=12,
                transform=ax_pie.transAxes,
            )
            ax_pie.set_xticks([])
            ax_pie.set_yticks([])

        # Bar Chart: Monthly Spending
        ax_bar.set_facecolor(CARD_COLOR)
        ax_bar.set_title("Monthly Spending", color=TEXT_PRIMARY, fontsize=14, fontweight="bold", pad=16)
        for spine in ["top", "right"]:
            ax_bar.spines[spine].set_visible(False)
        for spine in ["bottom", "left"]:
            ax_bar.spines[spine].set_color(BORDER_COLOR)

        if monthly_data:
            months = [item[0] for item in monthly_data]
            totals = [item[1] for item in monthly_data]
            bars = ax_bar.bar(months, totals, color="#3B82F6", width=0.55)
            ax_bar.set_ylabel("Amount ($)", color=TEXT_MUTED, fontsize=11)
            ax_bar.tick_params(axis="x", colors=TEXT_MUTED, rotation=30, labelsize=9)
            ax_bar.tick_params(axis="y", colors=TEXT_MUTED, labelsize=9)
            ax_bar.grid(axis="y", color=BORDER_COLOR, linestyle="--", alpha=0.5)
            ax_bar.set_axisbelow(True)

            max_val = max(totals) if totals else 1
            ax_bar.set_ylim(0, max_val * 1.18)
            for bar, val in zip(bars, totals):
                ax_bar.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + max_val * 0.02,
                    f"${val:,.0f}",
                    ha="center",
                    va="bottom",
                    color=TEXT_PRIMARY,
                    fontsize=9,
                )
        else:
            ax_bar.text(
                0.5,
                0.5,
                "No monthly spending data available",
                ha="center",
                va="center",
                color=TEXT_MUTED,
                fontsize=12,
                transform=ax_bar.transAxes,
            )
            ax_bar.set_xticks([])
            ax_bar.set_yticks([])

        fig.subplots_adjust(left=0.06, right=0.96, top=0.88, bottom=0.24, wspace=0.28)

        canvas = FigureCanvasTkAgg(fig, master=self.chart_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=12, pady=12)
        self._canvas = canvas

    def _on_close(self) -> None:
        if self._figure is not None:
            import matplotlib.pyplot as plt
            plt.close(self._figure)
            self._figure = None
        self.destroy()


class DashboardWindow(ctk.CTkToplevel):
    """Main workspace window displayed after user authentication."""

    def __init__(self, login_window: "LoginWindow", user: dict):
        super().__init__(login_window)
        self.login_window = login_window
        self.user = user
        self.user_id = user["id"]
        self.username = user["username"]

        self.title(f"Smart Expense Analyzer - {self.username}")
        self.configure(fg_color=BG_COLOR)
        self.resizable(True, True)
        self.minsize(960, 620)
        center_window(self, WINDOW_WIDTH, WINDOW_HEIGHT)
        self.protocol("WM_DELETE_WINDOW", self._on_app_exit)

        self.sidebar_buttons: dict[str, ctk.CTkButton] = {}
        self.active_section = "dashboard"
        self.charts_window: ChartsWindow | None = None
        self.ai_advisor_window: ai_advisor.AIAdvisorWindow | None = None

        self._configure_treeview_style()
        self._build_layout()
        self.refresh_summary_cards()
        self.show_section("dashboard")

    def _configure_treeview_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Expense.Treeview",
            background=CARD_COLOR,
            foreground=TEXT_PRIMARY,
            fieldbackground=CARD_COLOR,
            rowheight=32,
            borderwidth=0,
            font=(FONT_FAMILY, 10),
        )
        style.configure(
            "Expense.Treeview.Heading",
            background=ACCENT_COLOR,
            foreground=TEXT_PRIMARY,
            relief="flat",
            font=(FONT_FAMILY, 10, "bold"),
            padding=(8, 6),
        )
        style.map(
            "Expense.Treeview",
            background=[("selected", "#2563EB")],
            foreground=[("selected", TEXT_PRIMARY)],
        )
        style.map(
            "Expense.Treeview.Heading",
            background=[("active", ACCENT_HOVER)],
        )

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Left Sidebar
        sidebar = ctk.CTkFrame(
            self,
            width=220,
            corner_radius=0,
            fg_color=CARD_COLOR,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        ctk.CTkLabel(
            sidebar,
            text="Smart Expense\nAnalyzer",
            font=font_heading(18),
            text_color=TEXT_PRIMARY,
            justify="left",
        ).pack(padx=20, pady=(24, 24), anchor="w")

        nav_items = [
            ("dashboard", "Dashboard", lambda: self.show_section("dashboard")),
            ("add_expense", "Add Expense", lambda: self.show_section("add_expense")),
            ("view_expenses", "View Expenses", lambda: self.show_section("view_expenses")),
            ("budgets", "Budgets", lambda: self.show_section("budgets")),
            ("goals", "Goals", lambda: self.show_section("goals")),
            ("ai_advisor", "🤖 AI Advisor", self._open_ai_advisor_window),
            ("charts", "Charts", self._open_charts_window),
        ]

        for key, label, cmd in nav_items:
            btn = ctk.CTkButton(
                sidebar,
                text=label,
                height=40,
                corner_radius=8,
                anchor="w",
                font=font_label(14, bold=True),
                fg_color="transparent",
                hover_color=ACCENT_COLOR,
                text_color=TEXT_PRIMARY,
                command=cmd,
            )
            btn.pack(fill="x", padx=16, pady=5)
            self.sidebar_buttons[key] = btn

        ctk.CTkButton(
            sidebar,
            text="Logout",
            height=40,
            corner_radius=8,
            font=font_label(14, bold=True),
            fg_color=DELETE_COLOR,
            hover_color=DELETE_HOVER,
            text_color=TEXT_PRIMARY,
            command=self._logout,
        ).pack(side="bottom", fill="x", padx=16, pady=24)

        # Right Workspace
        right_area = ctk.CTkFrame(self, fg_color=BG_COLOR, corner_radius=0)
        right_area.grid(row=0, column=1, sticky="nsew", padx=20, pady=18)
        right_area.grid_columnconfigure(0, weight=1)
        right_area.grid_rowconfigure(2, weight=1)

        # Top Welcome Header
        header_row = ctk.CTkFrame(right_area, fg_color="transparent")
        header_row.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header_row.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header_row,
            text=f"Welcome, {self.username}",
            font=font_heading(20),
            text_color=TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            header_row,
            text=datetime.now().strftime("%B %d, %Y"),
            font=font_label(13),
            text_color=TEXT_MUTED,
        ).grid(row=0, column=1, sticky="e")

        # Top KPI Summary Cards
        cards_frame = ctk.CTkFrame(right_area, fg_color="transparent")
        cards_frame.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        for col in range(3):
            cards_frame.grid_columnconfigure(col, weight=1)

        self.spent_card_val = self._create_kpi_card(
            cards_frame, 0, "Total Spent This Month", "$0.00", pad_right=10
        )
        self.budget_card_val = self._create_kpi_card(
            cards_frame, 1, "Monthly Budget", "$0.00", pad_left=5, pad_right=5
        )
        self.remaining_card_val = self._create_kpi_card(
            cards_frame, 2, "Remaining Balance", "$0.00", pad_left=10
        )

        # Dynamic Main Content Area
        self.content_frame = ctk.CTkFrame(right_area, fg_color="transparent")
        self.content_frame.grid(row=2, column=0, sticky="nsew")
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)

    def _create_kpi_card(
        self,
        parent,
        column: int,
        title: str,
        initial_value: str,
        pad_left: int = 0,
        pad_right: int = 0,
    ) -> ctk.CTkLabel:
        card = ctk.CTkFrame(
            parent,
            fg_color=CARD_COLOR,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        card.grid(row=0, column=column, sticky="ew", padx=(pad_left, pad_right))

        ctk.CTkLabel(
            card,
            text=title,
            font=font_label(13),
            text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=18, pady=(14, 4))

        value_label = ctk.CTkLabel(
            card,
            text=initial_value,
            font=font_heading(20),
            text_color=TEXT_PRIMARY,
        )
        value_label.pack(anchor="w", padx=18, pady=(0, 14))
        return value_label

    def refresh_summary_cards(self) -> None:
        try:
            spent = database.get_monthly_spent(self.user_id)
            budget = database.get_budget(self.user_id)
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Failed to load summary data: {exc}", parent=self)
            return

        remaining = budget - spent
        self.spent_card_val.configure(text=f"${spent:,.2f}")
        self.budget_card_val.configure(text=f"${budget:,.2f}")
        self.remaining_card_val.configure(
            text=f"${remaining:,.2f}",
            text_color=DELETE_COLOR if remaining < 0 else TEXT_PRIMARY,
        )

    def _set_active_nav(self, active_key: str) -> None:
        self.active_section = active_key
        for key, btn in self.sidebar_buttons.items():
            if key == active_key:
                btn.configure(fg_color=ACCENT_COLOR)
            else:
                btn.configure(fg_color="transparent")

    def _clear_content(self) -> None:
        for widget in self.content_frame.winfo_children():
            widget.destroy()

    def show_section(self, section: str) -> None:
        self._set_active_nav(section)
        self._clear_content()
        self.refresh_summary_cards()

        if section == "dashboard":
            self._render_dashboard_home()
        elif section == "add_expense":
            self._render_add_expense()
        elif section == "view_expenses":
            self._render_view_expenses()
        elif section == "budgets":
            self._render_budgets()
        elif section == "goals":
            self._render_goals()

    # ------------------------------------------------------------------
    # Section 1: Dashboard Home
    # ------------------------------------------------------------------
    def _render_dashboard_home(self) -> None:
        container = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        container.grid(row=0, column=0, sticky="nsew")
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(1, weight=1)

        # Quick Actions Card
        actions_card = ctk.CTkFrame(
            container,
            fg_color=CARD_COLOR,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        actions_card.grid(row=0, column=0, sticky="ew", pady=(0, 14))

        ctk.CTkLabel(
            actions_card,
            text="Quick Actions",
            font=font_heading(18),
            text_color=TEXT_PRIMARY,
        ).pack(side="left", padx=20, pady=16)

        ctk.CTkButton(
            actions_card,
            text="View Charts",
            height=36,
            corner_radius=8,
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            font=font_label(13, bold=True),
            command=self._open_charts_window,
        ).pack(side="right", padx=(8, 20), pady=14)

        ctk.CTkButton(
            actions_card,
            text="Add Expense",
            height=36,
            corner_radius=8,
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            font=font_label(13, bold=True),
            command=lambda: self.show_section("add_expense"),
        ).pack(side="right", padx=8, pady=14)

        ctk.CTkButton(
            actions_card,
            text="Set Budget",
            height=36,
            corner_radius=8,
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            font=font_label(13, bold=True),
            command=lambda: self.show_section("budgets"),
        ).pack(side="right", padx=8, pady=14)

        # Recent Expenses Card
        recent_card = ctk.CTkFrame(
            container,
            fg_color=CARD_COLOR,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        recent_card.grid(row=1, column=0, sticky="nsew")
        recent_card.grid_columnconfigure(0, weight=1)
        recent_card.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            recent_card,
            text="Recent Expenses",
            font=font_heading(18),
            text_color=TEXT_PRIMARY,
        ).grid(row=0, column=0, padx=20, pady=(16, 10), sticky="w")

        table_wrap = ctk.CTkFrame(recent_card, fg_color="transparent")
        table_wrap.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 18))
        table_wrap.grid_columnconfigure(0, weight=1)
        table_wrap.grid_rowconfigure(0, weight=1)

        columns = ("id", "title", "amount", "category", "date", "recurring")
        tree = ttk.Treeview(
            table_wrap, columns=columns, show="headings", style="Expense.Treeview"
        )
        headers = {
            "id": ("ID", 55),
            "title": ("Title", 220),
            "amount": ("Amount", 110),
            "category": ("Category", 150),
            "date": ("Date", 110),
            "recurring": ("Recurring", 90),
        }
        for col, (text, width) in headers.items():
            tree.heading(col, text=text)
            anchor = "e" if col == "amount" else ("center" if col in ("id", "date", "recurring") else "w")
            tree.column(col, width=width, anchor=anchor)

        scrollbar = ttk.Scrollbar(table_wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        try:
            expenses = database.get_expenses(self.user_id)[:10]
            for exp in expenses:
                tree.insert(
                    "",
                    "end",
                    values=(
                        exp["id"],
                        exp["title"],
                        f"${exp['amount']:,.2f}",
                        exp["category"],
                        str(exp["date"]),
                        "Yes" if exp["recurring"] else "No",
                    ),
                )
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Unable to fetch recent expenses: {exc}", parent=self)

    # ------------------------------------------------------------------
    # Section 2: Add Expense
    # ------------------------------------------------------------------
    def _render_add_expense(self) -> None:
        card = ctk.CTkFrame(
            self.content_frame,
            fg_color=CARD_COLOR,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        card.grid(row=0, column=0, sticky="nsew")
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            card,
            text="Add New Expense",
            font=font_heading(20),
            text_color=TEXT_PRIMARY,
        ).grid(row=0, column=0, columnspan=2, padx=24, pady=(20, 18), sticky="w")

        ctk.CTkLabel(card, text="Title", font=font_label(14), text_color=TEXT_PRIMARY).grid(
            row=1, column=0, padx=(24, 16), pady=8, sticky="w"
        )
        self.add_title_entry = ctk.CTkEntry(
            card,
            height=38,
            placeholder_text="e.g., Weekly Groceries",
            font=font_label(14),
            fg_color=INPUT_BG,
            border_color=BORDER_COLOR,
        )
        self.add_title_entry.grid(row=1, column=1, padx=(0, 24), pady=8, sticky="ew")

        ctk.CTkLabel(card, text="Amount ($)", font=font_label(14), text_color=TEXT_PRIMARY).grid(
            row=2, column=0, padx=(24, 16), pady=8, sticky="w"
        )
        self.add_amount_entry = ctk.CTkEntry(
            card,
            height=38,
            placeholder_text="0.00",
            font=font_label(14),
            fg_color=INPUT_BG,
            border_color=BORDER_COLOR,
        )
        self.add_amount_entry.grid(row=2, column=1, padx=(0, 24), pady=8, sticky="ew")

        ctk.CTkLabel(card, text="Category", font=font_label(14), text_color=TEXT_PRIMARY).grid(
            row=3, column=0, padx=(24, 16), pady=8, sticky="w"
        )
        self.add_category_menu = ctk.CTkOptionMenu(
            card,
            values=EXPENSE_CATEGORIES,
            height=38,
            font=font_label(14),
            fg_color=INPUT_BG,
            button_color=ACCENT_COLOR,
            button_hover_color=ACCENT_HOVER,
        )
        self.add_category_menu.set(EXPENSE_CATEGORIES[0])
        self.add_category_menu.grid(row=3, column=1, padx=(0, 24), pady=8, sticky="ew")

        ctk.CTkLabel(card, text="Date", font=font_label(14), text_color=TEXT_PRIMARY).grid(
            row=4, column=0, padx=(24, 16), pady=8, sticky="w"
        )
        self.add_date_entry = create_date_entry(card, initial_date=date.today())
        self.add_date_entry.grid(row=4, column=1, padx=(0, 24), pady=8, sticky="w")

        self.add_recurring_var = ctk.IntVar(value=0)
        ctk.CTkCheckBox(
            card,
            text="Recurring Expense",
            variable=self.add_recurring_var,
            font=font_label(14),
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
        ).grid(row=5, column=1, padx=(0, 24), pady=10, sticky="w")

        ctk.CTkLabel(card, text="Notes", font=font_label(14), text_color=TEXT_PRIMARY).grid(
            row=6, column=0, padx=(24, 16), pady=8, sticky="nw"
        )
        self.add_notes_box = ctk.CTkTextbox(
            card,
            height=110,
            font=font_label(13),
            fg_color=INPUT_BG,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        self.add_notes_box.grid(row=6, column=1, padx=(0, 24), pady=8, sticky="nsew")
        card.grid_rowconfigure(6, weight=1)

        ctk.CTkButton(
            card,
            text="Save Expense",
            width=160,
            height=40,
            corner_radius=8,
            font=font_label(14, bold=True),
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            command=self._save_new_expense,
        ).grid(row=7, column=1, padx=(0, 24), pady=(12, 24), sticky="e")

    def _save_new_expense(self) -> None:
        title = self.add_title_entry.get().strip()
        if not title:
            messagebox.showerror("Validation Error", "Expense title is required.", parent=self)
            return

        if len(title) > 100:
            messagebox.showerror("Validation Error", "Title must be 100 characters or fewer.", parent=self)
            return

        try:
            amount = parse_positive_amount(self.add_amount_entry.get(), "Amount")
            date_str = validate_date_str(self.add_date_entry.get())
        except ValueError as exc:
            messagebox.showerror("Validation Error", str(exc), parent=self)
            return

        category = self.add_category_menu.get()
        recurring = self.add_recurring_var.get()
        notes = self.add_notes_box.get("1.0", "end-1c").strip()

        try:
            database.add_expense(self.user_id, title, amount, category, date_str, recurring, notes)
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Failed to save expense: {exc}", parent=self)
            return

        self.add_title_entry.delete(0, "end")
        self.add_amount_entry.delete(0, "end")
        self.add_category_menu.set(EXPENSE_CATEGORIES[0])
        self.add_date_entry.set_date(date.today())
        self.add_recurring_var.set(0)
        self.add_notes_box.delete("1.0", "end")

        self.refresh_summary_cards()
        messagebox.showinfo("Saved", "Expense added successfully.", parent=self)

    # ------------------------------------------------------------------
    # Section 3: View Expenses
    # ------------------------------------------------------------------
    def _render_view_expenses(self) -> None:
        card = ctk.CTkFrame(
            self.content_frame,
            fg_color=CARD_COLOR,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        card.grid(row=0, column=0, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            card,
            text="View & Manage Expenses",
            font=font_heading(20),
            text_color=TEXT_PRIMARY,
        ).grid(row=0, column=0, padx=20, pady=(16, 10), sticky="w")

        # Filter bar
        filter_bar = ctk.CTkFrame(card, fg_color="transparent")
        filter_bar.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 12))

        self.search_entry = ctk.CTkEntry(
            filter_bar,
            width=210,
            height=34,
            placeholder_text="Search by title...",
            font=font_label(13),
            fg_color=INPUT_BG,
            border_color=BORDER_COLOR,
        )
        self.search_entry.pack(side="left", padx=(0, 10))
        self.search_entry.bind("<KeyRelease>", lambda _e: self._load_expenses_table())

        self.filter_category_menu = ctk.CTkOptionMenu(
            filter_bar,
            values=["All Categories"] + EXPENSE_CATEGORIES,
            width=175,
            height=34,
            font=font_label(13),
            fg_color=INPUT_BG,
            button_color=ACCENT_COLOR,
            button_hover_color=ACCENT_HOVER,
            command=lambda _val: self._load_expenses_table(),
        )
        self.filter_category_menu.set("All Categories")
        self.filter_category_menu.pack(side="left", padx=(0, 10))

        self.use_date_filter_var = ctk.IntVar(value=0)
        ctk.CTkCheckBox(
            filter_bar,
            text="Filter Date:",
            variable=self.use_date_filter_var,
            font=font_label(13),
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            command=self._load_expenses_table,
        ).pack(side="left", padx=(0, 6))

        self.filter_date_entry = create_date_entry(filter_bar, initial_date=date.today())
        self.filter_date_entry.pack(side="left", padx=(0, 10))
        self.filter_date_entry.bind("<<DateEntrySelected>>", lambda _e: self._on_filter_date_selected())

        ctk.CTkButton(
            filter_bar,
            text="Apply",
            width=75,
            height=34,
            corner_radius=8,
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            font=font_label(13),
            command=self._load_expenses_table,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            filter_bar,
            text="Reset",
            width=75,
            height=34,
            corner_radius=8,
            fg_color="transparent",
            border_width=1,
            border_color=BORDER_COLOR,
            hover_color="#1F2D4D",
            font=font_label(13),
            command=self._reset_expense_filters,
        ).pack(side="left")

        # Treeview Table
        table_wrap = ctk.CTkFrame(card, fg_color="transparent")
        table_wrap.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 12))
        table_wrap.grid_columnconfigure(0, weight=1)
        table_wrap.grid_rowconfigure(0, weight=1)

        columns = ("id", "title", "amount", "category", "date", "recurring", "notes")
        self.expenses_tree = ttk.Treeview(
            table_wrap, columns=columns, show="headings", style="Expense.Treeview"
        )
        col_specs = {
            "id": ("ID", 50, "center"),
            "title": ("Title", 160, "w"),
            "amount": ("Amount", 95, "e"),
            "category": ("Category", 130, "w"),
            "date": ("Date", 95, "center"),
            "recurring": ("Recurring", 75, "center"),
            "notes": ("Notes", 180, "w"),
        }
        for col, (text, width, anchor) in col_specs.items():
            self.expenses_tree.heading(col, text=text)
            self.expenses_tree.column(col, width=width, anchor=anchor)

        y_scroll = ttk.Scrollbar(table_wrap, orient="vertical", command=self.expenses_tree.yview)
        self.expenses_tree.configure(yscrollcommand=y_scroll.set)
        self.expenses_tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")

        # Bottom Actions + Total
        bottom_bar = ctk.CTkFrame(card, fg_color="transparent")
        bottom_bar.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 18))

        ctk.CTkButton(
            bottom_bar,
            text="Edit Selected",
            width=130,
            height=36,
            corner_radius=8,
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            font=font_label(13, bold=True),
            command=self._edit_selected_expense,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            bottom_bar,
            text="Delete Selected",
            width=135,
            height=36,
            corner_radius=8,
            fg_color=DELETE_COLOR,
            hover_color=DELETE_HOVER,
            font=font_label(13, bold=True),
            command=self._delete_selected_expense,
        ).pack(side="left")

        self.filtered_total_label = ctk.CTkLabel(
            bottom_bar,
            text="Total Filtered: $0.00",
            font=font_heading(16),
            text_color=TEXT_PRIMARY,
        )
        self.filtered_total_label.pack(side="right")

        self._load_expenses_table()

    def _on_filter_date_selected(self) -> None:
        self.use_date_filter_var.set(1)
        self._load_expenses_table()

    def _reset_expense_filters(self) -> None:
        self.search_entry.delete(0, "end")
        self.filter_category_menu.set("All Categories")
        self.use_date_filter_var.set(0)
        self.filter_date_entry.set_date(date.today())
        self._load_expenses_table()

    def _load_expenses_table(self) -> None:
        for row_id in self.expenses_tree.get_children():
            self.expenses_tree.delete(row_id)

        search = self.search_entry.get().strip()
        category = self.filter_category_menu.get()
        date_str = ""
        if self.use_date_filter_var.get():
            try:
                date_str = validate_date_str(self.filter_date_entry.get())
            except ValueError:
                messagebox.showerror("Validation Error", "Invalid filter date format (YYYY-MM-DD).", parent=self)
                return

        try:
            rows = database.get_expenses(self.user_id, search=search, category=category, date_str=date_str)
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Unable to load expenses: {exc}", parent=self)
            return

        total = 0.0
        for exp in rows:
            total += exp["amount"]
            self.expenses_tree.insert(
                "",
                "end",
                values=(
                    exp["id"],
                    exp["title"],
                    f"${exp['amount']:,.2f}",
                    exp["category"],
                    str(exp["date"]),
                    "Yes" if exp["recurring"] else "No",
                    exp.get("notes") or "",
                ),
            )

        self.filtered_total_label.configure(text=f"Total Filtered: ${total:,.2f}")

    def _get_selected_expense_id(self) -> int | None:
        selected = self.expenses_tree.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Please select an expense first.", parent=self)
            return None
        values = self.expenses_tree.item(selected[0], "values")
        return int(values[0])

    def _edit_selected_expense(self) -> None:
        expense_id = self._get_selected_expense_id()
        if expense_id is None:
            return
        try:
            expense = database.get_expense_by_id(self.user_id, expense_id)
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Unable to fetch expense: {exc}", parent=self)
            return

        if not expense:
            messagebox.showerror("Error", "Expense record not found.", parent=self)
            return

        def on_saved():
            self._load_expenses_table()
            self.refresh_summary_cards()

        EditExpenseDialog(self, self.user_id, expense, on_saved)

    def _delete_selected_expense(self) -> None:
        expense_id = self._get_selected_expense_id()
        if expense_id is None:
            return
        if not messagebox.askyesno(
            "Confirm Delete", "Are you sure you want to delete the selected expense?", parent=self
        ):
            return
        try:
            database.delete_expense(self.user_id, expense_id)
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Failed to delete expense: {exc}", parent=self)
            return

        self._load_expenses_table()
        self.refresh_summary_cards()

    # ------------------------------------------------------------------
    # Section 4: Budgets
    # ------------------------------------------------------------------
    def _render_budgets(self) -> None:
        card = ctk.CTkFrame(
            self.content_frame,
            fg_color=CARD_COLOR,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        card.grid(row=0, column=0, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="Monthly Budget",
            font=font_heading(20),
            text_color=TEXT_PRIMARY,
        ).grid(row=0, column=0, padx=24, pady=(22, 16), sticky="w")

        # Input row
        form_row = ctk.CTkFrame(card, fg_color="transparent")
        form_row.grid(row=1, column=0, padx=24, pady=(0, 24), sticky="w")

        ctk.CTkLabel(
            form_row, text="Set Monthly Budget ($):", font=font_label(14), text_color=TEXT_PRIMARY
        ).pack(side="left", padx=(0, 12))

        self.budget_amount_entry = ctk.CTkEntry(
            form_row,
            width=200,
            height=38,
            placeholder_text="Enter budget amount",
            font=font_label(14),
            fg_color=INPUT_BG,
            border_color=BORDER_COLOR,
        )
        self.budget_amount_entry.pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            form_row,
            text="Save Budget",
            width=140,
            height=38,
            corner_radius=8,
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            font=font_label(14, bold=True),
            command=self._save_budget,
        ).pack(side="left")

        # Progress Card
        progress_card = ctk.CTkFrame(
            card,
            fg_color=INPUT_BG,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        progress_card.grid(row=2, column=0, padx=24, pady=(0, 24), sticky="ew")
        progress_card.grid_columnconfigure(0, weight=1)

        self.budget_stats_label = ctk.CTkLabel(
            progress_card,
            text="",
            font=font_label(15, bold=True),
            text_color=TEXT_PRIMARY,
        )
        self.budget_stats_label.grid(row=0, column=0, padx=20, pady=(18, 10), sticky="w")

        self.budget_progress_bar = ctk.CTkProgressBar(
            progress_card,
            height=20,
            corner_radius=10,
            fg_color=CARD_COLOR,
            progress_color=ACCENT_COLOR,
        )
        self.budget_progress_bar.grid(row=1, column=0, padx=20, pady=(0, 12), sticky="ew")

        self.budget_warning_label = ctk.CTkLabel(
            progress_card,
            text="",
            font=font_label(14, bold=True),
            text_color=TEXT_MUTED,
        )
        self.budget_warning_label.grid(row=2, column=0, padx=20, pady=(0, 18), sticky="w")

        self._refresh_budget_display()

    def _refresh_budget_display(self) -> None:
        try:
            budget = database.get_budget(self.user_id)
            spent = database.get_monthly_spent(self.user_id)
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Unable to load budget data: {exc}", parent=self)
            return

        self.budget_amount_entry.delete(0, "end")
        if budget > 0:
            self.budget_amount_entry.insert(0, f"{budget:.2f}")

        if budget <= 0:
            self.budget_stats_label.configure(
                text=f"Spent this month: ${spent:,.2f}  |  Monthly Budget: Not Set"
            )
            self.budget_progress_bar.set(0)
            self.budget_progress_bar.configure(progress_color=ACCENT_COLOR)
            self.budget_warning_label.configure(
                text="Enter a monthly budget above to track your spending progress.",
                text_color=TEXT_MUTED,
            )
            return

        ratio = spent / budget
        pct = ratio * 100
        self.budget_progress_bar.set(min(ratio, 1.0))
        self.budget_stats_label.configure(
            text=f"Spent: ${spent:,.2f} of ${budget:,.2f} ({pct:.1f}%)"
        )

        if pct > 100:
            self.budget_progress_bar.configure(progress_color=DELETE_COLOR)
            self.budget_warning_label.configure(
                text=f"RED WARNING: Budget exceeded by ${spent - budget:,.2f} ({pct:.1f}% used).",
                text_color=DELETE_COLOR,
            )
        elif pct > 80:
            self.budget_progress_bar.configure(progress_color=WARNING_ORANGE)
            self.budget_warning_label.configure(
                text=f"ORANGE WARNING: You have used {pct:.1f}% of your monthly budget.",
                text_color=WARNING_ORANGE,
            )
        else:
            self.budget_progress_bar.configure(progress_color=SUCCESS_GREEN)
            self.budget_warning_label.configure(
                text=f"Within budget: ${budget - spent:,.2f} remaining this month.",
                text_color=SUCCESS_GREEN,
            )

    def _save_budget(self) -> None:
        try:
            amount = parse_positive_amount(
                self.budget_amount_entry.get(), "Monthly Budget", allow_zero=True
            )
            database.set_budget(self.user_id, amount)
        except ValueError as exc:
            messagebox.showerror("Validation Error", str(exc), parent=self)
            return
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Failed to save budget: {exc}", parent=self)
            return

        self.refresh_summary_cards()
        self._refresh_budget_display()
        messagebox.showinfo("Saved", "Monthly budget updated.", parent=self)

    # ------------------------------------------------------------------
    # Section 5: Goals
    # ------------------------------------------------------------------
    def _render_goals(self) -> None:
        container = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        container.grid(row=0, column=0, sticky="nsew")
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(1, weight=1)

        # Add Goal Form Card
        form_card = ctk.CTkFrame(
            container,
            fg_color=CARD_COLOR,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        form_card.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        form_card.grid_columnconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkLabel(
            form_card,
            text="Savings Goals",
            font=font_heading(20),
            text_color=TEXT_PRIMARY,
        ).grid(row=0, column=0, columnspan=4, padx=20, pady=(16, 12), sticky="w")

        ctk.CTkLabel(form_card, text="Goal Name", font=font_label(13), text_color=TEXT_MUTED).grid(
            row=1, column=0, padx=(20, 8), sticky="w"
        )
        ctk.CTkLabel(form_card, text="Target Amount ($)", font=font_label(13), text_color=TEXT_MUTED).grid(
            row=1, column=1, padx=8, sticky="w"
        )
        ctk.CTkLabel(form_card, text="Saved Amount ($)", font=font_label(13), text_color=TEXT_MUTED).grid(
            row=1, column=2, padx=8, sticky="w"
        )
        ctk.CTkLabel(form_card, text="Deadline", font=font_label(13), text_color=TEXT_MUTED).grid(
            row=1, column=3, padx=(8, 20), sticky="w"
        )

        self.goal_name_entry = ctk.CTkEntry(
            form_card,
            height=36,
            placeholder_text="e.g., Emergency Fund",
            font=font_label(13),
            fg_color=INPUT_BG,
            border_color=BORDER_COLOR,
        )
        self.goal_name_entry.grid(row=2, column=0, padx=(20, 8), pady=(4, 14), sticky="ew")

        self.goal_target_entry = ctk.CTkEntry(
            form_card,
            height=36,
            placeholder_text="5000.00",
            font=font_label(13),
            fg_color=INPUT_BG,
            border_color=BORDER_COLOR,
        )
        self.goal_target_entry.grid(row=2, column=1, padx=8, pady=(4, 14), sticky="ew")

        self.goal_saved_entry = ctk.CTkEntry(
            form_card,
            height=36,
            placeholder_text="0.00",
            font=font_label(13),
            fg_color=INPUT_BG,
            border_color=BORDER_COLOR,
        )
        self.goal_saved_entry.insert(0, "0.00")
        self.goal_saved_entry.grid(row=2, column=2, padx=8, pady=(4, 14), sticky="ew")

        deadline_wrap = ctk.CTkFrame(form_card, fg_color="transparent")
        deadline_wrap.grid(row=2, column=3, padx=(8, 20), pady=(4, 14), sticky="ew")
        self.goal_deadline_entry = create_date_entry(deadline_wrap, initial_date=date.today())
        self.goal_deadline_entry.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            deadline_wrap,
            text="Add Goal",
            width=100,
            height=36,
            corner_radius=8,
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            font=font_label(13, bold=True),
            command=self._add_goal,
        ).pack(side="right")

        # Goals List
        self.goals_scroll = ctk.CTkScrollableFrame(
            container,
            fg_color=CARD_COLOR,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        self.goals_scroll.grid(row=1, column=0, sticky="nsew")
        self.goals_scroll.grid_columnconfigure(0, weight=1)

        self._refresh_goals_list()

    def _add_goal(self) -> None:
        name = self.goal_name_entry.get().strip()
        if not name:
            messagebox.showerror("Validation Error", "Goal name is required.", parent=self)
            return
        if len(name) > 100:
            messagebox.showerror("Validation Error", "Goal name must be 100 characters or fewer.", parent=self)
            return

        try:
            target = parse_positive_amount(self.goal_target_entry.get(), "Target Amount")
            saved_raw = self.goal_saved_entry.get().strip() or "0"
            saved = parse_positive_amount(saved_raw, "Saved Amount", allow_zero=True)
            deadline = validate_date_str(self.goal_deadline_entry.get())
        except ValueError as exc:
            messagebox.showerror("Validation Error", str(exc), parent=self)
            return

        try:
            database.add_goal(self.user_id, name, target, saved, deadline)
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Failed to add goal: {exc}", parent=self)
            return

        self.goal_name_entry.delete(0, "end")
        self.goal_target_entry.delete(0, "end")
        self.goal_saved_entry.delete(0, "end")
        self.goal_saved_entry.insert(0, "0.00")
        self.goal_deadline_entry.set_date(date.today())

        self._refresh_goals_list()

    def _refresh_goals_list(self) -> None:
        for widget in self.goals_scroll.winfo_children():
            widget.destroy()

        try:
            goals = database.get_goals(self.user_id)
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Unable to load goals: {exc}", parent=self)
            return

        if not goals:
            ctk.CTkLabel(
                self.goals_scroll,
                text="No savings goals added yet.",
                font=font_label(14),
                text_color=TEXT_MUTED,
            ).grid(row=0, column=0, padx=20, pady=30)
            return

        for idx, goal in enumerate(goals):
            item = ctk.CTkFrame(
                self.goals_scroll,
                fg_color=INPUT_BG,
                corner_radius=10,
                border_width=1,
                border_color=BORDER_COLOR,
            )
            item.grid(row=idx, column=0, padx=12, pady=8, sticky="ew")
            item.grid_columnconfigure(0, weight=1)

            pct = (goal["saved"] / goal["target"] * 100) if goal["target"] > 0 else 0.0
            progress_val = min(max(pct / 100.0, 0.0), 1.0)

            top_row = ctk.CTkFrame(item, fg_color="transparent")
            top_row.grid(row=0, column=0, padx=16, pady=(12, 6), sticky="ew")

            ctk.CTkLabel(
                top_row,
                text=goal["name"],
                font=font_label(15, bold=True),
                text_color=TEXT_PRIMARY,
            ).pack(side="left")

            ctk.CTkLabel(
                top_row,
                text=f"Deadline: {goal['deadline']}",
                font=font_label(13),
                text_color=TEXT_MUTED,
            ).pack(side="right")

            bar_row = ctk.CTkFrame(item, fg_color="transparent")
            bar_row.grid(row=1, column=0, padx=16, pady=(0, 12), sticky="ew")
            bar_row.grid_columnconfigure(0, weight=1)

            bar = ctk.CTkProgressBar(
                bar_row,
                height=16,
                corner_radius=8,
                fg_color=CARD_COLOR,
                progress_color=SUCCESS_GREEN if pct >= 100 else "#3B82F6",
            )
            bar.set(progress_val)
            bar.grid(row=0, column=0, sticky="ew", padx=(0, 14))

            ctk.CTkLabel(
                bar_row,
                text=f"${goal['saved']:,.2f} / ${goal['target']:,.2f} ({pct:.1f}%)",
                font=font_label(13, bold=True),
                text_color=TEXT_PRIMARY,
            ).grid(row=0, column=1, padx=(0, 12))

            ctk.CTkButton(
                bar_row,
                text="Update Saved",
                width=115,
                height=32,
                corner_radius=8,
                fg_color=ACCENT_COLOR,
                hover_color=ACCENT_HOVER,
                font=font_label(12, bold=True),
                command=lambda g=goal: self._update_goal_saved(g),
            ).grid(row=0, column=2, padx=(0, 8))

            ctk.CTkButton(
                bar_row,
                text="Delete",
                width=80,
                height=32,
                corner_radius=8,
                fg_color=DELETE_COLOR,
                hover_color=DELETE_HOVER,
                font=font_label(12, bold=True),
                command=lambda gid=goal["id"]: self._delete_goal(gid),
            ).grid(row=0, column=3)

    def _update_goal_saved(self, goal: dict) -> None:
        dialog = ctk.CTkInputDialog(
            text=f"Enter new saved amount for '{goal['name']}' (Target: ${goal['target']:,.2f}):",
            title="Update Saved Amount",
        )
        raw_val = dialog.get_input()
        if raw_val is None:
            return
        try:
            new_saved = parse_positive_amount(raw_val, "Saved Amount", allow_zero=True)
            database.update_goal_saved(self.user_id, goal["id"], new_saved)
        except ValueError as exc:
            messagebox.showerror("Validation Error", str(exc), parent=self)
            return
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Failed to update goal: {exc}", parent=self)
            return

        self._refresh_goals_list()

    def _delete_goal(self, goal_id: int) -> None:
        if not messagebox.askyesno("Confirm Delete", "Delete this savings goal?", parent=self):
            return
        try:
            database.delete_goal(self.user_id, goal_id)
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Failed to delete goal: {exc}", parent=self)
            return
        self._refresh_goals_list()

    # ------------------------------------------------------------------
    # Charts Window & Logout
    # ------------------------------------------------------------------
    def _open_ai_advisor_window(self):
        self.ai_advisor_window = ai_advisor.open_ai_advisor(self, self.user_id)
        return self.ai_advisor_window

    def _open_charts_window(self) -> None:
        if self.charts_window is not None and self.charts_window.winfo_exists():
            self.charts_window.focus()
            self.charts_window._render_charts()
            return
        self.charts_window = ChartsWindow(self, self.user_id, self.username)

    def _logout(self) -> None:
        if self.ai_advisor_window is not None and self.ai_advisor_window.winfo_exists():
            self.ai_advisor_window.destroy()
        if self.charts_window is not None and self.charts_window.winfo_exists():
            self.charts_window._on_close()
        self.destroy()
        self.login_window.show_again()

    def _on_app_exit(self) -> None:
        if self.ai_advisor_window is not None and self.ai_advisor_window.winfo_exists():
            self.ai_advisor_window.destroy()
        if self.charts_window is not None and self.charts_window.winfo_exists():
            self.charts_window._on_close()
        self.login_window.destroy()


class LoginWindow(ctk.CTk):
    """Main entry Login window for Smart Expense Analyzer."""

    def __init__(self):
        super().__init__()
        self.title("Smart Expense Analyzer - Login")
        self.configure(fg_color=BG_COLOR)
        self.resizable(True, True)
        self.minsize(800, 560)
        center_window(self, WINDOW_WIDTH, WINDOW_HEIGHT)

        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color=BG_COLOR)
        container.pack(fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        card = ctk.CTkFrame(
            container,
            fg_color=CARD_COLOR,
            corner_radius=14,
            border_width=1,
            border_color=BORDER_COLOR,
            width=440,
        )
        card.grid(row=0, column=0, padx=30, pady=30)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="Smart Expense Analyzer",
            font=font_heading(22),
            text_color=TEXT_PRIMARY,
        ).grid(row=0, column=0, padx=36, pady=(34, 6), sticky="w")

        ctk.CTkLabel(
            card,
            text="Sign in to manage your expenses, budgets, and goals.",
            font=font_label(13),
            text_color=TEXT_MUTED,
        ).grid(row=1, column=0, padx=36, pady=(0, 24), sticky="w")

        ctk.CTkLabel(card, text="Username", font=font_label(14), text_color=TEXT_PRIMARY).grid(
            row=2, column=0, padx=36, pady=(0, 6), sticky="w"
        )
        self.username_entry = ctk.CTkEntry(
            card,
            width=368,
            height=40,
            placeholder_text="Enter username",
            font=font_label(14),
            fg_color=INPUT_BG,
            border_color=BORDER_COLOR,
        )
        self.username_entry.grid(row=3, column=0, padx=36, pady=(0, 14), sticky="ew")

        ctk.CTkLabel(card, text="Password", font=font_label(14), text_color=TEXT_PRIMARY).grid(
            row=4, column=0, padx=36, pady=(0, 6), sticky="w"
        )
        self.password_entry = ctk.CTkEntry(
            card,
            width=368,
            height=40,
            placeholder_text="Enter password",
            show="*",
            font=font_label(14),
            fg_color=INPUT_BG,
            border_color=BORDER_COLOR,
        )
        self.password_entry.grid(row=5, column=0, padx=36, pady=(0, 24), sticky="ew")
        self.password_entry.bind("<Return>", lambda _event: self._handle_login())

        ctk.CTkButton(
            card,
            text="Login",
            height=42,
            corner_radius=8,
            font=font_label(14, bold=True),
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER,
            command=self._handle_login,
        ).grid(row=6, column=0, padx=36, pady=(0, 12), sticky="ew")

        ctk.CTkButton(
            card,
            text="Create New Account (Sign Up)",
            height=38,
            corner_radius=8,
            font=font_label(13),
            fg_color="transparent",
            border_width=1,
            border_color=BORDER_COLOR,
            hover_color="#1F2D4D",
            command=self._open_signup,
        ).grid(row=7, column=0, padx=36, pady=(0, 32), sticky="ew")

        self.username_entry.focus_set()

    def _handle_login(self) -> None:
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            messagebox.showerror("Login Error", "Please enter both username and password.", parent=self)
            return

        try:
            user = database.authenticate_user(username, password)
        except MySQLError as exc:
            messagebox.showerror("Database Error", f"Could not verify credentials: {exc}", parent=self)
            return

        if not user:
            messagebox.showerror(
                "Login Failed", "Invalid username or password, or user does not exist.", parent=self
            )
            return

        self.withdraw()
        DashboardWindow(self, user)

    def _open_signup(self) -> None:
        self.withdraw()
        SignupWindow(self)

    def show_again(self) -> None:
        self.username_entry.delete(0, "end")
        self.password_entry.delete(0, "end")
        self.deiconify()
        center_window(self, WINDOW_WIDTH, WINDOW_HEIGHT)
        self.username_entry.focus_set()


def main() -> None:
    try:
        database.init_db()
    except MySQLError as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Database Connection Error",
            f"Unable to connect to MySQL or initialize database.\n\n"
            f"Check your .env credentials and ensure MySQL Server is running.\n\nDetails: {exc}",
        )
        root.destroy()
        return

    app = LoginWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
