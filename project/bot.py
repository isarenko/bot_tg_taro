import json
import random
import os

from pathlib import Path

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes
)

TOKEN = os.getenv("BOT_TOKEN")

BASE_DIR = Path(__file__).parent

# Загружаем колоду
with open(BASE_DIR / "data" / "cards.json", "r", encoding="utf-8") as file:
    cards = json.load(file)


# Главное меню
def main_menu():
    keyboard = [
        [InlineKeyboardButton("⚖️ Ответ «Да / Нет»", callback_data="yes_no")],
        [InlineKeyboardButton("☀️ Карта дня", callback_data="card_day")],
        [InlineKeyboardButton("🔮 События дня (3 карты)", callback_data="day_events")],
        [InlineKeyboardButton("❤️ Любовь", callback_data="love")],
    ]
    return InlineKeyboardMarkup(keyboard)


# Кнопка открытия карты
def open_button(callback_data):
    keyboard = [
        [InlineKeyboardButton("✨ Открыть", callback_data=callback_data)],
        [InlineKeyboardButton("⬅️ Главное меню", callback_data="back")]
    ]
    return InlineKeyboardMarkup(keyboard)


# Команда /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🔮 Добро пожаловать в Tarot Lenorman!\n\n"
        "Выбери гадание:",
        reply_markup=main_menu()
    )


# Показываем выбранное гадание
async def show_reading(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "yes_no":
        text = (
            "⚖️ ОТВЕТ «ДА / НЕТ»\n\n"
            "Сосредоточься на вопросе, на который хочешь получить ответ.\n\n"
            "Держи его в мыслях и нажми кнопку, когда будешь готов(а)."
        )
        keyboard = open_button("draw_yes_no")

    elif query.data == "card_day":
        text = (
            "☀️ КАРТА ДНЯ\n\n"
            "Настройся на предстоящий день.\n\n"
            "Открой карту, чтобы получить подсказку и узнать, "
            "на что стоит обратить внимание."
        )
        keyboard = open_button("draw_card_day")

    elif query.data == "day_events":
        text = (
            "🔮 СОБЫТИЯ ДНЯ\n\n"
            "Подумай о предстоящем дне.\n\n"
            "Три карты раскроют общую картину событий, "
            "возможные обстоятельства и итог дня."
        )
        keyboard = open_button("draw_day_events")

    elif query.data == "love":
        text = (
            "❤️ ЛЮБОВЬ\n\n"
            "Выбери категорию, которая относится к твоей ситуации:"
        )

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("💗 Я не в отношениях", callback_data="love_single")],
            [InlineKeyboardButton("💞 Я в отношениях", callback_data="love_relationship")],
            [InlineKeyboardButton("💔 Расставание / бывший партнёр", callback_data="love_separation")],
            [InlineKeyboardButton("⬅️ Главное меню", callback_data="back")]
        ])
    
    elif query.data in ("love_single", "love_relationship", "love_separation"):

        categories = {
            "love_single": ("single", "💗 Любовь для тех, кто не в отношениях"),
            "love_relationship": ("relationship", "💞 Любовь в отношениях"),
            "love_separation": ("separation", "💔 Любовь после расставания")
        }

        category, title = categories[query.data]

        text = (
            f"{title}\n\n"
            "Подумай о своей любовной ситуации и нажми кнопку, "
            "когда будешь готов(а)."
        )

        keyboard = open_button(f"draw_{category}")

    else:
        return

    await query.edit_message_text(text, reply_markup=keyboard)


# Выбираем случайную карту
def draw_cards(count):
    return random.sample(cards, count)


# Открываем одну карту
async def show_one_card(query, card, reading_type):
    image_path = BASE_DIR / "cards" / f"{card['id']:02}.jpg"

    if reading_type == "yes_no":
        interpretation = card["yes_no"]
        title = "⚖️ Ответ на твой вопрос"
    else:
        interpretation = card["card_of_the_day"]
        title = "☀️ Твоя карта дня"

    caption = (
        f"{title}\n\n"
        f"🃏 {card['name']}\n\n"
        f"{interpretation}"
    )

    with open(image_path, "rb") as photo:
        await query.message.reply_photo(
            photo=photo,
            caption=caption,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Главное меню", callback_data="back")]
            ])
        )

# Обрабатываем открытие карт
async def draw_reading(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "draw_yes_no":
        card = draw_cards(1)[0]
        await show_one_card(query, card, "yes_no")

    elif query.data == "draw_card_day":
        card = draw_cards(1)[0]
        await show_one_card(query, card, "card_day")

    # Любовный расклад
    elif query.data in ("draw_single", "draw_relationship", "draw_separation"):

        category = query.data.replace("draw_", "")
        card = draw_cards(1)[0]

        titles = {
            "single": "💗 Любовь для тех, кто не в отношениях",
            "relationship": "💞 Любовь в отношениях",
            "separation": "💔 Любовь после расставания"
        }

        interpretation = card["love"][category]
        title = titles[category]

        caption = (
            f"{title}\n\n"
            f"🃏 {card['name']}\n\n"
            f"{interpretation}"
        )

        image_path = BASE_DIR / "cards" / f"{card['id']:02}.jpg"

        with open(image_path, "rb") as photo:
            await query.message.reply_photo(
                photo=photo,
                caption=caption,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⬅️ Главное меню", callback_data="back")]
                ])
            )

    # События дня — три карты
    elif query.data == "draw_day_events":
        selected_cards = draw_cards(3)

        positions = [
            ("🎯 ТЕМА ДНЯ", "theme"),
            ("🔮 РАЗВИТИЕ СОБЫТИЙ", "development"),
            ("✨ ИТОГ ДНЯ", "outcome")
        ]

        await query.message.reply_text(
            "🔮 ТВОЙ РАСКЛАД НА ДЕНЬ\n\n"
            "Три карты расскажут о том, каким может быть предстоящий день."
        )

        for card, (position, field) in zip(selected_cards, positions):
            image_path = BASE_DIR / "cards" / f"{card['id']:02}.jpg"

            caption = (
                f"{position}\n\n"
                f"🃏 {card['name']}"
            )

            with open(image_path, "rb") as photo:
                await query.message.reply_photo(
                    photo=photo,
                    caption=caption
                )

            interpretation = card["day_events"][field]

            await query.message.reply_text(interpretation)

        await query.message.reply_text(
            "🔮 Это твой расклад на день. "
            "Воспринимай три карты как единую последовательность событий.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Главное меню", callback_data="back")]
            ])
        )

# Возврат в меню
async def back_to_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    await query.message.reply_text(
        "🔮 Tarot Lenorman\n\nВыбери гадание:",
        reply_markup=main_menu()
    )

def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))

    app.add_handler(CallbackQueryHandler(
        show_reading,
        pattern="^(yes_no|card_day|day_events|love|love_single|love_relationship|love_separation)$"
    ))

    app.add_handler(CallbackQueryHandler(
        draw_reading,
        pattern="^draw_"
    ))

    app.add_handler(CallbackQueryHandler(
        back_to_menu,
        pattern="^back$"
    ))

    print("Бот запущен!")
    app.run_polling()


if __name__ == "__main__":
    main()
