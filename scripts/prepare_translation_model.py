"""Prepare the local M2M100 INT8 model from the upstream checkpoint or a verified archive."""

import argparse
from hashlib import file_digest
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
MODEL_ROOT = ROOT / ".local" / "models"
SOURCE = "facebook/m2m100_418M"
REVISION = "55c2e61bbf05dfb8d7abccdc3fae6fc8512fd636"
CHECKPOINT_SHA256 = "d907ea45e4e4b9db163382a6674f6218b3c59566fe06d77f4055c208b4e87ed1"
TOKENIZER_FILES = ("vocab.json", "sentencepiece.bpe.model", "tokenizer_config.json", "special_tokens_map.json")
CONVERTED_ARCHIVE_SHA256 = "b22f95d9cb3a68a8b28b9425121ba07571ea02e993cf5d088bf69048038e9fe9"
CONVERTED_FILES = ("model.bin", "config.json", "shared_vocabulary.json", "sentencepiece.bpe.model", "LICENSE")


def convert_checkpoint(source: Path, destination: Path) -> None:
    from ctranslate2.converters import TransformersConverter
    from huggingface_hub import snapshot_download

    print(f"Downloading {SOURCE} at {REVISION}", flush=True)
    snapshot_download(
        repo_id=SOURCE, revision=REVISION, token=False, local_dir=source,
        allow_patterns=("config.json", "generation_config.json", "pytorch_model.bin", *TOKENIZER_FILES),
    )
    with (source / "pytorch_model.bin").open("rb") as checkpoint:
        if file_digest(checkpoint, "sha256").hexdigest() != CHECKPOINT_SHA256:
            raise ValueError("The downloaded upstream checkpoint does not match the pinned SHA-256.")
    print("Converting checkpoint to CPU INT8", flush=True)
    converter = TransformersConverter(str(source), copy_files=list(TOKENIZER_FILES), trust_remote_code=False)
    converter.convert(str(destination), quantization="int8")


def import_converted_archive(archive: Path, source: Path, destination: Path) -> None:
    from huggingface_hub import hf_hub_download

    with archive.open("rb") as file:
        if file_digest(file, "sha256").hexdigest() != CONVERTED_ARCHIVE_SHA256:
            raise ValueError("The converted archive does not match the pinned SHA-256.")
    destination.mkdir()
    with ZipFile(archive) as bundle:
        for filename in CONVERTED_FILES:
            candidates = [item for item in bundle.infolist() if PurePosixPath(item.filename).name == filename]
            if len(candidates) != 1:
                raise ValueError(f"Expected exactly one {filename} in the model archive.")
            with bundle.open(candidates[0]) as input_file, (destination / filename).open("wb") as output_file:
                shutil.copyfileobj(input_file, output_file)

    for filename in TOKENIZER_FILES:
        if filename in CONVERTED_FILES:
            continue
        original = hf_hub_download(SOURCE, filename, revision=REVISION, token=False, local_dir=source)
        shutil.copyfile(original, destination / filename)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--converted-archive", type=Path, help="Import the pinned preconverted INT8 ZIP instead of converting the checkpoint.")
    args = parser.parse_args()
    os.environ.setdefault("HF_HOME", str(ROOT / ".local" / "hf"))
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
    with TemporaryDirectory(dir=MODEL_ROOT, prefix="prepare-") as temporary:
        converted = Path(temporary) / "converted"
        if args.converted_archive is None:
            convert_checkpoint(source, converted)
        else:
            import_converted_archive(args.converted_archive, source, converted)
        converted.rename(output)
    print(f"Local model prepared: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
