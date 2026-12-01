import os, sys, time
import requests
import pandas as pd

TOKEN = os.environ["BOT_TOKEN"]
CHAT = os.environ["CHAT_ID"]
PAIRS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
TF = 60  # daqiqa


def klines(sym):
    try:
        r = requests.get(
            "https://api.bybit.com/v5/market/kline",
            params={"category": "spot", "symbol": sym,
                    "interval": str(TF), "limit": 200},
            timeout=20)
        rows = r.json()["result"]["list"]
    except Exception:
        r = requests.get(
            "https://www.okx.com/api/v5/market/candles",
            params={"instId": sym[:-4] + "-USDT",
                    "bar": "1H", "limit": 200},
            timeout=20)
        rows = r.json()["data"]
    df = pd.DataFrame(rows).iloc[:, :6]
    df.columns = ["t", "o", "h", "l", "c", "v"]
    df = df.astype(float).iloc[::-1].reset_index(drop=True)
    return df.iloc[:-1]  # yopilmagan oxirgi shamni olib tashlaymiz


def rsi(s, n=14):
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def check(sym):
    df = klines(sym)
    c = df["c"]
    e9 = c.ewm(span=9, adjust=False).mean()
    e21 = c.ewm(span=21, adjust=False).mean()
    r = rsi(c).iloc[-1]
    close_t = df["t"].iloc[-1] + TF * 60 * 1000
    if time.time() * 1000 - close_t > 30 * 60 * 1000:
        return None  # eski signal, takrorlamaymiz
    p = c.iloc[-1]
    up = e9.iloc[-2] <= e21.iloc[-2] and e9.iloc[-1] > e21.iloc[-1]
    down = e9.iloc[-2] >= e21.iloc[-2] and e9.iloc[-1] < e21.iloc[-1]
    if up and r < 65:
        side, sl, tp = "🟢 BUY", p * 0.985, p * 1.03
    elif down and r > 35:
        side, sl, tp = "🔴 SELL", p * 1.015, p * 0.97
    else:
        return None
    return (f"{side}: {sym} (1h)\n"
            f"Kirish: {p:,.2f}\n"
            f"Stop-loss: {sl:,.2f}\n"
            f"Take-profit: {tp:,.2f}\n"
            f"Indikator: EMA9/21 kesishishi, RSI {r:.0f}\n\n"
            f"⚠️ Moliyaviy maslahat emas. Risk o'zingizda.")


def send(text):
    requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data={"chat_id": CHAT, "text": text}, timeout=20)


if __name__ == "__main__":
    if "test" in sys.argv:
        send("✅ Bot ishlayapti")
    for s in PAIRS:
        try:
            m = check(s)
            if m:
                send(m)
        except Exception as e:
            print(s, "xato:", e)
