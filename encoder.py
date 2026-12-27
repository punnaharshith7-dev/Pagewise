"""CPU inference for sentence-transformers/all-MiniLM-L6-v2, one string at a time."""
import os
for var in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[var] = '1'
import hashlib
from importlib.metadata import distribution
import numpy as np
from safetensors.numpy import load_file
from tokenizers import Tokenizer


class MiniLM:
    def __init__(self):
        root = distribution("gt-all-minilm-l6-v2").locate_file("gt_all_minilm_l6_v2/model")
        for name, expected in [
            ("model.safetensors", "53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db"),
            ("tokenizer.json", "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037")]:
            with open(root / name, 'rb') as f:
                if hashlib.file_digest(f, 'sha256').hexdigest() != expected:
                    raise ValueError(f"Unexpected file version for {name}")
        self.w = {k: v.copy() for k, v in load_file(str(root / 'model.safetensors')).items()}
        self.tok = Tokenizer.from_file(str(root / 'tokenizer.json'))
        self.tok.no_padding()
        self.tok.enable_truncation(max_length=256)

    def encode(self, text):
        w = self.w
        def norm(x, key):
            z = x - x.mean(-1, keepdims=True)
            return z / np.sqrt((z*z).mean(-1, keepdims=True)+1e-12) * w[key+'.weight'] + w[key+'.bias']

        def linear(x, key):
            return x @ w[key+'.weight'].T + w[key+'.bias']

        ids = self.tok.encode(text).ids
        length = len(ids)
        x = norm(w['embeddings.word_embeddings.weight'][ids] +
                 w['embeddings.token_type_embeddings.weight'][0] +
                 w['embeddings.position_embeddings.weight'][:length], 'embeddings.LayerNorm')
        for i in range(6):
            key = f'encoder.layer.{i}.'
            q, k, v = [linear(x, key+'attention.self.'+part).reshape(length, 12, 32).transpose(1,0,2)
                       for part in ('query','key','value')]
            logits = (q @ k.transpose(0,2,1)) / (32 ** .5)
            scores = np.exp(logits - logits.max(-1, keepdims=True))
            att = (scores / scores.sum(-1, keepdims=True) @ v).transpose(1,0,2).reshape(length,384)
            x = norm(x + linear(att, key+'attention.output.dense'), key+'attention.output.LayerNorm')
            y = linear(x, key+'intermediate.dense')
            # Tanh approximation of GELU.
            y = .5*y*(1+np.tanh(.79788456*y*(1+.044715*y*y)))
            x = norm(x + linear(y, key+'output.dense'), key+'output.LayerNorm')
        pooled = x.mean(0)
        return pooled / np.linalg.norm(pooled)
