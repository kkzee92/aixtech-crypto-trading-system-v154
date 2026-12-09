# Security Policy (v154)

This is a paper-only research system. No live trading, no real funds, no private keys, no withdrawal permissions.

## Reporting
Report issues via GitHub Issues. Do not include secrets, keys, or sensitive data.

## Key Practices
- Rotate any demo HMAC keys immediately after use (see security.py).
- Never commit secrets, API keys, or private data.
- Use synthetic data by default; real data requires explicit opt-in and additional safeguards.
- Strengthened zero-trust with additional redaction patterns (PII, keys, balances, IPs, emails, wallets, tx hashes, seed phrases, private key hex, AWS keys, SSH keys, PEM blocks, JWTs, credit-card-like patterns, phone numbers, BIP39-like phrases), entropy-based anomaly detection, multi-stat (mean, std, kurtosis, skewness, autocorrelation, Jarque-Bera) + correlation + z-score + trend strength + volume anomaly detection, simulated Merkle tree audits for data integrity, HMAC with key rotation simulation, timestamp and nonce in dedicated module, differential privacy noise simulation, audit log hash chaining, and improved token-bucket style rate limiting simulation with burst awareness.
- AI-agent harness principles: CI gates, PDPA-like guards, disclosure trails for any AI-generated components.
- Differential privacy considerations in logging where applicable (research only).
- All signal generation and data handling routes through security utilities for redaction and integrity checks.
