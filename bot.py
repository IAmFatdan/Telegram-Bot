import asyncio
import os

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart, Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
)
from dotenv import load_dotenv

from sportybet_lookup import get_booking_selections

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

dp = Dispatcher(storage=MemoryStorage())


class Conversion(StatesGroup):
    waiting_for_source = State()
    waiting_for_code = State()
    waiting_for_destination = State()


def keyboard(*rows):
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=item) for item in row] for row in rows],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


source_keyboard = keyboard(("SportyBet",))
destination_keyboard = keyboard(
    ("Stake", "MSport"),
)


@dp.message(CommandStart())
async def start_handler(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "⚽ Welcome to Fatdan Bookie Code Converter!\n\n"
        "Use /convert to start a request.\n"
        "Use /help for instructions.\n"
        "Use /cancel to cancel at any time."
    )


@dp.message(Command("help"))
async def help_handler(message: Message):
    await message.answer(
        "How to use Fatdan Bookie Code Converter:\n\n"
        "1. Send /convert.\n"
        "2. Choose SportyBet as the source.\n"
        "3. Paste your booking code.\n"
        "4. Review the automatically retrieved selections.\n"
        "5. Choose Stake or MSport as the destination.\n\n"
        "Currently, automatic source lookup is implemented "
        "for SportyBet only. Destination code generation "
        "is not implemented yet."
    )


@dp.message(Command("cancel"))
async def cancel_handler(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Request cancelled.",
        reply_markup=ReplyKeyboardRemove(),
    )


@dp.message(Command("convert"))
async def convert_handler(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Conversion.waiting_for_source)

    await message.answer(
        "Which bookmaker issued your booking code?",
        reply_markup=source_keyboard,
    )


@dp.message(Conversion.waiting_for_source)
async def receive_source(message: Message, state: FSMContext):
    source = (message.text or "").strip()

    if source != "SportyBet":
        await message.answer(
            "Automatic lookup is currently available for SportyBet only. "
            "Please choose SportyBet or send /cancel."
        )
        return

    await state.update_data(source=source)
    await state.set_state(Conversion.waiting_for_code)

    await message.answer(
        "Please paste your SportyBet booking code.\n\n"
        "I'll try to retrieve the selections automatically.",
        reply_markup=ReplyKeyboardRemove(),
    )


@dp.message(Conversion.waiting_for_code)
async def receive_code(message: Message, state: FSMContext):
    code = (message.text or "").strip()

    if not code or code.startswith("/"):
        await message.answer("Please paste a booking code, or send /cancel.")
        return

    await message.answer("🔎 Looking up your booking code...")

    try:
        # Run the synchronous network lookup outside the event loop.
        selections = await asyncio.to_thread(get_booking_selections, code)
    except Exception as error:
        print(f"SportyBet lookup error: {type(error).__name__}: {error}")
        await message.answer(
            "I couldn't retrieve the selections for that code.\n\n"
            "Please check the code and try again. If the problem "
            "continues, the lookup service may be unavailable.\n"
            "You can retry with another code or send /cancel."
        )
        return

    await state.update_data(selections=selections)
    await state.set_state(Conversion.waiting_for_destination)

    lines = [f"✅ Retrieved {len(selections)} selection(s):\n"]

    for number, item in enumerate(selections, start=1):
        lines.append(
            f"{number}. {item.get('event', 'Event unavailable')}\n"
            f"   Market: {item.get('market', 'Unavailable')}\n"
            f"   Selection: {item.get('selection', 'Unavailable')}\n"
            f"   Original odds: {item.get('odds', 'Unavailable')}"
        )

    # Telegram messages have a length limit; send a long list in chunks.
    text = "\n\n".join(lines)
    chunks = []
    while len(text) > 3500:
        split_at = text.rfind("\n\n", 0, 3500)
        if split_at < 1:
            split_at = 3500
        chunks.append(text[:split_at])
        text = text[split_at:].lstrip()
    if text:
        chunks.append(text)

    for chunk in chunks:
        await message.answer(chunk)

    await message.answer(
        "Which bookmaker do you want to convert to?",
        reply_markup=destination_keyboard,
    )


@dp.message(Conversion.waiting_for_destination)
async def receive_destination(message: Message, state: FSMContext):
    destination = (message.text or "").strip()

    if destination not in ("Stake", "MSport"):
        await message.answer(
            "Please choose Stake or MSport using the buttons, " "or send /cancel."
        )
        return

    data = await state.get_data()
    selections = data.get("selections", [])

    await message.answer(
        "📋 Conversion request prepared!\n\n"
        f"Source: {data.get('source', 'SportyBet')}\n"
        f"Destination: {destination}\n"
        f"Selections retrieved: {len(selections)}\n\n"
        "Next step: match these selections against the "
        "destination bookmaker's available events and markets.\n\n"
        "⚠️ A destination booking code has not been generated "
        "or verified yet.",
        reply_markup=ReplyKeyboardRemove(),
    )

    await state.clear()


async def main():
    if not TOKEN or TOKEN == "paste_your_actual_token_here":
        raise ValueError("Check BOT_TOKEN in your .env file.")

    bot = Bot(token=TOKEN)

    try:
        print("Fatdan Bookie Code Converter is starting...")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
