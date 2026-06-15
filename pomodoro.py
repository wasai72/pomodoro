#!/usr/bin/env python3
"""
🍅 番茄钟 - Pomodoro Timer
一个简洁美观的桌面番茄钟应用
"""

import tkinter as tk
import os
import subprocess
import json
from datetime import date

# ============== 配置 ==============
WORK_MIN = 25
SHORT_BREAK_MIN = 5
LONG_BREAK_MIN = 15
SESSIONS_BEFORE_LONG = 4

# 模式配置：duration (minutes), color key, label, canvas text
MODE_CONFIG = {
    "work": {"minutes": WORK_MIN, "color": "work", "label": "🔥 专注工作", "canvas_text": "专注中"},
    "short_break": {"minutes": SHORT_BREAK_MIN, "color": "short_break", "label": "☕ 短休息", "canvas_text": "短休息"},
    "long_break": {"minutes": LONG_BREAK_MIN, "color": "long_break", "label": "☕ 长休息 - 好好放松！", "canvas_text": "长休息"},
}

COLORS = {
    "bg": "#1a1a2e",
    "card_bg": "#16213e",
    "work": "#e94560",
    "short_break": "#4ecdc4",
    "long_break": "#a8e6cf",
    "text": "#ffffff",
    "text_dim": "#8d99ae",
    "button_bg": "#0f3460",
    "button_hover": "#1a5276",
    "progress_bg": "#2d3436",
}

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pomodoro_data.json")


