
import os
import threading
from flask import Flask
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

TOKEN = os.environ.get("BOT_TOKEN")

if not TOKEN:
    raise ValueError("BOT_TOKEN topilmadi!")

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

questions = [
    {
        "q": "1. _____ the lack of modern educational facilities, students were unable to develop their practical skills effectively.",
        "options": ["Because", "Because of", "Because that", "Because of they"],
        "answer": 1,
        "explanation": "Because of + noun phrase: the lack of modern educational facilities."
    },
    {
        "q": "2. The students' academic performance declined _____ they did not have sufficient access to educational resources.",
        "options": ["because of", "because", "because of having", "because the lack"],
        "answer": 1,
        "explanation": "Because + Subject + Verb: they did not have."
    },
    {
        "q": "3. _____ working in overcrowded classrooms, teachers often experience considerable difficulties in maintaining students' concentration.",
        "options": ["Because", "Because of", "Because that", "Because they"],
        "answer": 1,
        "explanation": "Because of + V-ing: working."
    },
    {
        "q": "4. _____ the increasing number of private vehicles, air pollution has become a serious concern in urban areas.",
        "options": ["Because", "Because of", "Because that", "Because of it"],
        "answer": 1,
        "explanation": "Because of + noun phrase: the increasing number."
    },
    {
        "q": "5. Which sentence uses the comma correctly?",
        "options": [
            "Because the school lacks modern facilities students cannot study effectively.",
            "Because the school lacks modern facilities, students cannot study effectively.",
            "Students cannot study effectively, because of the school lacks modern facilities.",
            "Students cannot study effectively because, the school lacks modern facilities."
        ],
        "answer": 1,
        "explanation": "Because gap boshida kelgan. Sabab qismidan keyin vergul qo'yiladi."
    },
    {
        "q": "6. Many employees experience serious health problems _____ working in unhealthy conditions for extended periods.",
        "options": ["because", "because of", "because that", "because of they"],
        "answer": 1,
        "explanation": "Because of + V-ing: working."
    },
    {
        "q": "7. _____ students are increasingly dependent on digital devices, schools should provide more effective educational guidance.",
        "options": ["Because of", "Because", "Because of being", "Because the lack"],
        "answer": 1,
        "explanation": "Because + Subject + Verb: students are."
    },
    {
        "q": "8. The development of students' communication skills has been limited _____ the absence of sufficient practical activities.",
        "options": ["because", "because of", "because they", "because of they"],
        "answer": 1,
        "explanation": "Because of + noun phrase: the absence."
    },
    {
        "q": "9. Which sentence is grammatically correct according to the given rules?",
        "options": [
            "Because of students spend too much time online, their concentration decreases.",
            "Because students spend too much time online, their concentration decreases.",
            "Because of spending too much time online, students concentration decreases.",
            "Because students' excessive time online, their concentration decreases."
        ],
        "answer": 1,
        "explanation": "Because + Subject + Verb: students spend."
    },
    {
        "q": "10. _____ not having access to modern technology, students in some rural schools may face considerable educational disadvantages.",
        "options": ["Because", "Because of", "Because that", "Because they"],
        "answer": 1,
        "explanation": "Because of + V-ing: not having."
    }
]

sessions = {}
lock = threading.Lock()
TIME_LIMIT = 600


@app.route("/")
def home():
    return "Grammar Assessment Bot is running!"


def finish_test(chat_id, timed_out=False):
    with lock:
        session = sessions.pop(chat_id, None)

    if not session:
        return

    timer = session.get("timer")
    if timer:
        timer.cancel()

    score = session["score"]
    message = (
        "⏰ Vaqt tugadi!\n\n" if timed_out else "🎉 Test yakunlandi!\n\n"
    )
    message += (
        f"Natijangiz: {score}/10\n"
        f"To'g'ri javoblar: {score}\n"
        f"Noto'g'ri javoblar: {10-score}\n\n"
    )

    if score == 10:
        message += "A'lo! Barcha javoblar to'g'ri! 🏆"
    elif score >= 7:
        message += "Juda yaxshi natija! 👏"
    elif score >= 5:
        message += "Yaxshi! Yana mashq qiling. 👍"
    else:
        message += "Ko'proq mashq qilish tavsiya etiladi. 📚"

    bot.send_message(chat_id, message)


