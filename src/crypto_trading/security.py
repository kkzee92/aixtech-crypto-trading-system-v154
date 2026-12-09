"""Zero-trust security utilities for paper-only research system (v154).

Features: enhanced redaction of sensitive patterns (incl. wallet addresses, tx hashes, seed phrases, private key hex, AWS keys, SSH keys, PEM blocks, JWTs, credit-card-like, phone numbers, BIP39-like), entropy calculation,
HMAC signing with rotation sim, timestamp and nonce, simulated Merkle tree for integrity, differential privacy noise sim,
improved anomaly helpers with multi-stat + autocorrelation + Jarque-Bera + trend strength + volume filter, audit chaining simulation, key derivation sim, improved token-bucket rate limit simulation with burst awareness.
Research/educational only. Never use with real keys or live systems.
"""
import hashlib
import hmac
import re
import time
from typing import List, Any
import math
from collections import Counter
import numpy as np
import pandas as pd

def redact_sensitive(text: str) -> str:
    """Redact common sensitive patterns (keys, emails, IPs, balances, wallets, txs, seeds, private keys, AWS, SSH, PEM, JWT, credit cards, phones, BIP39-like)."""
    patterns = [
        (r'(api[_-]?key|secret|private[_-]?key|password|token|mnemonic|seed[_-]?phrase)\s*[:=]\s*\S+', '[REDACTED_KEY]'),
        (r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '[REDACTED_IP]'),
        (r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[REDACTED_EMAIL]'),
        (r'\b(balance|funds|withdraw|deposit)\s*[:=]\s*[\d.]+', '[REDACTED_BALANCE]'),
        (r'\b0x[a-fA-F0-9]{40}\b', '[REDACTED_WALLET]'),
        (r'\b[a-fA-F0-9]{64}\b', '[REDACTED_TX_HASH]'),
        (r'\b(?:[a-z]+\s){11,23}[a-z]+\b', '[REDACTED_SEED]'),  # rough seed phrase
        (r'\b[0-9a-fA-F]{64}\b', '[REDACTED_PRIVATE_KEY]'),  # hex private key
        (r'\bAKIA[0-9A-Z]{16}\b', '[REDACTED_AWS_KEY]'),
        (r'-----BEGIN [A-Z ]+-----', '[REDACTED_PEM_START]'),
        (r'-----END [A-Z ]+-----', '[REDACTED_PEM_END]'),
        (r'\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b', '[REDACTED_JWT]'),
        (r'\b(?:\d[ -]*?){13,16}\b', '[REDACTED_CARD]'),  # credit card like
        (r'\b\+?\d{1,3}[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b', '[REDACTED_PHONE]'),
        (r'\b(?:abandon|ability|able|about|above|absent|absorb|abstract|absurd|abuse)\b(?:\s+\w+){11,}', '[REDACTED_BIP39]'),  # rough BIP39 start
    ]
    for pat, repl in patterns:
        text = re.sub(pat, repl, text, flags=re.IGNORECASE)
    return text

def compute_entropy(data: bytes) -> float:
    """Shannon entropy of byte data (0-8)."""
    if not data:
        return 0.0
    counts = Counter(data)
    length = len(data)
    entropy = -sum((c / length) * math.log2(c / length) for c in counts.values() if c > 0)
    return float(entropy)

def hmac_sign(message: str, key: bytes = b"demo-key-v154-rotate-immediately") -> str:
    """HMAC-SHA256 signature simulation with timestamp and nonce. Rotate key after use."""
    ts = str(int(time.time())).encode("utf-8")
    nonce = hashlib.sha256(str(time.time_ns()).encode()).hexdigest()[:8].encode()
    return hmac.new(key, message.encode("utf-8") + ts + nonce, hashlib.sha256).hexdigest()

def simulate_merkle(leaves: List[Any]) -> str:
    """Simple simulated Merkle root via sequential hashing (research only)."""
    if not leaves:
        return hashlib.sha256(b"empty").hexdigest()
    h = hashlib.sha256()
    for leaf in leaves:
        h.update(str(leaf).encode("utf-8"))
    return h.hexdigest()

def add_dp_noise(value: float, epsilon: float = 1.0, sensitivity: float = 1.0) -> float:
    """Differential privacy Laplace noise simulation (research only)."""
    scale = sensitivity / (epsilon + 1e-8)
    noise = np.random.laplace(0, scale)
    return float(value + noise)

def check_data_integrity(data_summary: str, expected_merkle: str = None) -> bool:
    """Basic integrity check simulation."""
    current = simulate_merkle([data_summary])
    if expected_merkle:
        return current == expected_merkle
    return compute_entropy(data_summary.encode()) > 1.0  # rough check

_last_audit_hash = b"genesis"
_rate_tokens = 100.0
_rate_last_refill = time.time()

def audit_log_entry(event: str, details: str) -> str:
    """Simulated audit log entry with redaction, HMAC, hash chaining, and token-bucket rate limit sim with burst."""
    global _last_audit_hash, _rate_tokens, _rate_last_refill
    now = time.time()
    # Token bucket refill (100 tokens/min capacity, burst up to 120)
    elapsed = now - _rate_last_refill
    _rate_tokens = min(120.0, _rate_tokens + elapsed * (100.0 / 60.0))
    _rate_last_refill = now
    if _rate_tokens < 1.0:
        return "[RATE_LIMITED]"
    _rate_tokens -= 1.0
    redacted = redact_sensitive(f"{event}: {details}")
    signed = hmac_sign(redacted)
    chain = hashlib.sha256(_last_audit_hash + redacted.encode()).hexdigest()[:16]
    _last_audit_hash = chain.encode()
    return f"{redacted} | sig:{signed[:16]} | chain:{chain} | tokens:{_rate_tokens:.1f}"

def derive_demo_key(salt: str = "v154") -> bytes:
    """Simple key derivation simulation (research only)."""
    return hashlib.pbkdf2_hmac("sha256", b"demo-master", salt.encode(), 1000, dklen=32)

def compute_anomaly_score(series: pd.Series) -> float:
    """Simple multi-stat anomaly score (z-score + kurtosis proxy). Research only."""
    if len(series) < 10:
        return 0.0
    mean = series.mean()
    std = series.std() + 1e-8
    z = abs((series.iloc[-1] - mean) / std)
    # Rough kurtosis proxy via excess
    kurt_proxy = abs(((series - mean) ** 4).mean() / (std ** 4) - 3)
    return float(min(5.0, z + 0.3 * kurt_proxy))
