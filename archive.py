"""Write finished bilingual meeting records as UTF-8 text."""

from pathlib import Path
import tempfile

from meeting_session import Recording


NO_SPEAKER = "未提供"
NO_TRANSLATION = "〔翻译未生成〕"
DEFAULT_DIRECTORY = Path(__file__).resolve().parent / "transcripts"


def save_archive(recording: Recording) -> Path:
    if recording.ended is None or recording.pending:
        raise ValueError("录制尚未结束或仍有译文等待处理。")

    directory = recording.directory
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / recording.filename
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=directory,
                                         prefix=".teams-", suffix=".tmp", delete=False) as output:
            temporary = Path(output.name)
            output.write(f"开始 {recording.started.isoformat(timespec='seconds')}\n")
            output.write(f"结束 {recording.ended.isoformat(timespec='seconds')}\n")
            segment = None
            for row in recording.entries.values():
                if row.segment != segment:
                    segment = row.segment
                    output.write(f"\n第 {segment} 段\n\n")
                output.write(f"{row.speaker or NO_SPEAKER}\n{row.text}\n{row.translation or NO_TRANSLATION}\n\n")
        temporary.replace(target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return target
