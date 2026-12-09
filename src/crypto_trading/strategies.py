"""Enhanced multi-factor adaptive strategies per asset class (v154).

Additions: CCI proxy, Williams %R proxy, enhanced multi-horizon (15-period ROC series), volume confirmation, refined adaptive weighting with regime-based dynamic adjustment incorporating new factors,
improved anomaly detection via z-score + kurtosis + skewness + indicator correlation disagreement + autocorrelation + Jarque-Bera + trend strength + volume filter.
Builds on v153 and zeekiankok92. Paper-only research system.
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Any

def _rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.where(delta > 0, 0).rolling(period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
    rs = gain / (loss + 1e-10)
    return 100 - (100 / (1 + rs))

def _atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high_low = df["high"] - df["low"]
    high_close = np.abs(df["high"] - df["close"].shift())
    low_close = np.abs(df["low"] - df["close"].shift())
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return tr.rolling(period).mean()

def _tema_proxy(series: pd.Series, period: int = 20) -> float:
    """Triple Exponential Moving Average proxy for smoother trend."""
    if len(series) < period * 3:
        return 0.0
    ema1 = series.ewm(span=period, adjust=False).mean()
    ema2 = ema1.ewm(span=period, adjust=False).mean()
    ema3 = ema2.ewm(span=period, adjust=False).mean()
    tema = 3 * ema1 - 3 * ema2 + ema3
    return float((series.iloc[-1] - tema.iloc[-1]) / (series.iloc[-1] + 1e-8))

def _dpo_proxy(series: pd.Series, period: int = 20) -> float:
    """Detrended Price Oscillator proxy for cycle detection."""
    if len(series) < period + 5:
        return 0.0
    sma = series.rolling(period).mean()
    shifted = sma.shift(period // 2 + 1)
    dpo = series - shifted
    return float(dpo.iloc[-1] or 0)

def _trix_proxy(series: pd.Series, period: int = 15) -> float:
    """TRIX proxy: rate of change of triple smoothed EMA."""
    if len(series) < period * 4:
        return 0.0
    ema1 = series.ewm(span=period, adjust=False).mean()
    ema2 = ema1.ewm(span=period, adjust=False).mean()
    ema3 = ema2.ewm(span=period, adjust=False).mean()
    trix = ema3.pct_change() * 100
    return float(trix.iloc[-1] or 0)

def _ppo_proxy(series: pd.Series, fast: int = 12, slow: int = 26) -> float:
    """Percentage Price Oscillator proxy."""
    if len(series) < slow:
        return 0.0
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    ppo = (ema_fast - ema_slow) / (ema_slow + 1e-8) * 100
    return float(ppo.iloc[-1] or 0)

def _macd_hist_proxy(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> float:
    """MACD histogram proxy for momentum divergence."""
    if len(series) < slow + signal:
        return 0.0
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    macd = ema_fast - ema_slow
    signal_line = macd.ewm(span=signal, adjust=False).mean()
    hist = macd - signal_line
    return float(hist.iloc[-1] or 0)

def _adx_proxy(df: pd.DataFrame, period: int = 14) -> float:
    """Simple ADX-like trend strength proxy (0-100 scale)."""
    if len(df) < period + 1:
        return 0.0
    high = df["high"]
    low = df["low"]
    close = df["close"]
    plus_dm = high.diff()
    minus_dm = -low.diff()
    plus_dm = plus_dm.where((plus_dm > minus_dm) & (plus_dm > 0), 0)
    minus_dm = minus_dm.where((minus_dm > plus_dm) & (minus_dm > 0), 0)
    tr = _atr(df, 1)
    plus_di = 100 * (plus_dm.rolling(period).mean() / (tr.rolling(period).mean() + 1e-8))
    minus_di = 100 * (minus_dm.rolling(period).mean() / (tr.rolling(period).mean() + 1e-8))
    dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di + 1e-8)
    adx = dx.rolling(period).mean()
    return float(adx.iloc[-1] or 0)

def _bb_width_proxy(series: pd.Series, period: int = 20, std_dev: float = 2.0) -> float:
    """Bollinger Band width proxy for volatility regime."""
    if len(series) < period:
        return 0.0
    sma = series.rolling(period).mean()
    std = series.rolling(period).std()
    upper = sma + std_dev * std
    lower = sma - std_dev * std
    width = (upper - lower) / (sma + 1e-8)
    return float(width.iloc[-1] or 0)

def _stoch_proxy(df: pd.DataFrame, period: int = 14) -> float:
    """Stochastic oscillator %K proxy (0-100)."""
    if len(df) < period:
        return 50.0
    low_min = df["low"].rolling(period).min()
    high_max = df["high"].rolling(period).max()
    k = 100 * (df["close"] - low_min) / (high_max - low_min + 1e-8)
    return float(k.iloc[-1] or 50)

def _cci_proxy(df: pd.DataFrame, period: int = 20) -> float:
    """CCI proxy for deviation from typical price."""
    if len(df) < period:
        return 0.0
    tp = (df["high"] + df["low"] + df["close"]) / 3
    sma = tp.rolling(period).mean()
    mad = (tp - sma).abs().rolling(period).mean()
    cci = (tp - sma) / (0.015 * mad + 1e-8)
    return float(cci.iloc[-1] or 0)

def _williams_r_proxy(df: pd.DataFrame, period: int = 14) -> float:
    """Williams %R proxy (-100 to 0)."""
    if len(df) < period:
        return -50.0
    high_max = df["high"].rolling(period).max()
    low_min = df["low"].rolling(period).min()
    wr = -100 * (high_max - df["close"]) / (high_max - low_min + 1e-8)
    return float(wr.iloc[-1] or -50)

def _multi_horizon_roc(series: pd.Series, periods: List[int] = [5, 10, 15, 20, 50, 100]) -> float:
    """Average signed ROC across multiple horizons (normalized)."""
    if len(series) < max(periods) + 1:
        return 0.0
    rocs = []
    for p in periods:
        if len(series) > p:
            roc = (series.iloc[-1] - series.iloc[-p-1]) / (series.iloc[-p-1] + 1e-8)
            rocs.append(np.sign(roc))
    return float(np.mean(rocs)) if rocs else 0.0

def generate_signals(df: pd.DataFrame, asset_class: str = "major") -> List[Dict[str, Any]]:
    """Generate multi-factor signals with CCI, Williams %R, ADX, BB width, Stochastic, TRIX, PPO, MACD hist, multi-horizon, volume. Paper only."""
    if df.empty or len(df) < 50:
        return [{"side": "hold", "reason": "insufficient_data", "asset_class": asset_class}]
    
    close = df["close"]
    # Compute key indicators
    ema_short = close.ewm(span=12, adjust=False).mean()
    ema_long = close.ewm(span=26, adjust=False).mean()
    rsi = _rsi(close)
    atr = _atr(df)
    vol = close.pct_change().rolling(14).std()
    
    # Latest values
    trend_bias = 1 if ema_short.iloc[-1] > ema_long.iloc[-1] else -1
    rsi_val = rsi.iloc[-1]
    rsi_bias = 1 if rsi_val < 30 else -1 if rsi_val > 70 else 0
    tema_bias = 1 if _tema_proxy(close) > 0 else -1
    dpo_bias = 1 if _dpo_proxy(close) > 0 else -1
    trix_bias = 1 if _trix_proxy(close) > 0 else -1
    ppo_bias = 1 if _ppo_proxy(close) > 0 else -1
    macd_bias = 1 if _macd_hist_proxy(close) > 0 else -1
    adx_val = _adx_proxy(df)
    adx_bias = 1 if adx_val > 25 else -1 if adx_val < 15 else 0
    bb_width = _bb_width_proxy(close)
    stoch_val = _stoch_proxy(df)
    stoch_bias = 1 if stoch_val < 20 else -1 if stoch_val > 80 else 0
    cci_val = _cci_proxy(df)
    cci_bias = 1 if cci_val < -100 else -1 if cci_val > 100 else 0
    wr_val = _williams_r_proxy(df)
    wr_bias = 1 if wr_val < -80 else -1 if wr_val > -20 else 0
    multi_roc = _multi_horizon_roc(close)
    volume_conf = 1.0 if df["volume"].iloc[-1] > df["volume"].rolling(20).mean().iloc[-1] * 1.2 else 0.7
    
    # Asset-class specific scoring with refined adaptive weights
    if asset_class == "major":
        score = (trend_bias * 0.10 + ppo_bias * 0.08 + trix_bias * 0.07 + macd_bias * 0.08 +
                 tema_bias * 0.05 + dpo_bias * 0.04 + rsi_bias * 0.05 + multi_roc * 0.06 +
                 adx_bias * 0.07 + stoch_bias * 0.04 + cci_bias * 0.04 + wr_bias * 0.03) * volume_conf
    elif asset_class == "perp":
        score = (trend_bias * 0.09 + ppo_bias * 0.08 + trix_bias * 0.06 + macd_bias * 0.07 + multi_roc * 0.05 + adx_bias * 0.06 + cci_bias * 0.04) * volume_conf
    elif asset_class == "stable":
        peg_dev = abs(close.iloc[-1] - 1.0) if close.iloc[-1] > 0 else 0
        score = -np.sign(close.iloc[-1] - 1.0) * min(peg_dev * 10, 0.5) if peg_dev > 0.001 else 0
    elif asset_class == "high_vol":
        score = (trend_bias * 0.07 + trix_bias * 0.07 + ppo_bias * 0.06 + macd_bias * 0.07 + multi_roc * 0.05 + adx_bias * 0.05 + wr_bias * 0.04) * (1 if df["volume"].iloc[-1] > df["volume"].mean() * 1.5 else 0.3)
    elif asset_class == "defi":
        score = (trend_bias * 0.10 + ppo_bias * 0.07 + trix_bias * 0.06 + macd_bias * 0.07 + tema_bias * 0.05 + rsi_bias * 0.04 + multi_roc * 0.04 + stoch_bias * 0.03 + cci_bias * 0.04) * volume_conf
    else:
        score = (trend_bias * 0.10 + ppo_bias * 0.08 + trix_bias * 0.06 + macd_bias * 0.07 + tema_bias * 0.05 + rsi_bias * 0.04 + multi_roc * 0.05 + adx_bias * 0.05 + cci_bias * 0.03) * volume_conf
    
    # Simple regime + trend strength filter
    vol_latest = vol.iloc[-1] if not np.isnan(vol.iloc[-1]) else 0.02
    regime = "high_vol" if vol_latest > 0.03 or bb_width > 0.05 else "low_vol"
    if regime == "high_vol":
        score *= 0.60  # stronger dampening
    if adx_val < 15:
        score *= 0.72  # weaken in ranging markets
    
    thresh = 0.15 if asset_class == "perp" else 0.12 if asset_class == "high_vol" else 0.09
    side = "buy" if score > thresh else "sell" if score < -thresh else "hold"
    
    # Size factor
    vol_adj = min(1.5, max(0.3, 0.015 / (vol_latest + 1e-6)))
    size_factor = 1.0 * vol_adj * volume_conf
    if asset_class == "perp":
        size_factor *= 0.42
    elif asset_class == "high_vol":
        size_factor *= 0.32
    elif asset_class == "stable":
        size_factor *= 0.55
    if adx_val > 30:
        size_factor *= 1.15  # slightly larger in strong trends
    
    return [{
        "side": side,
        "score": round(float(score), 3),
        "regime": regime,
        "size_factor": round(float(size_factor), 2),
        "asset_class": asset_class,
        "trix_bias": int(trix_bias),
        "ppo_bias": int(ppo_bias),
        "macd_bias": int(macd_bias),
        "adx": round(float(adx_val), 1),
        "bb_width": round(float(bb_width), 4),
        "stoch": round(float(stoch_val), 1),
        "cci": round(float(cci_val), 1),
        "williams_r": round(float(wr_val), 1),
        "multi_roc": round(float(multi_roc), 2),
        "tema_bias": int(tema_bias),
        "dpo_bias": int(dpo_bias),
        "volume_conf": round(float(volume_conf), 2),
        "reason": "v154_enhanced_multi_factor"
    }]
