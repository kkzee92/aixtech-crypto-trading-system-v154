# AIxTech Crypto Trading System v154

> Enhanced paper-only automated cryptocurrency trading information system with advanced multi-factor adaptive strategies per asset class (incl. CCI proxy, Williams %R proxy, ADX/Bollinger/Stochastic proxies, enhanced multi-horizon 15-period ROC with adaptive weighting and volume confirmation, MACD histogram, TRIX/PPO, TEMA/DPO, and prior indicators), improved anomaly detection (multi-stat + kurtosis + skewness + autocorrelation + Jarque-Bera + indicator disagreement + trend strength + volume filter), and strengthened zero-trust cyber and data security architecture with expanded redaction, improved rate limiting simulation, audit chaining, and AI-agent harness principles.

**Disclaimer:** Research and educational purposes only. No live order execution, no withdrawal permissions, no financial advice. Cryptocurrency trading involves substantial risk of loss. This is a paper-only information and signal system.

## Overview
Builds on previous versions (v11–v153) and the AI coding-agent harness from [zeekiankok92/aixtech-agent-harness-demo](https://github.com/zeekiankok92/aixtech-agent-harness-demo). Features:

- Asset-class specific strategies: Majors (BTC/ETH), Large Alts, DeFi tokens, Stablecoins, High-Volatility alts, Perpetual Futures, with refined thresholds and dynamic adaptive weights
- Advanced multi-factor signals with CCI, Williams %R, ADX proxy, Bollinger width, Stochastic, MACD histogram proxy, enhanced TRIX/PPO for momentum confirmation, multi-period (up to 15) regime detection, and volume confirmation
- Adaptive sizing based on volatility targeting, regime, trend strength, anomalies, multi-horizon agreement, volume, and asset class
- Advanced risk gates with anomaly veto and multi-stat detection
- Zero-trust security enhancements including expanded redaction, entropy checks, simulated Merkle, HMAC rotation, DP noise, audit chaining, improved rate limiting simulation
- Synthetic data mode by default

## Quick Start
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=src python -m crypto_trading demo
```

## Security
See SECURITY.md and src/crypto_trading/security.py. Paper-only; no live keys or execution.

## Licence
MIT