def send_question(chat_id):
    with lock:
        session = sessions.get(chat_id)
        if not session:
            return

        index = session["index"]
        if index >= len(questions):
            done = True
        else:
            done = False
            question = questions[index]

    if done:
        finish_test(chat_id)
        return

    keyboard = InlineKeyboardMarkup(row_width=1)

    for i, option in enumerate(question["options"]):
        keyboard.add(
            InlineKeyboardButton(
                f"{chr(65+i)}. {option}",
                callback_data=f"ans|{index}|{i}"
            )
        )

    remaining = max(0, int(session["deadline"] - __import__("time").time()))
    bot.send_message(
        chat_id,
        f"📝 Savol {index+1}/10\n"
        f"⏳ Qolgan vaqt: {remaining//60}:{remaining%60:02d}\n\n"
        f"{question['q']}",
        reply_markup=keyboard
    )


@bot.message_handler(commands=["start"])
def start(message):
    chat_id = message.chat.id

    with lock:
        old = sessions.pop(chat_id, None)
        if old and old.get("timer"):
            old["timer"].cancel()

    keyboard = InlineKeyboardMarkup()
    keyboard.add(
        InlineKeyboardButton("🚀 Testni boshlash", callback_data="start_test")
    )

    bot.send_message(
        chat_id,
        "📚 GRAMMAR ASSESSMENT\n\n"
        "Test haqida:\n"
        "• 10 ta savol\n"
        "• Har bir savol 1 ball\n"
        "• Jami 10 ball\n"
        "• Vaqt: 10 daqiqa\n"
        "• Har bir o'quvchi mustaqil ishlaydi.\n\n"
        "Tayyor bo'lsangiz, boshlang!",
        reply_markup=keyboard
    )


@bot.callback_query_handler(func=lambda call: True)
def callbacks(call):
    chat_id = call.message.chat.id

    if call.data == "start_test":
        with lock:
            old = sessions.pop(chat_id, None)
            if old and old.get("timer"):
                old["timer"].cancel()

            deadline = __import__("time").time() + TIME_LIMIT
            timer = threading.Timer(
                TIME_LIMIT, finish_test, args=(chat_id, True)
            )

            sessions[chat_id] = {
                "index": 0,
                "score": 0,
                "deadline": deadline,
                "timer": timer
            }

            timer.start()

        bot.answer_callback_query(call.id, "Test boshlandi!")
        bot.send_message(chat_id, "⏱ Sizda 10 daqiqa vaqt bor!")
        send_question(chat_id)
        return

    if call.data.startswith("ans|"):
        _, question_index, option_index = call.data.split("|")
        question_index = int(question_index)
        option_index = int(option_index)

        with lock:
            session = sessions.get(chat_id)

            if not session:
                bot.answer_callback_query(call.id, "Test yakunlangan.")
                return

            if __import__("time").time() >= session["deadline"]:
                expired = True
            else:
                expired = False

            if not expired and question_index != session["index"]:
                bot.answer_callback_query(call.id, "Bu savolga javob berilgandi.")
                return

            if not expired:
                question = questions[question_index]
                correct = question["answer"]

                if option_index == correct:
                    session["score"] += 1

                session["index"] += 1
                explanation = question["explanation"]
                is_correct = option_index == correct

        bot.answer_callback_query(call.id)

        if expired:
            finish_test(chat_id, True)
            return

        result = "✅ To'g'ri!" if is_correct else (
            f"❌ Noto'g'ri. To'g'ri javob: "
            f"{chr(65+correct)}. {question['options'][correct]}"
        )

        bot.send_message(chat_id, f"{result}\n💡 {explanation}")
        send_question(chat_id)


if __name__ == "__main__":
    from werkzeug.serving import make_server

    port = int(os.environ.get("PORT", 10000))
    server = make_server("0.0.0.0", port, app)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    bot.infinity_polling(skip_pending=True)
