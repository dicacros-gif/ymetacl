# -*- coding: utf-8 -*-
"""
YT Meta - macOS desktop edition (long-form only).

A Tkinter GUI over the local rule-based metadata engine (metagen.py). This build
only produces long-form metadata - there is no Shorts mode. Inputs: keyword +
song + lyrics + video length (hours:minutes). Output: Title / Description / Tags,
each copyable, with Generate / Regenerate.

The keywords you type are NEVER used verbatim - every keyword is swapped to a
similar word (see synonyms.py) before generation. The final line of the
description is the channel videos URL (metagen.CHANNEL_URL).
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
# macOS-native fonts (Apple SD Gothic Neo renders Korean; Menlo is the system mono)
FONT = ("Apple SD Gothic Neo", 13)
FONT_BOLD = ("Apple SD Gothic Neo", 13, "bold")
FONT_TITLE = ("Apple SD Gothic Neo", 18, "bold")
FONT_MONO = ("Menlo", 12)


class App:
    def __init__(self, root):
        self.root = root
        self.has_output = False

        root.title("YT Meta - 롱폼")
        root.configure(bg=BG)
        root.geometry("780x960")
        root.minsize(660, 780)

        outer = tk.Frame(root, bg=BG)
        outer.pack(fill="both", expand=True, padx=18, pady=14)

        # ---- header ----
        header = tk.Frame(outer, bg=BG)
        header.pack(fill="x", pady=(0, 6))
        tk.Label(header, text="YT Meta", bg=BG, fg=FG, font=FONT_TITLE).pack(side="left")
        tk.Label(header, text="롱폼 전용", bg=BG, fg=SUBTLE, font=FONT_BOLD).pack(side="right")

        self.status = tk.Label(
            outer, text="롱폼 모드 · 영상 길이를 넣으면 타임스탬프가 맞춰집니다",
            bg=BG, fg=SUBTLE, font=FONT, anchor="w",
        )
        self.status.pack(fill="x", pady=(0, 8))

        # ---- inputs ----
        self.kw_entry = self._labeled_entry(outer, "키워드 (입력한 단어는 유사어로 자동 변환됩니다)")
        self.song_entry = self._labeled_entry(outer, "노래 제목 (선택)")
        self.lyrics_text = self._labeled_text(outer, "가사 (선택)", rows=4)

        # video length (always shown - long form only)
        ts_row = tk.Frame(outer, bg=BG)
        ts_row.pack(fill="x", pady=(4, 6))
        tk.Label(ts_row, text="영상 길이", bg=BG, fg=SUBTLE, font=FONT).pack(side="left", padx=(0, 8))
        self.hours_entry = self._small_entry(ts_row, "0")
        tk.Label(ts_row, text="시간", bg=BG, fg=FG, font=FONT).pack(side="left", padx=(4, 12))
        self.minutes_entry = self._small_entry(ts_row, "3")
        tk.Label(ts_row, text="분", bg=BG, fg=FG, font=FONT).pack(side="left", padx=(4, 0))

        # ---- action buttons ----
        actions = tk.Frame(outer, bg=BG)
        actions.pack(fill="x", pady=(6, 8))
        tk.Button(actions, text="생성", command=self.generate, font=FONT_BOLD,
                  highlightbackground=BG, cursor="pointinghand").pack(side="left")
        tk.Button(actions, text="재생성", command=self.generate, font=FONT_BOLD,
                  highlightbackground=BG, cursor="pointinghand").pack(side="left", padx=(10, 0))

        # ---- outputs ----
        self.title_out = self._output_block(outer, "제목", rows=2)
        self.desc_out = self._output_block(outer, "설명", rows=12)
        self.tags_out = self._output_block(outer, "태그", rows=3)

    # ---- widget factories ----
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
        tk.Button(head, text="복사", command=lambda: self._copy(label, t),
                  font=FONT, highlightbackground=BG, cursor="pointinghand").pack(side="right")
        return t

    # ---- behavior ----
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
                is_shorts=False,  # long-form only
            )
            res = metagen.generate(inp)
        except Exception as exc:
            messagebox.showerror("YT Meta", "생성 중 오류: %s" % exc)
            return

        self._set_text(self.title_out, res.title)
        self._set_text(self.desc_out, res.description)
        self._set_text(self.tags_out, res.tags)
        self.has_output = True
        if res.keywords_used:
            self.status.configure(text="롱폼 생성 완료 · 키워드 유사어: %s" % res.keywords_used)
        else:
            self.status.configure(text="롱폼 생성 완료 · 마음에 안 들면 재생성")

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
        self.root.update()
        self.status.configure(text="%s 복사됨" % label)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
