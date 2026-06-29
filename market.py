import random
import os
from datetime import datetime

import matplotlib.pyplot as plt

from database import add_history, get_history

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHARTS_DIR = os.path.join(BASE_DIR, "charts")

os.makedirs(CHARTS_DIR, exist_ok=True)

cryptos = {
    "BTC": {"price": 1000.0, "volatility": 0.02},
    "ETH": {"price": 500.0, "volatility": 0.03},
    "DOGE": {"price": 10.0, "volatility": 0.08},
    "SOL": {"price": 200.0, "volatility": 0.04},
    "HYPE": {"price": 120.0, "volatility": 0.07},
    "TRX": {"price": 30.0, "volatility": 0.02},
    "XRP": {"price": 0.3, "volatility": 0.09},
    "USDC": {"price": 270.0, "volatility": 0.03},
    "BNB": {"price": 465.0, "volatility": 0.06},
}


async def update_market():

    for symbol, coin in cryptos.items():

        change = random.uniform(-coin["volatility"], coin["volatility"])
        coin["price"] *= (1 + change)
        coin["price"] = round(max(0.01, coin["price"]), 2)

        await add_history(
            symbol,
            coin["price"],
            datetime.utcnow().isoformat()
        )


async def create_chart(symbol):

    history = await get_history(symbol, 100)
    prices = [h[0] for h in history]

    if len(prices) < 2:
        return

    plt.figure(figsize=(8, 4))
    plt.plot(prices)
    plt.grid()
    plt.title(symbol)

    path = os.path.join(CHARTS_DIR, f"{symbol}.png")

    plt.savefig(path)
    plt.close()

    return cryptos