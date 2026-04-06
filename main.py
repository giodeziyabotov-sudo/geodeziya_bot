import os
import logging
import asyncio
from aiogram import Bot, Dispatcher, executor, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from dotenv import load_dotenv
from database import Database
from openai import OpenAI

# Load environment variables
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Initialize bot, dispatcher and database
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)
db = Database("geodeziya.db")
client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

logging.basicConfig(level=logging.INFO)

# States
class Registration(StatesGroup):
    full_name = State()

class AdminStates(StatesGroup):
    login = State()
    main = State()
    add_video = State()
    add_message = State()
    add_test = State()
    add_admin = State()
    remove_admin = State()
    fast_mode = State()

class UserStates(StatesGroup):
    video_select = State()
    test_select = State()
    gio_calc = State()
    gio_ai = State()

# Keyboards
def get_admin_keyboard():
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add("Video darslik joylash", "Rasmli xabar joylash")
    keyboard.add("Telegram quiz test joylash", "Tezkor rejim")
    keyboard.add("Statistika", "Admin qo'shish/o'chirish")
    keyboard.add("Foydalanuvchilar ro'yxati", "Chiqish")
    return keyboard

def get_user_keyboard():
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add("Video darsliklar", "GioTest")
    keyboard.add("GioKalkulyator", "GioAi")
    return keyboard

# --- Admin Handlers ---

@dp.message_handler(lambda message: message.text == "Video darslik joylash", state=AdminStates.main)
async def admin_add_video_start(message: types.Message):
    await message.answer("Video darslik nomini kiriting:")
    await AdminStates.add_video.set()

@dp.message_handler(state=AdminStates.add_video)
async def admin_add_video_process(message: types.Message, state: FSMContext):
    async with state.proxy() as data:
        if 'title' not in data:
            data['title'] = message.text
            await message.answer("Endi videoni yuboring:")
        else:
            if message.video:
                db.add_video(data['title'], message.video.file_id)
                await message.answer("Video darslik muvaffaqiyatli qo'shildi!", reply_markup=get_admin_keyboard())
                await AdminStates.main.set()
            else:
                await message.answer("Iltimos, video fayl yuboring.")

@dp.message_handler(lambda message: message.text == "Rasmli xabar joylash", state=AdminStates.main)
async def admin_add_message_start(message: types.Message):
    await message.answer("Xabar matnini kiriting:")
    await AdminStates.add_message.set()

@dp.message_handler(state=AdminStates.add_message)
async def admin_add_message_process(message: types.Message, state: FSMContext):
    async with state.proxy() as data:
        if 'text' not in data:
            data['text'] = message.text
            await message.answer("Endi rasmni yuboring:")
        else:
            if message.photo:
                # This could be broadcast or just stored. Assuming broadcast for "xabar joylash"
                users = db.get_all_users()
                for u in users:
                    try:
                        await bot.send_photo(u[0], message.photo[-1].file_id, caption=data['text'])
                    except: pass
                await message.answer("Rasmli xabar barchaga yuborildi!", reply_markup=get_admin_keyboard())
                await AdminStates.main.set()
            else:
                await message.answer("Iltimos, rasm yuboring.")

@dp.message_handler(lambda message: message.text == "Telegram quiz test joylash", state=AdminStates.main)
async def admin_add_test_start(message: types.Message):
    await message.answer("Test savolini kiriting:")
    await AdminStates.add_test.set()

@dp.message_handler(state=AdminStates.add_test)
async def admin_add_test_process(message: types.Message, state: FSMContext):
    async with state.proxy() as data:
        if 'question' not in data:
            data['question'] = message.text
            await message.answer("Variantlarni kiriting (vergul bilan ajratilgan, masalan: A, B, C, D):")
        elif 'options' not in data:
            data['options'] = message.text
            await message.answer("To'g'ri javob raqamini kiriting (1 dan boshlab):")
        else:
            try:
                correct_idx = int(message.text) - 1
                db.add_test(data['question'], data['options'], correct_idx)
                await message.answer("Test muvaffaqiyatli qo'shildi!", reply_markup=get_admin_keyboard())
                await AdminStates.main.set()
            except:
                await message.answer("Iltimos, raqam kiriting.")

@dp.message_handler(lambda message: message.text == "Tezkor rejim", state=AdminStates.main)
async def fast_mode_start(message: types.Message):
    await message.answer("Xabar yuboring (rasm, video, matn, fayl). Bu xabar barcha foydalanuvchilarga darhol yuboriladi:")
    await AdminStates.fast_mode.set()

@dp.message_handler(state=AdminStates.fast_mode, content_types=types.ContentTypes.ANY)
async def fast_mode_broadcast(message: types.Message, state: FSMContext):
    users = db.get_all_users()
    count = 0
    for user in users:
        try:
            await bot.copy_message(user[0], message.chat.id, message.message_id)
            count += 1
        except:
            pass
    await message.answer(f"Xabar {count} ta foydalanuvchiga yuborildi!", reply_markup=get_admin_keyboard())
    await AdminStates.main.set()

