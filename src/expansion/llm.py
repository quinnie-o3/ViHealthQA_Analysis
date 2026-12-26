"""LLM back-ends for query expansion.

``QwenHF``: Qwen2.5-7B-Instruct with Hugging Face transformers, 4-bit NF4
(bitsandbytes) so that it fits a Colab T4 (16 GB). One ``generate`` call samples
``n`` answers for one chat (num_return_sequences = n), like the OpenAI ``n``
parameter used by the official CSQE code.

Sampling parameters always come from the caller (configs/rq1.yaml, section csqe) and are
passed explicitly, so Qwen's generation_config never applies silently. The defaults of
``generate`` are the paper setting (temperature 1.0, top_p 1.0, no top-k, no repetition
penalty). The project uses Qwen's recommended values instead (0.7 / 0.8 / 20 / 1.05,
approved 26/12/2026): with the paper setting Qwen often switched to Chinese.

Every back-end returns a ``Generation``; tests use a fake back-end with the same
interface, so the whole pipeline is testable without a GPU or a model download.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class Generation:
    texts: list[str]
    prompt_tokens: int | None = None
    completion_tokens: list[int] = field(default_factory=list)
    seconds: float = 0.0


class QwenHF:
    def __init__(self, model: str = "Qwen/Qwen2.5-7B-Instruct", revision: str | None = None,
                 quantization: str = "nf4", device: str = "cuda:0"):
        self.model_name, self.revision, self.quantization, self.device = model, revision, quantization, device
        self.load_seconds = None

    def load(self) -> "QwenHF":
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

        from src.retrieval.dense import resolve_revision

        self.revision = resolve_revision(self.model_name, self.revision)
        t0 = time.perf_counter()
        quant = None
        if self.quantization == "nf4":
            quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
                                       bnb_4bit_compute_dtype=torch.float16)  # T4 has no bfloat16
        elif self.quantization not in (None, "none"):
            raise ValueError(f"unknown quantization '{self.quantization}'")
        import transformers
        from packaging.version import Version

        # transformers >= 4.56 renamed torch_dtype to dtype (the old name is deprecated in 5.x)
        dtype_kw = "dtype" if Version(transformers.__version__) >= Version("4.56") else "torch_dtype"
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name, revision=self.revision)
        self.model = AutoModelForCausalLM.from_pretrained(self.model_name, revision=self.revision,
                                                          quantization_config=quant, device_map=self.device,
                                                          **{dtype_kw: torch.float16})
        self.model.eval()
        self.load_seconds = round(time.perf_counter() - t0, 1)
        return self

    def identity(self) -> dict:
        """What determines the generations (part of the cache key)."""
        return {"model": self.model_name, "revision": self.revision, "quantization": self.quantization}

    def generate(self, messages: list[dict], n: int, seed: int, temperature: float = 1.0, top_p: float = 1.0,
                 max_new_tokens: int = 1024, top_k: int = 0, repetition_penalty: float = 1.0) -> Generation:
        import torch

        text = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.tokenizer(text, return_tensors="pt").to(self.model.device)
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        if torch.cuda.is_available():
            torch.cuda.synchronize()
        t0 = time.perf_counter()
        with torch.no_grad():
            out = self.model.generate(**inputs, do_sample=True, temperature=temperature, top_p=top_p, top_k=top_k,
                                      repetition_penalty=repetition_penalty, max_new_tokens=max_new_tokens, num_return_sequences=n,
                                      pad_token_id=self.tokenizer.pad_token_id or self.tokenizer.eos_token_id)
        if torch.cuda.is_available():
            torch.cuda.synchronize()
        seconds = time.perf_counter() - t0
        n_in = inputs["input_ids"].shape[1]
        gen = out[:, n_in:]
        stop_ids = set(self.model.generation_config.eos_token_id if isinstance(self.model.generation_config.eos_token_id, list)
                       else [self.model.generation_config.eos_token_id])
        stop_ids.add(self.tokenizer.pad_token_id)
        lengths = []
        for row in gen.tolist():
            k = next((i for i, t in enumerate(row) if t in stop_ids), len(row))
            lengths.append(k)
        texts = [t.strip() for t in self.tokenizer.batch_decode(gen, skip_special_tokens=True)]
        return Generation(texts, int(n_in), lengths, round(seconds, 3))

    def describe(self) -> dict:
        info = {**self.identity(), "load_seconds": self.load_seconds}
        for pkg in ("transformers", "torch", "bitsandbytes", "accelerate"):
            try:
                info[f"{pkg}_version"] = __import__(pkg).__version__
            except Exception:  # noqa: BLE001
                pass
        try:
            import torch

            if torch.cuda.is_available():
                info["gpu"] = torch.cuda.get_device_name(0)
                info["max_memory_allocated_gb"] = round(torch.cuda.max_memory_allocated() / 2**30, 2)
        except Exception:  # noqa: BLE001
            pass
        return info
