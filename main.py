import discord
from discord.ext import commands, tasks
from discord import app_commands

import os
import matplotlib.pyplot as plt

from config import TOKEN
from market import cryptos, update_market
from database import *

# ---------------- PATH SETUP ---------------- #

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHARTS_DIR = os.path.join(BASE_DIR, "charts")

os.makedirs(CHARTS_DIR, exist_ok=True)

# ---------------- BOT ---------------- #

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

# ---------------- ON READY ---------------- #

@bot.event
async def on_ready():

    await create_tables()

    if not market_loop.is_running():
        market_loop.start()

    if not chart_loop.is_running():
        chart_loop.start()

    synced = await bot.tree.sync()

    print(f"{len(synced)} commandes synchronisées.")
    print(f"{bot.user} connecté !")

# ---------------- MARKET LOOP ---------------- #

@tasks.loop(seconds=0)
async def market_loop():
    await update_market()
    await update_market_message()

# ---------------- CHART LOOP ---------------- #

@tasks.loop(minutes=1)
async def chart_loop():
    for coin in cryptos.keys():
        await create_chart(coin)

# ---------------- COMMANDS ---------------- #

@bot.tree.command(name="start", description="Créer ton compte")
async def start(interaction: discord.Interaction):

    if await user_exists(interaction.user.id):
        await interaction.response.send_message("Tu possèdes déjà un compte.", ephemeral=True)
        return

    await create_user(interaction.user.id)
    await interaction.response.send_message("Compte créé. Tu reçois 10 000$.")


@bot.tree.command(name="balance", description="Voir ton argent")
async def balance(interaction: discord.Interaction):

    if not await user_exists(interaction.user.id):
        await interaction.response.send_message("Utilise /start", ephemeral=True)
        return

    cash = await get_cash(interaction.user.id)

    embed = discord.Embed(title="Balance", color=0x2ecc71)
    embed.add_field(name="Cash", value=f"${cash:,.2f}")

    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="market", description="Voir le marché")
async def market(interaction: discord.Interaction):

    embed = discord.Embed(title="📈 Crypto Market", color=0xf1c40f)

    for coin, data in cryptos.items():
        embed.add_field(name=coin, value=f"${data['price']:.2f}", inline=False)

    await interaction.response.send_message(embed=embed)

# ---------------- BUY ---------------- #

@bot.tree.command(name="buy", description="Acheter une crypto")
@app_commands.describe(coin="BTC / ETH / DOGE / SOL", dollars="Montant")
async def buy(interaction: discord.Interaction, coin: str, dollars: float):

    coin = coin.upper()

    if coin not in cryptos:
        await interaction.response.send_message("Crypto inconnue")
        return

    cash = await get_cash(interaction.user.id)

    if dollars <= 0 or dollars > cash:
        await interaction.response.send_message("Montant invalide")
        return

    price = cryptos[coin]["price"]
    amount = dollars / price

    owned = await get_coin_amount(interaction.user.id, coin)

    await set_coin_amount(interaction.user.id, coin, owned + amount)
    await set_cash(interaction.user.id, cash - dollars)

    await interaction.response.send_message(f"✅ Achat {amount:.4f} {coin}")

# ---------------- SELL ---------------- #

@bot.tree.command(name="sell", description="Vendre une crypto")
async def sell(interaction: discord.Interaction, coin: str, amount: float):

    coin = coin.upper()

    if coin not in cryptos:
        await interaction.response.send_message("Crypto inconnue")
        return

    owned = await get_coin_amount(interaction.user.id, coin)

    if amount <= 0 or amount > owned:
        await interaction.response.send_message("Erreur quantité")
        return

    price = cryptos[coin]["price"]
    gain = amount * price

    cash = await get_cash(interaction.user.id)

    await set_coin_amount(interaction.user.id, coin, owned - amount)
    await set_cash(interaction.user.id, cash + gain)

    await interaction.response.send_message(f"💰 Vente {amount:.4f} {coin}")

# ---------------- PORTFOLIO ---------------- #

@bot.tree.command(name="portfolio", description="Voir ton portefeuille")
async def portfolio(interaction: discord.Interaction):

    wallet = await get_portfolio(interaction.user.id)
    cash = await get_cash(interaction.user.id)

    embed = discord.Embed(title="💼 Portfolio")

    total = cash

    for coin, amount in wallet:
        value = amount * cryptos[coin]["price"]
        total += value

        embed.add_field(name=coin, value=f"{amount:.4f} ≈ ${value:.2f}")

    embed.add_field(name="Cash", value=f"${cash:.2f}")
    embed.set_footer(text=f"Total: ${total:.2f}")

    await interaction.response.send_message(embed=embed)

# ---------------- CHART ---------------- #

@bot.tree.command(name="chart", description="Graphique crypto")
async def chart(interaction: discord.Interaction, coin: str):

    coin = coin.upper()

    if coin not in cryptos:
        await interaction.response.send_message("Crypto inconnue")
        return

    history = await get_history(coin, 100)
    prices = [h[0] for h in history]

    if len(prices) < 2:
        await interaction.response.send_message("Pas assez de données")
        return

    plt.figure(figsize=(8,4))
    plt.plot(prices)
    plt.grid()
    plt.title(coin)

    path = os.path.join(CHARTS_DIR, f"{coin}.png")

    plt.savefig(path)
    plt.close()

    await interaction.response.send_message(file=discord.File(path))

# ---------------- MARKET LIVE ---------------- #

market_message = None
market_channel = None

@bot.tree.command(name="setupmarket", description="Créer market live")
async def setupmarket(interaction: discord.Interaction):

    global market_message, market_channel

    channel = discord.utils.get(interaction.guild.text_channels, name="market")

    if not channel:
        await interaction.response.send_message("Crée un salon #market")
        return

    msg = await channel.send("📈 Market loading...")

    market_channel = channel.id
    market_message = msg.id

    await interaction.response.send_message("Market configuré")


async def update_market_message():

    global market_message, market_channel

    if not market_message:
        return

    channel = bot.get_channel(market_channel)
    if not channel:
        return

    try:
        msg = await channel.fetch_message(market_message)
    except:
        return

    text = "📈 MARKET LIVE\n\n"

    for coin, data in cryptos.items():
        text += f"{coin}: ${data['price']:.2f}\n"

    await msg.edit(content=text)

# ---------------- RUN ---------------- #

bot.run(TOKEN)