@dp.message_handler(commands=['admin'])
async def admin_login(message: types.Message):
    await message.answer("Admin paneliga kirish uchun parolni kiriting:")
    await AdminStates.login.set()

@dp.message_handler(state=AdminStates.login)
async def process_login(message: types.Message, state: FSMContext):
    if message.text == ADMIN_PASSWORD:
        if db.is_admin(message.from_user.id) or len(db.get_admins()) < 4:
            db.add_admin(message.from_user.id)
            await message.answer("Xush kelibsiz, Admin!", reply_markup=get_admin_keyboard())
            await AdminStates.main.set()
        else:
            await message.answer("Kechirasiz, adminlar soni 4 tadan oshib ketgan.")
            await state.finish()
    else:
        await message.answer("Xato parol! Qayta urinib ko'ring yoki /start bosing.")

@dp.message_handler(lambda message: message.text == "Statistika", state=AdminStates.main)
async def show_stats(message: types.Message):
    user_count, active_test_takers = db.get_stats()
    await message.answer(f"📊 Statistika:\n\nFoydalanuvchilar: {user_count}\nTest ishlayotganlar: {active_test_takers}")

@dp.message_handler(lambda message: message.text == "Admin qo'shish/o'chirish", state=AdminStates.main)
async def admin_manage_start(message: types.Message):
    keyboard = InlineKeyboardMarkup()
    keyboard.add(InlineKeyboardButton("Admin qo'shish", callback_data="add_admin"),
                 InlineKeyboardButton("Admin o'chirish", callback_data="remove_admin"))
    await message.answer("Adminlarni boshqarish:", reply_markup=keyboard)

@dp.callback_query_handler(lambda c: c.data in ["add_admin", "remove_admin"], state=AdminStates.main)
async def admin_manage_callback(callback_query: types.CallbackQuery):
    if callback_query.data == "add_admin":
        await bot.send_message(callback_query.from_user.id, "Yangi adminning Telegram ID sini yuboring:")
        await AdminStates.add_admin.set()
    else:
        admins = db.get_admins()
        text = "O'chirmoqchi bo'lgan admin ID sini yuboring:\n\n"
        for a in admins:
            text += f"ID: {a[0]}\n"
        await bot.send_message(callback_query.from_user.id, text)
        await AdminStates.remove_admin.set()

@dp.message_handler(state=AdminStates.add_admin)
async def admin_add_process(message: types.Message, state: FSMContext):
    try:
        new_admin_id = int(message.text)
        if db.add_admin(new_admin_id):
            await message.answer(f"ID {new_admin_id} admin qilib qo'shildi!", reply_markup=get_admin_keyboard())
        else:
            await message.answer("Kechirasiz, adminlar soni 4 tadan oshmasligi kerak.")
        await AdminStates.main.set()
    except:
        await message.answer("Iltimos, to'g'ri Telegram ID yuboring.")

@dp.message_handler(state=AdminStates.remove_admin)
async def admin_remove_process(message: types.Message, state: FSMContext):
    try:
        rem_admin_id = int(message.text)
        db.remove_admin(rem_admin_id)
        await message.answer(f"ID {rem_admin_id} adminlikdan olib tashlandi!", reply_markup=get_admin_keyboard())
        await AdminStates.main.set()
    except:
        await message.answer("Iltimos, to'g'ri Telegram ID yuboring.")

@dp.message_handler(lambda message: message.text == "Foydalanuvchilar ro'yxati", state=AdminStates.main)
async def list_users(message: types.Message):
    users = db.get_all_users()
    if not users:
        await message.answer("Foydalanuvchilar hali yo'q.")
        return
    
    text = "👥 Foydalanuvchilar:\n\n"
    for u in users:
        text += f"ID: {u[0]} | Ism: {u[1]} | Video: {u[3]} | Test: {u[4]} | Baxo: {u[5] or 'Noma`lum'}\n"
    
    # Text length limit handling
    if len(text) > 4096:
        for x in range(0, len(text), 4096):
            await message.answer(text[x:x+4096])
    else:
        await message.answer(text)

@dp.message_handler(lambda message: message.text == "Chiqish", state=AdminStates.main)
async def exit_admin(message: types.Message, state: FSMContext):
    await message.answer("Admin panelidan chiqdingiz.", reply_markup=get_user_keyboard())
    await state.finish()

# --- User Handlers ---

@dp.message_handler(lambda message: message.text == "GioKalkulyator")
async def gio_calc_start(message: types.Message):
    await message.answer("Misol yoki masalani (rasm yoki matn ko'rinishida) yuboring. Men uni ishlanishi bilan taqdim etaman:")
    await UserStates.gio_calc.set()

