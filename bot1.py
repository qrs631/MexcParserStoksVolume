import asyncio
import aiohttp
import time
from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor

TELEGRAM_TOKEN = "8510009439:AAE2DHasoFcuK5Q0jkD-g3zLxbV8yLCf5tU"
CHECK_INTERVAL = 15        # Интервал проверки (секунды)
COOLDOWN = 1800            # Кулдаун (30 минут в секундах)

bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher(bot)
WATCHING = False

SYMBOLS = [
    "LLYSTOCK_USDT","ASMLSTOCK_USDT","NFLXSTOCK_USDT","COSTSTOCK_USDT",
    "NOWSTOCK_USDT","APPSTOCK_USDT","METASTOCK_USDT","QQQSTOCK_USDT",
    "MASTOCK_USDT","MSFTSTOCK_USDT","TESLA_USDT","VSTOCK_USDT",
    "ADBESTOCK_USDT","AVGOSTOCK_USDT","UNHSTOCK_USDT","JPMSTOCK_USDT",
    "GOOGLSTOCK_USDT","GESTOCK_USDT","MCDSTOCK_USDT","MUSTOCK_USDT",
    "AAPLSTOCK_USDT","ACNSTOCK_USDT","RDDTSTOCK_USDT","AMZNSTOCK_USDT",
    "COINBASE_USDT","AMDSTOCK_USDT","ORCLSTOCK_USDT","NVIDIA_USDT",
    "PLTRSTOCK_USDT","QCOMSTOCK_USDT","FUTUSTOCK_USDT","MSTRSTOCK_USDT",
    "BABASTOCK_USDT","PEPSTOCK_USDT","ROBINHOOD_USDT","WMTSTOCK_USDT",
    "ARMSTOCK_USDT","MRVLSTOCK_USDT","UBERSTOCK_USDT","CRCLSTOCK_USDT",
    "CSCOSTOCK_USDT","NKESTOCK_USDT","FIGSTOCK_USDT","INTCSTOCK_USDT",
    "JDSTOCK_USDT"
]

# Уровни для порогов в USDT (от меньшего к большему)
LEVELS = [
    (1_000_000, "1кк"),
    (1_500_000, "1.5 кк"),
    (2_000_000, "2 кк"),
    (5_000_000, "5 кк"),
]

cooldown_until = {symbol: 0 for symbol in SYMBOLS}

@dp.message_handler(commands=["w"])
async def start_watch(message: types.Message):
    global WATCHING
    if not WATCHING:
        WATCHING = True
        await message.reply("Бот запущен Сэр.")
        asyncio.create_task(watch_loop(message.chat.id))
    else:
        await message.reply("Бот уже запущен.")

@dp.message_handler(commands=["s"])
async def stop_watch(message: types.Message):
    global WATCHING
    WATCHING = False
    await message.reply("Бот остановлен Сэр.")

async def fetch_turnover(session, symbol):
    """Запрашивает 24h оборот (USDT) для фьючерсного контракта."""
    url = f"https://contract.mexc.com/api/v1/contract/ticker?symbol={symbol}"
    try:
        async with session.get(url, timeout=10) as resp:
            data = await resp.json()
            if data.get("success"):
                # Ключевое исправление: используем поле amount24 для оборота в USDT
                turnover_usdt = float(data["data"].get("amount24", 0))
                return turnover_usdt
            else:
                print(f"API error for {symbol}: {data}")
                return 0
    except Exception as e:
        print(f"Request error for {symbol}: {e}")
        return 0

async def watch_loop(chat_id):
    global WATCHING
    async with aiohttp.ClientSession() as session:
        while WATCHING:
            now = time.time()
            for symbol in SYMBOLS:
                if now < cooldown_until[symbol]:
                    continue  # Монета в кулдауне

                turnover = await fetch_turnover(session, symbol)
                reached_levels = []

                for level_value, level_text in LEVELS:
                    if turnover >= level_value:
                        reached_levels.append(level_text)

                if reached_levels:
                    levels_text = "\n".join(reached_levels)
                    text = f"{symbol} обнаружен объём:\n{levels_text}\n(Текущий объём: {turnover:,.0f} USDT)"
                    await bot.send_message(chat_id, text)
                    cooldown_until[symbol] = now + COOLDOWN

            await asyncio.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    print("Бот запускается...")
    executor.start_polling(dp, skip_updates=True)