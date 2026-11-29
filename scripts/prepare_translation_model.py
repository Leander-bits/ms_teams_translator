"""Download the pinned upstream M2M100 checkpoint and prepare a local INT8 model."""

from hashlib import file_digest
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
MODEL_ROOT = ROOT / ".local" / "models"
SOURCE = "facebook/m2m100_418M"
REVISION = "55c2e61bbf05dfb8d7abccdc3fae6fc8512fd636"
CHECKPOINT_SHA256 = "d907ea45e4e4b9db163382a6674f6218b3c59566fe06d77f4055c208b4e87ed1"
TOKENIZER_FILES = ("vocab.json", "sentencepiece.bpe.model", "tokenizer_config.json", "special_tokens_map.json")


def main() -> int:
    os.environ.setdefault("HF_HOME", str(ROOT / ".local" / "hf"))
    from ctranslate2.converters import TransformersConverter
    from huggingface_hub import snapshot_download

    MODEL_ROOT.mkdir(parents=True, exist_ok=True)
    output = MODEL_ROOT / "m2m100_418m-int8"
    if output.exists():
        expected = ("model.bin", "config.json", "shared_vocabulary.json", *TOKENIZER_FILES)
        if not all((output / name).is_file() for name in expected):
            print(f"Model directory exists but is incomplete: {output}", file=sys.stderr)
            return 1
        print(f"Local model already prepared: {output}")
        return 0

    source = MODEL_ROOT / "m2m100_418m-source"
    print(f"Downloading {SOURCE} at {REVISION}", flush=True)
    snapshot_download(
        repo_id=SOURCE, revision=REVISION, token=False, local_dir=source,
        allow_patterns=("config.json", "generation_config.json", "pytorch_model.bin", *TOKENIZER_FILES),
    )
    with (source / "pytorch_model.bin").open("rb") as checkpoint:
        if file_digest(checkpoint, "sha256").hexdigest() != CHECKPOINT_SHA256:
            raise ValueError("The downloaded upstream checkpoint does not match the pinned SHA-256.")
    print("Converting checkpoint to CPU INT8", flush=True)
    with TemporaryDirectory(dir=MODEL_ROOT, prefix="prepare-") as temporary:
        converted = Path(temporary) / "converted"
        converter = TransformersConverter(str(source), copy_files=list(TOKENIZER_FILES), trust_remote_code=False)
        converter.convert(str(converted), quantization="int8")
        converted.rename(output)
    print(f"Local model prepared: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
