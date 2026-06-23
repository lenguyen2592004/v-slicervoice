"""Natural Language Understanding engine backed by llama-cpp-python."""

import json
import logging
import re
from pathlib import Path
from typing import Optional

import config

logger = logging.getLogger(__name__)


class NLUEngine:
    """Parses free-form Vietnamese commands into structured JSON commands."""

    # Prompt tuned for the small Gemma-2B-IT model.
    SYSTEM_PROMPT = (
        "Bạn là trợ lý AI điều khiển phần mềm ảnh y khoa. "
        "Nhiệm vụ của bạn là chuyển đổi câu lệnh tiếng Việt sau đây thành một đối tượng JSON có cấu trúc. "
        "Các thuộc tính bắt buộc: 'action' (chỉ nhận: 'zoom', 'slice', 'contrast'), 'value' (float hoặc int). "
        "Chỉ trả về chuỗi JSON duy nhất, không giải thích gì thêm.\n"
        "Ví dụ:\n"
        'Input: phóng to một phẩy năm lần -> Output: {"action": "zoom", "value": 1.5}\n'
        'Input: thu nhỏ một nửa -> Output: {"action": "zoom", "value": 0.5}\n'
        'Input: chuyển lát cắt thứ 50 -> Output: {"action": "slice", "value": 50}\n'
    )

    def __init__(
        self,
        model_path: Optional[str] = None,
        n_ctx: Optional[int] = None,
        n_threads: Optional[int] = None,
    ) -> None:
        self.model_path = model_path or config.LLM_MODEL_PATH
        self.n_ctx = n_ctx or config.LLM_N_CTX
        self.n_threads = n_threads or config.LLM_N_THREADS
        self._llm = None

        if Path(self.model_path).exists():
            logger.info("Loading local LLM from %s", self.model_path)
            self._load_llm()
        else:
            logger.warning(
                "LLM model not found at %s. NLU will rely on rule-based fallback.",
                self.model_path,
            )

    def _load_llm(self) -> None:
        # Lazy import so the app can still start when the model is missing.
        from llama_cpp import Llama

        self._llm = Llama(
            model_path=self.model_path,
            n_ctx=self.n_ctx,
            n_threads=self.n_threads,
            verbose=False,
        )

    def _build_prompt(self, text: str) -> str:
        # ChatML-ish format works reasonably well for Gemma-IT in our tests.
        return (
            f"<bos><im_start>system\n{self.SYSTEM_PROMPT}<im_end>\n"
            f"<im_start>user\nInput: {text}<im_end>\n"
            "<im_start>assistant\n"
        )

    def _extract_json(self, raw_text: str) -> Optional[dict]:
        """Try to find and parse a JSON object inside the LLM output."""
        # Look for the first `{...}` block.
        match = re.search(r"\{.*?\}", raw_text, re.DOTALL)
        if not match:
            return None

        candidate = match.group(0)
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            return None

    def _rule_based_fallback(self, text: str) -> dict:
        """Fast deterministic parser used when the LLM is unavailable or fails."""
        lowered = text.lower()

        # Zoom intent detection
        if any(word in lowered for word in ("phóng", "zoom", "to ra", "lớn")):
            value = self._extract_number(text) or 1.5
            return {"action": "zoom", "value": value}

        if any(word in lowered for word in ("thu nhỏ", "nhỏ lại", "co lại")):
            value = self._extract_number(text) or 0.5
            return {"action": "zoom", "value": value}

        # Slice intent detection
        if any(word in lowered for word in ("lát cắt", "slice", "chuyển đến", "đến lát")):
            value = int(self._extract_number(text) or 1)
            return {"action": "slice", "value": value}

        # Contrast / windowing intent detection
        if any(word in lowered for word in ("tương phản", "contrast", "sáng", "tối")):
            value = self._extract_number(text) or 1.0
            return {"action": "contrast", "value": value}

        return {"action": "unknown", "value": 1.0}

    # Basic Vietnamese word-to-number mapping for the rule-based fallback.
    _VIETNAMESE_NUMBERS = {
        "không": 0,
        "một": 1,
        "hai": 2,
        "ba": 3,
        "bốn": 4,
        "năm": 5,
        "sáu": 6,
        "bảy": 7,
        "tám": 8,
        "chín": 9,
        "mưới": 10,
    }

    @classmethod
    def _extract_number(cls, text: str) -> Optional[float]:
        """Extract the first plausible number from Vietnamese text.

        Supports both Arabic digits and a small set of Vietnamese number words.
        """
        # 1. Try Arabic digits first.
        normalized = text.replace(",", ".").replace(" phẩy ", ".")
        matches = re.findall(r"\d+(?:\.\d+)?", normalized)
        if matches:
            return float(matches[0])

        # 2. Handle common word-based fractions / decimals.
        lowered = text.lower()
        if "nửa" in lowered or "một nửa" in lowered:
            return 0.5
        if "một phẩy năm" in lowered:
            return 1.5

        # 3. Look for a single Vietnamese number word.
        for word, value in cls._VIETNAMESE_NUMBERS.items():
            if re.search(rf"\b{word}\b", lowered):
                return float(value)

        return None

    def parse_command(self, text: str) -> dict:
        """Parse text into a command dict. Always returns a valid dict."""
        if not text or not text.strip():
            return {"action": "unknown", "value": 1.0}

        if self._llm is None:
            logger.debug("LLM not loaded; using rule-based fallback.")
            return self._rule_based_fallback(text)

        prompt = self._build_prompt(text)
        try:
            response = self._llm(
                prompt,
                max_tokens=config.LLM_MAX_TOKENS,
                temperature=config.LLM_TEMPERATURE,
                stop=["<im_end>"],
            )
            output_text = response["choices"][0]["text"].strip()
            logger.debug("Raw LLM output: %s", output_text)

            parsed = self._extract_json(output_text)
            if parsed and "action" in parsed and "value" in parsed:
                return parsed
        except Exception as exc:  # pragma: no cover - LLM failures should be graceful
            logger.warning("LLM inference failed: %s", exc)

        logger.debug("LLM output malformed; using rule-based fallback.")
        return self._rule_based_fallback(text)
