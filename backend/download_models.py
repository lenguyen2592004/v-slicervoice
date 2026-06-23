"""Helper script to download optional model files.

Whisper tiny will be downloaded automatically by faster-whisper on first run.
This script focuses on downloading the Gemma GGUF model, which must be
obtained manually due to licensing / size.
"""

import os
from pathlib import Path
from urllib.request import urlretrieve

import config


def download_file(url: str, destination: Path) -> None:
    if destination.exists():
        print(f"File already exists: {destination}")
        return

    destination.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading\n  {url}\nto\n  {destination}")
    urlretrieve(url, destination)
    print("Download complete.")


def main() -> None:
    # Replace this URL with a valid direct download link to a Gemma-2B-IT GGUF
    # model, e.g. from Hugging Face.
    gemma_url = os.getenv(
        "GEMMA_DOWNLOAD_URL",
        "https://huggingface.co/TheBloke/gemma-2b-it-GGUF/resolve/main/gemma-2b-it.Q4_K_M.gguf",
    )

    llm_path = Path(config.LLM_MODEL_PATH)
    print("LLM will be saved to:", llm_path)
    download_file(gemma_url, llm_path)


if __name__ == "__main__":
    main()
