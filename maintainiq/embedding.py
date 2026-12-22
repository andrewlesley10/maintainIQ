from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from .config import HOME


class Encoder:
    """Mean-pooled MiniLM embeddings, unit length for cosine search."""

    def __init__(self, root: Path = HOME):
        options = ort.SessionOptions()
        options.intra_op_num_threads = 3
        self.session = ort.InferenceSession(
            str(root / "model.onnx"), options, providers=["CPUExecutionProvider"]
        )
        self.tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding()

    def encode(self, texts: list[str]) -> np.ndarray:
        result = []
        for start in range(0, len(texts), 24):
            batch = self.tokenizer.encode_batch(texts[start : start + 24])
            ids = np.array([row.ids for row in batch], dtype=np.int64)
            mask = np.array([row.attention_mask for row in batch], dtype=np.int64)
            inputs = dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids))
            states = self.session.run(
                None, {i.name: inputs[i.name] for i in self.session.get_inputs()}
            )[0]
            pooled = (states * mask[:, :, None]).sum(1)
            result.append(pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-9))
        return np.vstack(result).astype("float32")
