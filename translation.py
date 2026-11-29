"""Run M2M100 translation from local assets on a dedicated worker."""

from dataclasses import dataclass
import os
from pathlib import Path
from queue import Queue
from threading import Condition, Thread


MODEL_DIR = Path(__file__).resolve().parent / ".local" / "models" / "m2m100_418m-int8"
SOURCE_LANGUAGES = {"English": "en", "German": "de"}


class LocalTranslator:
    def __init__(self, model_dir: Path = MODEL_DIR):
        if not (model_dir / "model.bin").is_file():
            raise FileNotFoundError("The offline model is missing. Follow the model setup steps in docs/DEVELOPMENT.md.")
        import ctranslate2
        from transformers import M2M100Tokenizer

        self.model = ctranslate2.Translator(
            str(model_dir), device="cpu", compute_type="int8", intra_threads=min(4, os.cpu_count() or 1),
        )
        self.tokenizer = M2M100Tokenizer.from_pretrained(str(model_dir), local_files_only=True)

    def translate(self, text: str, source_language: str) -> str:
        if source_language not in SOURCE_LANGUAGES.values():
            raise ValueError(f"Unsupported source language: {source_language}")
        self.tokenizer.src_lang = source_language
        tokens = self.tokenizer.convert_ids_to_tokens(self.tokenizer.encode(text))
        target = self.tokenizer.lang_code_to_token["zh"]
        result = self.model.translate_batch([tokens], target_prefix=[[target]], beam_size=2)[0]
        hypothesis = result.hypotheses[0]
        translated = self.tokenizer.decode(
            self.tokenizer.convert_tokens_to_ids(hypothesis), skip_special_tokens=True,
        ).strip()
        if not translated:
            raise ValueError("The offline model returned an empty translation.")
        return translated


@dataclass(frozen=True)
class TranslationJob:
    recording_id: int
    row_id: int
    revision: int
    language: str
    text: str


@dataclass(frozen=True)
class TranslationResult:
    job: TranslationJob
    text: str = ""
    error: str = ""


@dataclass(frozen=True)
class ModelStatus:
    message: str
    error: bool = False


class TranslationWorker:
    def __init__(self, events: Queue, model_dir: Path = MODEL_DIR):
        self.events = events
        self.model_dir = model_dir
        self.condition = Condition()
        self.pending: dict[tuple[int, int], TranslationJob] = {}
        self.stopped = False
        self.thread = Thread(target=self.run, name="local-translation", daemon=True)
        self.thread.start()

    def submit(self, job: TranslationJob) -> None:
        with self.condition:
            self.pending[(job.recording_id, job.row_id)] = job
            self.condition.notify()

    def close(self) -> None:
        with self.condition:
            self.stopped = True
            self.condition.notify()

    def run(self) -> None:
        translator = None
        error = ""
        try:
            translator = LocalTranslator(self.model_dir)
        except (ImportError, OSError, RuntimeError, ValueError) as problem:
            error = str(problem)
            self.events.put(ModelStatus(f"Offline translation is unavailable. {error}", error=True))
        else:
            self.events.put(ModelStatus("Local model ready"))

        while True:
            with self.condition:
                self.condition.wait_for(lambda: self.stopped or bool(self.pending))
                if self.stopped:
                    return
                job = self.pending.pop(next(iter(self.pending)))
            if translator is None:
                self.events.put(TranslationResult(job, error=error))
                continue
            try:
                result = TranslationResult(job, text=translator.translate(job.text, job.language))
            except (OSError, RuntimeError, ValueError) as problem:
                result = TranslationResult(job, error=str(problem))
            self.events.put(result)
