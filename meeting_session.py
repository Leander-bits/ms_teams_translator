"""Maintain recording boundaries and match each caption revision to its translation."""

from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from teams_captions import CaptionState, CaptionStream, Snapshot
from translation import TranslationJob, TranslationResult


MEETING_LOST_GRACE = 2.0


@dataclass(frozen=True)
class RecordedCaption:
    row_id: int
    segment: int
    language: str
    speaker: str
    text: str
    revision: int = 1
    translation: str | None = None
    error: str = ""


@dataclass
class Recording:
    identity: int
    directory: Path
    started: datetime
    filename: str
    ended: datetime | None = None
    entries: dict[int, RecordedCaption] = field(default_factory=dict)

    @property
    def pending(self) -> bool:
        return any(row.translation is None and not row.error for row in self.entries.values())


@dataclass
class CaptureUpdate:
    started: bool = False
    joined: bool = False
    enable_window: int = 0
    rows: list[RecordedCaption] = field(default_factory=list)
    jobs: list[TranslationJob] = field(default_factory=list)


class MeetingRecorder:
    def __init__(self):
        self.window = 0
        self.active: Recording | None = None
        self.finished: dict[int, Recording] = {}
        self.stream = CaptionStream()
        self.next_identity = 1
        self.segment = 1
        self.paused = False
        self.suppressed = False
        self.enable_decided = False
        self.missing_since: float | None = None
        self.last_state = CaptionState.WAITING

    def start(self, directory: Path, now: datetime, *, manual: bool = False) -> bool:
        if self.active is not None:
            return False
        if manual and self.last_state is CaptionState.OFF:
            self.enable_decided = False
        self.suppressed = False
        stamp = now.strftime("%Y%m%d-%H%M%S")
        self.active = Recording(self.next_identity, directory, now, f"teams-{stamp}-{uuid4().hex[:8]}.txt")
        self.next_identity += 1
        self.segment = 1
        self.paused = False
        return True

    def stop(self, now: datetime, *, manual: bool = False) -> None:
        if manual:
            self.suppressed = bool(self.window)
        if self.active is not None:
            self.active.ended = now
            if self.active.entries:
                self.finished[self.active.identity] = self.active
            self.active = None

    def observe(self, snapshot: Snapshot, directory: Path, language: str, now: datetime, elapsed: float) -> CaptureUpdate:
        update = CaptureUpdate()
        self.last_state = snapshot.state
        if not snapshot.window:
            if snapshot.state is CaptionState.WAITING and self.window:
                if self.missing_since is None:
                    self.missing_since = elapsed
                elif elapsed - self.missing_since >= MEETING_LOST_GRACE:
                    self.stop(now)
                    self.window = 0
                    self.suppressed = False
                    self.stream = CaptionStream()
            else:
                self.missing_since = None
            return update

        self.missing_since = None
        if self.window != snapshot.window:
            if self.window:
                self.stop(now)
            self.window = snapshot.window
            update.joined = True
            self.suppressed = False
            self.enable_decided = False
        if not self.active and not self.suppressed:
            update.started = self.start(directory, now)

        if self.active and snapshot.state is CaptionState.OFF:
            self.paused = bool(self.active.entries)
            if not self.enable_decided:
                update.enable_window = self.window
                self.enable_decided = True
        if snapshot.state is not CaptionState.ON:
            return update

        self.enable_decided = True
        for row_id, updated, caption in self.stream.accept(snapshot):
            if not self.active:
                continue
            prior = self.active.entries.get(row_id)
            if updated and prior is None:
                continue
            if prior is None and self.paused:
                self.segment += 1
                self.paused = False
            row = RecordedCaption(
                row_id, prior.segment if prior else self.segment, prior.language if prior else language,
                caption.speaker, caption.text, prior.revision + 1 if prior else 1,
            )
            self.active.entries[row_id] = row
            update.rows.append(row)
            update.jobs.append(TranslationJob(self.active.identity, row_id, row.revision, row.language, row.text))
        return update

    def apply_translation(self, result: TranslationResult) -> RecordedCaption | None:
        job = result.job
        recording = self.active if self.active and self.active.identity == job.recording_id else None
        recording = recording or self.finished.get(job.recording_id)
        if recording is None:
            return None
        row = recording.entries.get(job.row_id)
        if row is None or row.revision != job.revision:
            return None
        row = replace(row, translation=result.text if not result.error else None, error=result.error)
        recording.entries[row.row_id] = row
        return row