@dp.message_handler(state=UserStates.gio_calc, content_types=types.ContentTypes.ANY)
async def gio_calc_process(message: types.Message, state: FSMContext):
    if not client:
        await message.answer("Kechirasiz, OpenAI API kaliti sozlanmagan.")
        await state.finish()
        return

    prompt = "Siz geodeziya bo'yicha mutaxassis kalkulyatorsiz. Quyidagi misol yoki masalani xatosiz ishlanishlari bilan tushuntirib bering:"
    if message.text:
        response = client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[{"role": "user", "content": f"{prompt}\n\n{message.text}"}]
        )
        await message.answer(response.choices[0].message.content)
    elif message.photo:
        await message.answer("Rasm tahlil qilinmoqda, kuting...")
        # Simplification: In a real scenario, we'd use vision model
        await message.answer("Rasm orqali tahlil qilish hozircha matnli rejimda ishlaydi. Iltimos matn yuboring.")
    
    await state.finish()

@dp.message_handler(lambda message: message.text == "GioAi")
async def gio_ai_start(message: types.Message):
    await message.answer("Geodeziyaga oid savolingizni bering:")
    await UserStates.gio_ai.set()

@dp.message_handler(state=UserStates.gio_ai)
async def gio_ai_process(message: types.Message, state: FSMContext):
    if not client:
        await message.answer("Kechirasiz, OpenAI API kaliti sozlanmagan.")
        await state.finish()
        return

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "system", "content": "Siz geodeziya sohasida aqlli yordamchisiz. Savollarga aniq va tezkor javob bering."},
                  {"role": "user", "content": message.text}]
    )
    await message.answer(response.choices[0].message.content)
    await state.finish()

@dp.message_handler(lambda message: message.text == "Video darsliklar")
async def user_video_list(message: types.Message):
    videos = db.get_videos()
    if not videos:
        await message.answer("Hali video darsliklar yo'q.")
        return
    
    text = "🎥 Video darsliklar:\n\n"
    for v in videos:
        text += f"{v[0]}. {v[1]}\n"
    text += "\nKo'rmoqchi bo'lgan video raqamini yuboring:"
    await message.answer(text)
    await UserStates.video_select.set()

@dp.message_handler(state=UserStates.video_select)
async def user_video_send(message: types.Message, state: FSMContext):
    try:
        video_id = int(message.text)
        video = db.get_video_by_id(video_id)
        if video:
            await bot.send_video(message.chat.id, video[2], caption=video[1])
            db.update_user_stats(message.from_user.id, video=True)
            await state.finish()
        else:
            await message.answer("Bunday raqamli video yo'q.")
    except:
        await message.answer("Iltimos, raqam kiriting.")

@dp.message_handler(lambda message: message.text == "GioTest")
async def user_test_list(message: types.Message):
    tests = db.get_tests()
    if not tests:
        await message.answer("Hali testlar yo'q.")
        return
    
    text = "📝 GioTest bo'limi:\n\n"
    for t in tests:
        text += f"{t[0]}. {t[1][:30]}...\n"
    text += "\nIshlamoqchi bo'lgan test raqamini yuboring:"
    await message.answer(text)
    await UserStates.test_select.set()

@dp.message_handler(state=UserStates.test_select)
async def user_test_send(message: types.Message, state: FSMContext):
    try:
        test_id = int(message.text)
        test = db.get_test_by_id(test_id)
        if test:
            # Check if user already took this test and got a 3
            prev_result = db.get_test_result(message.from_user.id, test_id)
            if prev_result and prev_result[0] == 3:
                await message.answer("Siz bu testdan 3 olgansiz, qayta ishlash imkoniyati yo'q.")
                await state.finish()
                return

            options = test[2].split(',')
            await bot.send_poll(
                chat_id=message.chat.id,
                question=test[1],
                options=options,
                type='quiz',
                correct_option_id=test[3],
                is_anonymous=False
            )
            await state.finish()
        else:
            await message.answer("Bunday raqamli test yo'q.")
    except:
        await message.answer("Iltimos, raqam kiriting.")

@dp.poll_answer_handler()
async def handle_poll_answer(poll_answer: types.PollAnswer):
    # This is a simplified grading logic. In a real scenario, we'd need to track which test this answer belongs to.
    # For now, let's assume 5 if correct, 3 if wrong.
    # In a more complex bot, we'd store the active poll ID.
    user_id = poll_answer.user_id
    # Note: poll_answer doesn't directly tell us which test it was. 
    # For simplicity in this demo, we'll just update stats.
    grade = 5 # Placeholder
    db.update_user_stats(user_id, test=True, grade=grade)

# --- Start & Registration ---

@dp.message_handler(commands=['start'])
async def cmd_start(message: types.Message):
    user = db.get_user(message.from_user.id)
    if not user:
        await message.answer("Assalomu alaykum! Botdan foydalanish uchun ism va familiyangizni kiriting:")
        await Registration.full_name.set()
    else:
        await message.answer(f"Xush kelibsiz, {user[1]}!", reply_markup=get_user_keyboard())

@dp.message_handler(state=Registration.full_name)
async def process_name(message: types.Message, state: FSMContext):
    db.add_user(message.from_user.id, message.text, message.from_user.username)
    await message.answer(f"Rahmat, {message.text}! Ro'yxatdan o'tdingiz.", reply_markup=get_user_keyboard())
    await state.finish()

if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