class PomodoroTimer:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("🍅 番茄钟")
        self.window.geometry("420x620")
        self.window.resizable(False, False)
        self.window.configure(bg=COLORS["bg"])

        self.timer_id = None
        self.is_running = False
        self.current_mode = "work"
        self.remaining_seconds = WORK_MIN * 60
        self.completed_sessions = 0
        self.total_today = self._load_today_count()

        self._setup_ui()
        self._center_window()

    # ===== Helpers =====

    def _mode_color(self):
        return COLORS[MODE_CONFIG[self.current_mode]["color"]]

    def _mode_total_seconds(self):
        return MODE_CONFIG[self.current_mode]["minutes"] * 60

    def _cancel_timer(self):
        if self.timer_id:
            self.window.after_cancel(self.timer_id)
            self.timer_id = None

    def _center_window(self):
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() // 2) - (420 // 2)
        y = (self.window.winfo_screenheight() // 2) - (620 // 2)
        self.window.geometry(f"420x620+{x}+{y}")

    # ===== UI Setup =====

    def _setup_ui(self):
        title_frame = tk.Frame(self.window, bg=COLORS["bg"])
        title_frame.pack(pady=(20, 10))

        tk.Label(
            title_frame,
            text="🍅 番茄钟",
            font=("SF Pro Display", 24, "bold"),
            bg=COLORS["bg"],
            fg=COLORS["text"],
        ).pack()

        self.mode_label = tk.Label(
            self.window,
            text="专注工作",
            font=("SF Pro Display", 14),
            bg=COLORS["bg"],
            fg=COLORS["work"],
        )
        self.mode_label.pack(pady=(5, 15))

        self.canvas_size = 280
        self.canvas = tk.Canvas(
            self.window,
            width=self.canvas_size,
            height=self.canvas_size,
            bg=COLORS["bg"],
            highlightthickness=0,
        )
        self.canvas.pack(pady=10)
        self._draw_timer()

        # Control buttons
        control_frame = tk.Frame(self.window, bg=COLORS["bg"])
        control_frame.pack(pady=20)

        btn_font = ("SF Pro Display", 13)
        btn_padx, btn_pady = 18, 8

        self.reset_btn = tk.Button(
            control_frame, text="⟳ 重置", font=btn_font,
            bg=COLORS["button_bg"], fg=COLORS["text"],
            activebackground=COLORS["button_hover"], activeforeground=COLORS["text"],
            border=0, padx=btn_padx, pady=btn_pady, cursor="hand2",
            command=self.reset_timer,
        )
        self.reset_btn.grid(row=0, column=0, padx=8)

        self.start_btn = tk.Button(
            control_frame, text="▶ 开始", font=("SF Pro Display", 14, "bold"),
            bg=COLORS["work"], fg=COLORS["text"],
            activebackground="#c0392b", activeforeground=COLORS["text"],
            border=0, padx=24, pady=btn_pady, cursor="hand2",
            command=self._toggle_timer,
        )
        self.start_btn.grid(row=0, column=1, padx=8)

        self.skip_btn = tk.Button(
            control_frame, text="⏭ 跳过", font=btn_font,
            bg=COLORS["button_bg"], fg=COLORS["text"],
            activebackground=COLORS["button_hover"], activeforeground=COLORS["text"],
            border=0, padx=btn_padx, pady=btn_pady, cursor="hand2",
            command=self._skip_session,
        )
        self.skip_btn.grid(row=0, column=2, padx=8)

        # Progress dots
        progress_frame = tk.Frame(self.window, bg=COLORS["bg"])
        progress_frame.pack(pady=(10, 5))

        tk.Label(
            progress_frame, text="当前轮次",
            font=("SF Pro Display", 11), bg=COLORS["bg"], fg=COLORS["text_dim"],
        ).pack()

        dots_frame = tk.Frame(progress_frame, bg=COLORS["bg"])
        dots_frame.pack(pady=5)
        self.dot_labels = []
        for i in range(SESSIONS_BEFORE_LONG):
            dot = tk.Label(
                dots_frame, text="○", font=("SF Pro Display", 18),
                bg=COLORS["bg"], fg=COLORS["text_dim"],
            )
            dot.grid(row=0, column=i, padx=6)
            self.dot_labels.append(dot)

        # Stats card
        stats_frame = tk.Frame(self.window, bg=COLORS["card_bg"], padx=20, pady=12)
        stats_frame.pack(pady=15, padx=30, fill="x")

        tk.Label(
            stats_frame, text="📊 今日统计",
            font=("SF Pro Display", 12, "bold"), bg=COLORS["card_bg"], fg=COLORS["text"],
        ).pack(anchor="w")

        stat_detail = tk.Frame(stats_frame, bg=COLORS["card_bg"])
        stat_detail.pack(fill="x", pady=(8, 0))
        tk.Label(
            stat_detail, text="完成番茄数:",
            font=("SF Pro Display", 11), bg=COLORS["card_bg"], fg=COLORS["text_dim"],
        ).pack(side="left")
        self.stats_label = tk.Label(
            stat_detail, text=f"🍅 × {self.total_today}",
            font=("SF Pro Display", 13, "bold"), bg=COLORS["card_bg"], fg=COLORS["work"],
        )
        self.stats_label.pack(side="right")

        stat_time = tk.Frame(stats_frame, bg=COLORS["card_bg"])
        stat_time.pack(fill="x", pady=(5, 0))
        tk.Label(
            stat_time, text="专注时长:",
            font=("SF Pro Display", 11), bg=COLORS["card_bg"], fg=COLORS["text_dim"],
        ).pack(side="left")
        self.time_stats_label = tk.Label(
            stat_time, text=f"⏱ {self.total_today * WORK_MIN} 分钟",
            font=("SF Pro Display", 13, "bold"), bg=COLORS["card_bg"], fg=COLORS["short_break"],
        )
        self.time_stats_label.pack(side="right")

    # ===== Timer Drawing =====

    def _draw_timer(self):
        self.canvas.delete("all")

        center = self.canvas_size // 2
        radius = 120
        line_width = 8
        color = self._mode_color()
        total_seconds = self._mode_total_seconds()

        self.canvas.create_oval(
            center - radius, center - radius,
            center + radius, center + radius,
            outline=COLORS["progress_bg"], width=line_width,
        )

        progress = self.remaining_seconds / total_seconds
        if progress < 1.0:
            self.canvas.create_arc(
                center - radius, center - radius,
                center + radius, center + radius,
                start=90, extent=progress * 360,
                outline=color, width=line_width, style="arc",
            )
        else:
            self.canvas.create_oval(
                center - radius, center - radius,
                center + radius, center + radius,
                outline=color, width=line_width,
            )

        minutes = self.remaining_seconds // 60
        seconds = self.remaining_seconds % 60
        self.canvas.create_text(
            center, center - 10,
            text=f"{minutes:02d}:{seconds:02d}",
            font=("SF Mono", 42, "bold"), fill=COLORS["text"],
        )
        self.canvas.create_text(
            center, center + 35,
            text=MODE_CONFIG[self.current_mode]["canvas_text"],
            font=("SF Pro Display", 13), fill=color,
        )

    # ===== Timer Controls =====

    def _toggle_timer(self):
        if self.is_running:
            self._pause_timer()
        else:
            self._start_timer()

    def _start_timer(self):
        self.is_running = True
        self.start_btn.config(text="⏸ 暂停", bg="#f39c12")
        self._countdown()

    def _pause_timer(self):
        self.is_running = False
        self._cancel_timer()
        self.start_btn.config(text="▶ 继续", bg=self._mode_color())

    def reset_timer(self):
        self.is_running = False
        self._cancel_timer()
        self.remaining_seconds = self._mode_total_seconds()
        self.start_btn.config(text="▶ 开始", bg=self._mode_color())
        self._draw_timer()

    def _skip_session(self):
        self.is_running = False
        self._cancel_timer()
        self._switch_mode()

    def _countdown(self):
        if self.remaining_seconds > 0 and self.is_running:
            self.remaining_seconds -= 1
            self._draw_timer()
            self._update_window_title()
            self.timer_id = self.window.after(1000, self._countdown)
        elif self.remaining_seconds <= 0:
            self.is_running = False
            self._timer_complete()

    def _timer_complete(self):
        self._play_sound()
        self._send_notification()

        if self.current_mode == "work":
            self.completed_sessions += 1
            self.total_today += 1
            self._save_today_count()
            self._update_stats()
            self._update_dots()

        self._switch_mode()

    def _switch_mode(self):
        if self.current_mode == "work":
            if self.completed_sessions >= SESSIONS_BEFORE_LONG:
                self.current_mode = "long_break"
                self.completed_sessions = 0
            else:
                self.current_mode = "short_break"
        else:
            self.current_mode = "work"

        cfg = MODE_CONFIG[self.current_mode]
        self.remaining_seconds = cfg["minutes"] * 60
        self.mode_label.config(text=cfg["label"], fg=COLORS[cfg["color"]])
        self.start_btn.config(text="▶ 开始", bg=self._mode_color())
        self._draw_timer()
        self._update_dots()
        self._update_window_title()

    # ===== UI Updates =====

    def _update_dots(self):
        for i, dot in enumerate(self.dot_labels):
            if i < self.completed_sessions:
                dot.config(text="●", fg=COLORS["work"])
            else:
                dot.config(text="○", fg=COLORS["text_dim"])

    def _update_stats(self):
        self.stats_label.config(text=f"🍅 × {self.total_today}")
        self.time_stats_label.config(text=f"⏱ {self.total_today * WORK_MIN} 分钟")

    def _update_window_title(self):
        minutes = self.remaining_seconds // 60
        seconds = self.remaining_seconds % 60
        mode_emoji = "🍅" if self.current_mode == "work" else "☕"
        self.window.title(f"{mode_emoji} {minutes:02d}:{seconds:02d} - 番茄钟")

    # ===== Notifications =====

    def _play_sound(self):
        try:
            subprocess.Popen(
                ["afplay", "/System/Library/Sounds/Glass.aiff"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        except Exception:
            self.window.bell()

    def _send_notification(self):
        try:
            if self.current_mode == "work":
                title = "🍅 番茄完成！"
                message = f"太棒了！你已完成第 {self.total_today} 个番茄，休息一下吧~"
            else:
                title = "⏰ 休息结束！"
                message = "休息时间到了，准备开始下一个番茄吧！"

            subprocess.Popen([
                "osascript", "-e",
                f'display notification "{message}" with title "{title}" sound name "Glass"',
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass

    # ===== Persistence =====

    def _load_today_count(self):
        try:
            with open(DATA_FILE, "r") as f:
                data = json.load(f)
            return data.get(str(date.today()), 0)
        except (FileNotFoundError, json.JSONDecodeError):
            return 0

    def _save_today_count(self):
        try:
            try:
                with open(DATA_FILE, "r") as f:
                    data = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                data = {}

            today = str(date.today())
            data[today] = self.total_today

            # Keep only the last 7 days
            keys = sorted(data.keys())
            if len(keys) > 7:
                for k in keys[:-7]:
                    del data[k]

            with open(DATA_FILE, "w") as f:
                json.dump(data, f, indent=2)
        except OSError:
            pass

    def run(self):
        self.window.mainloop()


if __name__ == "__main__":
    app = PomodoroTimer()
    app.run()
