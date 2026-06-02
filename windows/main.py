# -*- coding: utf-8 -*-
"""
YT Meta - Windows desktop edition.

A Tkinter GUI over the local rule-based metadata engine (metagen.py). Mirrors
the Android app: Shorts / long-form modes, keyword + song + lyrics inputs,
hours:minutes timestamp scaling, Generate / Regenerate, and three copyable
output blocks (Title / Description / Tags).

Difference from the Android build: the keywords you type are NEVER used
verbatim - every keyword is swapped to a similar word (see synonyms.py) before
generation, so each render uses fresh, on-theme vocabulary.
"""

import tkinter as tk
from tkinter import messagebox

import metagen

BG = "#0d0d0d"
PANEL = "#1c1c1c"
PANEL2 = "#141414"
FG = "#f0f0f0"
SUBTLE = "#8a8a8a"
ACCENT = "#3b82f6"
ACCENT2 = "#10b981"
FONT = ("Malgun Gothic", 10)
FONT_BOLD = ("Malgun Gothic", 11, "bold")
FONT_TITLE = ("Malgun Gothic", 15, "bold")
FONT_MONO = ("Consolas", 10)


class App:
    def __init__(self, root):
        self.root = root
        self.is_shorts = True
        self.has_output = False

        root.title("YT Meta - Windows")
        root.configure(bg=BG)
        root.geometry("760x940")
        root.minsize(640, 760)

        outer = tk.Frame(root, bg=BG)
        outer.pack(fill="both", expand=True, padx=16, pady=12)

        # ---- header ----
        header = tk.Frame(outer, bg=BG)
        header.pack(fill="x", pady=(0, 8))
        tk.Label(header, text="YT Meta", bg=BG, fg=FG, font=FONT_TITLE).pack(side="left")

        self.mode_var = tk.IntVar(value=1)
        mode_box = tk.Frame(header, bg=BG)
        mode_box.pack(side="right")
        self._mode_btn(mode_box, "Shorts", 1)
        self._mode_btn(mode_box, "롱폼", 0)

        self.status = tk.Label(outer, text="", bg=BG, fg=SUBTLE, font=FONT, anchor="w")
        self.status.pack(fill="x", pady=(0, 8))

        # ---- inputs ----
        self.kw_entry = self._labeled_entry(outer, "키워드 (입력한 단어는 유사어로 자동 변환됩니다)")
        self.song_entry = self._labeled_entry(outer, "노래 제목 (선택)")
        self.lyrics_text = self._labeled_text(outer, "가사 (선택)", rows=4)

        # timestamp row (long-form only)
        self.ts_row = tk.Frame(outer, bg=BG)
        self.ts_row.pack(fill="x", pady=(2, 6))
        tk.Label(self.ts_row, text="영상 길이", bg=BG, fg=SUBTLE, font=FONT).pack(side="left", padx=(0, 8))
        self.hours_entry = self._small_entry(self.ts_row, "0")
        tk.Label(self.ts_row, text="시간", bg=BG, fg=FG, font=FONT).pack(side="left", padx=(4, 12))
        self.minutes_entry = self._small_entry(self.ts_row, "3")
        tk.Label(self.ts_row, text="분", bg=BG, fg=FG, font=FONT).pack(side="left", padx=(4, 0))

        # ---- action buttons ----
        actions = tk.Frame(outer, bg=BG)
        actions.pack(fill="x", pady=(6, 10))
        tk.Button(actions, text="생성", command=self.generate, bg=ACCENT, fg="white",
                  font=FONT_BOLD, relief="flat", activebackground="#2563eb",
                  activeforeground="white", cursor="hand2", padx=18, pady=8).pack(side="left")
        tk.Button(actions, text="재생성", command=self.generate, bg=PANEL, fg=FG,
                  font=FONT_BOLD, relief="flat", activebackground="#2a2a2a",
                  activeforeground="white", cursor="hand2", padx=18, pady=8).pack(side="left", padx=(10, 0))

        # ---- outputs ----
        self.title_out = self._output_block(outer, "제목", rows=2)
        self.desc_out = self._output_block(outer, "설명", rows=11)
        self.tags_out = self._output_block(outer, "태그", rows=3)

        self._apply_mode()

    # ---- widget factories ----
    def _mode_btn(self, parent, text, value):
        rb = tk.Radiobutton(
            parent, text=text, variable=self.mode_var, value=value,
            command=self._on_mode_change, indicatoron=False, width=7,
            bg=PANEL, fg=FG, selectcolor=ACCENT, font=FONT_BOLD,
            relief="flat", borderwidth=0, cursor="hand2",
            activebackground="#2a2a2a", activeforeground="white",
            highlightthickness=0, padx=6, pady=6,
        )
        rb.pack(side="left", padx=(6, 0))
        return rb

    def _labeled_entry(self, parent, label):
        tk.Label(parent, text=label, bg=BG, fg=SUBTLE, font=FONT, anchor="w").pack(fill="x", pady=(4, 2))
        e = tk.Entry(parent, bg=PANEL, fg=FG, font=FONT, relief="flat",
                     insertbackground=FG, highlightthickness=1,
                     highlightbackground="#2a2a2a", highlightcolor=ACCENT)
        e.pack(fill="x", ipady=6)
        return e

    def _labeled_text(self, parent, label, rows):
        tk.Label(parent, text=label, bg=BG, fg=SUBTLE, font=FONT, anchor="w").pack(fill="x", pady=(6, 2))
        frame = tk.Frame(parent, bg=PANEL)
        frame.pack(fill="x")
        t = tk.Text(frame, height=rows, bg=PANEL, fg=FG, font=FONT, relief="flat",
                    insertbackground=FG, wrap="word", highlightthickness=1,
                    highlightbackground="#2a2a2a", highlightcolor=ACCENT, padx=6, pady=6)
        sb = tk.Scrollbar(frame, command=t.yview)
        t.configure(yscrollcommand=sb.set)
        t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return t

    def _small_entry(self, parent, default):
        e = tk.Entry(parent, bg=PANEL, fg=FG, font=FONT, relief="flat", width=5,
                     justify="center", insertbackground=FG, highlightthickness=1,
                     highlightbackground="#2a2a2a", highlightcolor=ACCENT)
        e.insert(0, default)
        e.pack(side="left", ipady=4)
        return e

    def _output_block(self, parent, label, rows):
        head = tk.Frame(parent, bg=BG)
        head.pack(fill="x", pady=(10, 2))
        tk.Label(head, text=label, bg=BG, fg=FG, font=FONT_BOLD).pack(side="left")
        frame = tk.Frame(parent, bg=PANEL2)
        frame.pack(fill="both", expand=(rows > 5))
        t = tk.Text(frame, height=rows, bg=PANEL2, fg=FG, font=FONT_MONO, relief="flat",
                    insertbackground=FG, wrap="word", highlightthickness=1,
                    highlightbackground="#262626", highlightcolor=ACCENT, padx=8, pady=8)
        sb = tk.Scrollbar(frame, command=t.yview)
        t.configure(yscrollcommand=sb.set)
        t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        tk.Button(head, text="복사", command=lambda: self._copy(label, t), bg=PANEL, fg=FG,
                  font=FONT, relief="flat", activebackground="#2a2a2a", activeforeground="white",
                  cursor="hand2", padx=14, pady=3).pack(side="right")
        return t

    # ---- behavior ----
    def _on_mode_change(self):
        self.is_shorts = self.mode_var.get() == 1
        self._apply_mode()
        if self.has_output:
            self.generate()

    def _apply_mode(self):
        state = "disabled" if self.is_shorts else "normal"
        self.hours_entry.configure(state=state)
        self.minutes_entry.configure(state=state)
        if self.is_shorts:
            self.status.configure(text="Shorts 모드 · 제목 설명 태그 생성")
        else:
            self.status.configure(text="롱폼 모드 · 영상 길이를 넣으면 타임스탬프가 맞춰집니다")

    def _int_of(self, entry):
        try:
            return int(entry.get().strip())
        except (ValueError, AttributeError):
            return 0

    def generate(self):
        kw = self.kw_entry.get().strip()
        song = self.song_entry.get().strip()
        lyr = self.lyrics_text.get("1.0", "end-1c")
        if not kw and not song and not lyr.strip():
            messagebox.showinfo("YT Meta", "키워드나 노래 제목을 입력하세요")
            return
        try:
            inp = metagen.MetaInput(
                keywords=kw,
                song_title=song,
                lyrics=lyr,
                hours=self._int_of(self.hours_entry),
                minutes=self._int_of(self.minutes_entry),
                is_shorts=self.is_shorts,
            )
            res = metagen.generate(inp)
        except Exception as exc:  # never let the windowed app die silently
            messagebox.showerror("YT Meta", "생성 중 오류: %s" % exc)
            return

        self._set_text(self.title_out, res.title)
        self._set_text(self.desc_out, res.description)
        self._set_text(self.tags_out, res.tags)
        self.has_output = True

        mode = "Shorts" if self.is_shorts else "롱폼"
        if res.keywords_used:
            self.status.configure(text="%s 생성 완료 · 키워드 유사어: %s" % (mode, res.keywords_used))
        else:
            self.status.configure(text="%s 생성 완료 · 마음에 안 들면 재생성" % mode)

    def _set_text(self, widget, text):
        widget.delete("1.0", "end")
        widget.insert("1.0", text)

    def _copy(self, label, widget):
        text = widget.get("1.0", "end-1c")
        if not text.strip():
            messagebox.showinfo("YT Meta", "먼저 생성하세요")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()  # keep clipboard after the app event loop continues
        self.status.configure(text="%s 복사됨" % label)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
