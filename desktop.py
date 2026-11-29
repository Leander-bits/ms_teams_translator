"""Windows desktop interface for the Teams bilingual caption recorder."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from queue import Empty, Queue
from threading import Event, Thread
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from archive import DEFAULT_DIRECTORY, NO_SPEAKER, NO_TRANSLATION, save_archive
from meeting_session import MeetingRecorder, RecordedCaption
from teams_captions import CaptionState, POLL_SECONDS, Snapshot, TeamsUia
from translation import MODEL_DIR, SOURCE_LANGUAGES, ModelStatus, TranslationResult, TranslationWorker


BACKGROUND = "#FFFFFF"
SIDEBAR = "#EFF3F8"
INK = "#162337"
MUTED = "#465A70"
ACCENT = "#1558AB"
TRANSLATION = "#19534D"
ERROR = "#A22F35"
FONT = "Microsoft YaHei UI"


@dataclass(frozen=True)
class CaptureNotice:
    text: str


def run_capture(events: Queue, requests: Queue, stop: Event) -> None:
    sys.coinit_flags = 0
    try:
        import comtypes
    except ImportError as error:
        events.put(CaptureNotice(f"无法启动 Teams 字幕采集：{error}"))
        return
    try:
        comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
    except (comtypes.COMError, OSError) as error:
        events.put(CaptureNotice(f"无法启动 Teams 字幕采集：{error}"))
        return

    reader = None
    try:
        reader = TeamsUia()
        while not stop.is_set():
            started = time.monotonic()
            try:
                window = requests.get_nowait()
            except Empty:
                pass
            else:
                try:
                    enabled = reader.enable_captions(window)
                except (reader.com_error, OSError) as error:
                    events.put(CaptureNotice(f"自动开启字幕失败，请在 Teams 手动开启。{error}"))
                else:
                    if not enabled:
                        events.put(CaptureNotice("自动开启字幕失败，请在 Teams 手动开启。"))
            events.put(reader.poll())
            stop.wait(max(0, POLL_SECONDS - (time.monotonic() - started)))
    except (comtypes.COMError, OSError) as error:
        events.put(CaptureNotice(f"无法读取 Teams 字幕：{error}"))
    finally:
        del reader
        comtypes.CoUninitialize()


class CaptionView:
    def __init__(self, frame: tk.Frame):
        self.count = tk.StringVar(value="0 条字幕")
        header = tk.Frame(frame, bg=BACKGROUND)
        header.pack(fill="x", padx=30, pady=(27, 12))
        tk.Label(header, text="会议字幕", font=(FONT, 20, "bold"), fg=INK, bg=BACKGROUND).pack(side="left")
        tk.Label(header, textvariable=self.count, font=(FONT, 10), fg=MUTED, bg=BACKGROUND).pack(side="right")

        self.text = ScrolledText(
            frame, wrap="word", borderwidth=0, relief="flat", highlightthickness=0,
            bg=BACKGROUND, fg=INK, padx=4, pady=6, font=(FONT, 11), cursor="xterm",
        )
        self.text.pack(fill="both", expand=True, padx=(26, 19), pady=(0, 18))
        self.text.tag_configure("speaker", foreground=MUTED, font=(FONT, 10, "bold"), spacing1=7, spacing3=4)
        self.text.tag_configure("original", foreground=INK, font=(FONT, 12), spacing3=4)
        self.text.tag_configure("translation", foreground=TRANSLATION, font=(FONT, 12), spacing3=4)
        self.text.tag_configure("hint", foreground=MUTED, font=(FONT, 11))
        self.rows: dict[int, int] = {}
        self.clear()

    def clear(self) -> None:
        self.rows.clear()
        self.count.set("0 条字幕")
        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", "等待 Teams 实时字幕。", "hint")
        self.text.config(state="disabled")

    def update(self, row: RecordedCaption) -> None:
        self.text.config(state="normal")
        at_bottom = self.text.yview()[1] >= 0.995
        if not self.rows:
            self.text.delete("1.0", "end")
        position = self.rows.get(row.row_id)
        if position is None:
            position = 1 + 4 * len(self.rows)
            self.rows[row.row_id] = position
        else:
            self.text.delete(f"{position}.0", f"{position + 4}.0")
        speaker = " ".join((row.speaker or NO_SPEAKER).splitlines())
        original = " ".join(row.text.splitlines())
        translation = " ".join((row.translation or (NO_TRANSLATION if row.error else "正在翻译…")).splitlines())
        self.text.insert(f"{position}.0", speaker + "\n", "speaker", original + "\n", "original",
                         translation + "\n\n", "translation")
        self.count.set(f"{len(self.rows)} 条字幕")
        self.text.config(state="disabled")
        if at_bottom:
            self.text.see("end")


class DesktopApp:
    def __init__(self, root: tk.Tk, *, capture=run_capture, model_dir: Path = MODEL_DIR):
        self.root = root
        self.recorder = MeetingRecorder()
        self.events = Queue()
        self.enable_requests = Queue()
        self.capture_stop = Event()
        self.failed: dict[int, str] = {}
        self.showing = 0
        self.closing = False
        self.translator = TranslationWorker(self.events, model_dir)
        self.language = tk.StringVar(value="英语")
        self.directory = tk.StringVar(value=str(DEFAULT_DIRECTORY))
        self.status = tk.StringVar(value="等待加入 Teams 会议")
        self.model_status = tk.StringVar(value="正在加载本地翻译模型…")
        self.capture_notice = tk.StringVar()
        self.archive_notice = tk.StringVar()
        self.build_window()
        self.root.protocol("WM_DELETE_WINDOW", self.request_close)
        Thread(target=capture, args=(self.events, self.enable_requests, self.capture_stop),
               name="teams-caption-capture", daemon=True).start()
        self.root.after(55, self.update)

    def build_window(self) -> None:
        self.root.title("Teams 字幕助手")
        self.root.geometry("1090x670")
        self.root.minsize(790, 510)
        self.root.configure(bg=BACKGROUND)
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Sidebar.TCombobox", padding=6, font=(FONT, 11))
        style.map("Sidebar.TCombobox", fieldbackground=[("readonly", BACKGROUND)], foreground=[("readonly", INK)])

        sidebar = tk.Frame(self.root, bg=SIDEBAR, width=268)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        body = tk.Frame(sidebar, bg=SIDEBAR)
        body.pack(fill="both", expand=True, padx=22, pady=(28, 17))

        tk.Label(body, text="录制设置", font=(FONT, 17, "bold"), fg=INK, bg=SIDEBAR).pack(anchor="w")
        tk.Label(body, text="字幕语言", font=(FONT, 10, "bold"), fg=INK, bg=SIDEBAR).pack(anchor="w", pady=(27, 7))
        self.language_picker = ttk.Combobox(body, values=tuple(SOURCE_LANGUAGES), textvariable=self.language,
                                            state="readonly", style="Sidebar.TCombobox", font=(FONT, 11))
        self.language_picker.pack(fill="x")
        tk.Label(body, text="保存目录", font=(FONT, 10, "bold"), fg=INK, bg=SIDEBAR).pack(anchor="w", pady=(24, 6))
        self.choice_button = tk.Button(body, text="选择文件夹…", command=self.choose_directory, anchor="w",
                                       bg=BACKGROUND, fg=INK, activebackground="#E3EAF5", font=(FONT, 10),
                                       relief="flat", padx=10, pady=6, cursor="hand2")
        self.choice_button.pack(fill="x")
        self.sidebar_note(body, self.directory, pady=(5, 15))

        self.record_button = tk.Button(body, text="开始录制", command=self.toggle_recording, bg=ACCENT, fg="white",
                                       activebackground="#124987", activeforeground="white", font=(FONT, 11, "bold"),
                                       relief="flat", padx=14, pady=10, cursor="hand2")
        self.record_button.pack(fill="x", pady=(8, 8))
        self.status_label = self.sidebar_note(body, self.status, bold=True)
        self.sidebar_note(body, self.capture_notice, pady=(5, 0))
        self.sidebar_note(body, self.archive_notice, pady=(6, 0))
        self.retry_button = tk.Button(body, text="重试保存", command=self.retry_saves, relief="flat", bg=BACKGROUND,
                                      fg=ACCENT, font=(FONT, 10), padx=5, pady=4, cursor="hand2")

        self.model_label = self.sidebar_note(body, self.model_status, side="bottom")
        main = tk.Frame(self.root, bg=BACKGROUND)
        main.pack(side="left", fill="both", expand=True)
        self.view = CaptionView(main)

    def sidebar_note(self, parent, value: tk.StringVar, *, bold=False, pady=0, side="top") -> tk.Label:
        label = tk.Label(parent, textvariable=value, bg=SIDEBAR, fg=MUTED, justify="left", anchor="w", wraplength=220,
                         font=(FONT, 9, "bold" if bold else "normal"))
        label.pack(side=side, fill="x", pady=pady)
        return label

    def choose_directory(self) -> None:
        current = Path(self.directory.get())
        initial = current if current.is_dir() else current.parent
        directory = filedialog.askdirectory(parent=self.root, title="选择字幕保存目录", initialdir=initial, mustexist=True)
        if directory:
            selected = Path(directory).resolve()
            self.directory.set(str(selected))
            if self.recorder.active:
                self.recorder.active.directory = selected

    def begin_view(self) -> None:
        self.showing = self.recorder.active.identity
        self.view.clear()
        self.archive_notice.set("")
        self.capture_notice.set("")

    def toggle_recording(self) -> None:
        now = datetime.now().astimezone()
        if self.recorder.active:
            empty = not self.recorder.active.entries
            self.recorder.stop(now, manual=True)
            if empty:
                self.archive_notice.set("本次录制没有字幕")
        elif self.recorder.start(Path(self.directory.get()), now, manual=True):
            self.begin_view()
        self.refresh_status()

    def receive_snapshot(self, snapshot: Snapshot) -> None:
        update = self.recorder.observe(snapshot, Path(self.directory.get()), SOURCE_LANGUAGES[self.language.get()],
                                       datetime.now().astimezone(), time.monotonic())
        if update.started:
            self.begin_view()
            self.root.deiconify()
            self.root.lift()
        if snapshot.state is CaptionState.ON:
            self.capture_notice.set("")
        elif snapshot.state is CaptionState.UNKNOWN and snapshot.detail.startswith("Restore the Teams"):
            self.capture_notice.set("请还原 Teams 会议窗口以继续读取字幕。")
        if update.enable_window:
            self.enable_requests.put(update.enable_window)
        for row in update.rows:
            self.view.update(row)
        for job in update.jobs:
            self.translator.submit(job)

    def update(self) -> None:
        for _ in range(100):
            try:
                event = self.events.get_nowait()
            except Empty:
                break
            if isinstance(event, Snapshot):
                if not self.closing:
                    self.receive_snapshot(event)
            elif isinstance(event, TranslationResult):
                row = self.recorder.apply_translation(event)
                if row is not None and self.showing == event.job.recording_id:
                    self.view.update(row)
                if event.error:
                    self.model_label.configure(fg=ERROR)
                    self.model_status.set(f"翻译失败：{event.error}")
            elif isinstance(event, ModelStatus):
                self.model_label.configure(fg=ERROR if event.error else MUTED)
                self.model_status.set(event.message)
            elif isinstance(event, CaptureNotice):
                self.capture_notice.set(event.text)

        self.flush_archives()
        self.refresh_status()
        if self.closing and not self.recorder.finished:
            self.translator.close()
            self.root.destroy()
        else:
            self.root.after(55, self.update)

    def flush_archives(self) -> None:
        for identity, recording in list(self.recorder.finished.items()):
            if recording.pending or identity in self.failed:
                continue
            try:
                path = save_archive(recording)
            except (OSError, ValueError) as error:
                self.failed[identity] = str(error)
                self.archive_notice.set(f"保存失败。可更换目录并重试。\n{error}")
            else:
                del self.recorder.finished[identity]
                self.archive_notice.set(f"已保存\n{path.name}")
        if self.failed and not self.retry_button.winfo_manager():
            self.retry_button.pack(anchor="w", pady=(6, 0))
        elif not self.failed and self.retry_button.winfo_manager():
            self.retry_button.pack_forget()

    def retry_saves(self) -> None:
        for identity in self.failed:
            self.recorder.finished[identity].directory = Path(self.directory.get())
        self.failed.clear()
        self.flush_archives()

    def refresh_status(self) -> None:
        active = self.recorder.active
        self.record_button.configure(text="停止录制" if active else "开始录制",
                                     state="disabled" if self.closing else "normal")
        if active and self.recorder.last_state is CaptionState.ON:
            text, color = "● 正在录制", ERROR
        elif active and self.recorder.paused and self.recorder.last_state is CaptionState.OFF:
            text, color = "录制暂停 · 字幕已关闭", MUTED
        elif active and self.recorder.last_state is CaptionState.UNKNOWN:
            text, color = "录制暂停 · 等待 Teams", MUTED
        elif active:
            text, color = "等待 Teams 实时字幕", MUTED
        elif self.failed:
            text, color = "保存失败", ERROR
        elif self.recorder.finished:
            text, color = "正在完成译文并保存…", MUTED
        elif self.recorder.suppressed:
            text, color = "已停止录制", MUTED
        else:
            text, color = "等待加入 Teams 会议", MUTED
        self.status.set(text)
        self.status_label.configure(fg=color)

    def request_close(self) -> None:
        if self.closing and self.failed:
            if messagebox.askyesno("尚有字幕未保存", "退出会丢失保存失败的字幕。确定退出吗？", parent=self.root):
                self.translator.close()
                self.root.destroy()
            return
        self.closing = True
        self.capture_stop.set()
        self.recorder.stop(datetime.now().astimezone())
        self.refresh_status()


def launch_desktop() -> None:
    root = tk.Tk()
    DesktopApp(root)
    root.mainloop()
