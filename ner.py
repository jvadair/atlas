# from fast_gliner import FastGLiNER2
#
# ner = FastGLiNER2.from_pretrained(
#     "lion-ai/gliner2-multi-v1-onnx"
# )
#

from pathlib import Path
import time

from huggingface_hub import snapshot_download
from fast_gliner import FastGLiNER2


MODEL_REPO = "lion-ai/gliner2-multi-v1-onnx"
MODEL_DIR = Path(__file__).resolve().parent / "models"

MODEL_FILE = MODEL_DIR / "model.onnx"
TOKENIZER_FILE = MODEL_DIR / "tokenizer.json"

MIN_MODEL_SIZE = 100_000_000


def model_exists() -> bool:
    """Return True if both required model files already exist."""
    return (
        MODEL_FILE.is_file()
        and MODEL_FILE.stat().st_size >= MIN_MODEL_SIZE
        and TOKENIZER_FILE.is_file()
    )


def find_huggingface_model() -> Path | None:
    """
    Find an already-downloaded Hugging Face snapshot.

    This does NOT download or update anything.
    """

    cache_dir = (
        Path.home()
        / ".cache"
        / "huggingface"
        / "hub"
        / "models--lion-ai--gliner2-multi-v1-onnx"
        / "snapshots"
    )

    if not cache_dir.is_dir():
        return None

    for snapshot in cache_dir.iterdir():
        if not snapshot.is_dir():
            continue

        model = snapshot / "model.onnx"
        tokenizer = snapshot / "tokenizer.json"

        if (
            model.is_file()
            and model.stat().st_size >= MIN_MODEL_SIZE
            and tokenizer.is_file()
        ):
            return snapshot

    return None


def download_model() -> Path:
    """Download the complete model with up to 3 attempts."""

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    last_error = None

    for attempt in range(1, 4):
        try:
            print(
                f"Downloading GLiNER model "
                f"(attempt {attempt}/3)..."
            )

            # Download the complete repository.
            snapshot = snapshot_download(
                repo_id=MODEL_REPO,
                allow_patterns=[
                    "model.onnx",
                    "tokenizer.json",
                ],
            )

            snapshot = Path(snapshot)

            downloaded_model = snapshot / "model.onnx"
            downloaded_tokenizer = snapshot / "tokenizer.json"

            if not downloaded_model.is_file():
                raise RuntimeError("model.onnx was not downloaded")

            if downloaded_model.stat().st_size < MIN_MODEL_SIZE:
                raise RuntimeError(
                    f"model.onnx is suspiciously small: "
                    f"{downloaded_model.stat().st_size:,} bytes"
                )

            if not downloaded_tokenizer.is_file():
                raise RuntimeError("tokenizer.json was not downloaded")

            print("Download complete.")

            # Copy files into the application directory.
            MODEL_DIR.mkdir(parents=True, exist_ok=True)

            import shutil

            shutil.copy2(downloaded_model, MODEL_FILE)
            shutil.copy2(downloaded_tokenizer, TOKENIZER_FILE)

            print(f"Model installed at: {MODEL_DIR}")

            return MODEL_DIR

        except Exception as exc:
            last_error = exc

            print(
                f"Download attempt {attempt}/3 failed: {exc}"
            )

            if attempt < 3:
                print("Retrying in 5 seconds...")
                time.sleep(5)

    raise RuntimeError(
        "Could not download GLiNER model after 3 attempts"
    ) from last_error


def get_model_dir() -> Path:
    """
    Find an existing model without updating it.

    Priority:
      1. Local application model
      2. Existing Hugging Face cache
      3. Download
    """

    # 1. Local copy.
    if model_exists():
        print(f"Using local GLiNER model: {MODEL_DIR}")
        return MODEL_DIR

    # 2. Existing Hugging Face cache.
    cached = find_huggingface_model()

    if cached is not None:
        print(f"Using existing GLiNER cache: {cached}")
        return cached

    # 3. Nothing exists, so download it.
    return download_model()


# Find an existing model or download it.
model_dir = get_model_dir()

# FastGLiNER2 expects the DIRECTORY containing:
#
#   model.onnx
#   tokenizer.json
#
# NOT the path to model.onnx itself.
ner = FastGLiNER2.from_pretrained(str(model_dir))