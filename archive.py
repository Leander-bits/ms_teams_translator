"""Write finished bilingual meeting records as UTF-8 text."""

from pathlib import Path
import tempfile

from meeting_session import Recording


NO_SPEAKER = "Speaker unavailable"
NO_TRANSLATION = "[Translation unavailable]"
DEFAULT_DIRECTORY = Path(__file__).resolve().parent / "transcripts"


def save_archive(recording: Recording) -> Path:
    if recording.ended is None or recording.pending:
        raise ValueError("Recording is still active or translations are pending.")

    directory = recording.directory
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / recording.filename
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=directory,
                                         prefix=".teams-", suffix=".tmp", delete=False) as output:
            temporary = Path(output.name)
            output.write(f"Start {recording.started.isoformat(timespec='seconds')}\n")
            output.write(f"End {recording.ended.isoformat(timespec='seconds')}\n")
            segment = None
            for row in recording.entries.values():
                if row.segment != segment:
                    segment = row.segment
                    output.write(f"\nSegment {segment}\n\n")
                output.write(f"{row.speaker or NO_SPEAKER}\n{row.text}\n{row.translation or NO_TRANSLATION}\n\n")
        temporary.replace(target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return target
