# Импорт необходимых библиотек
import telebot  # Основная библиотека для работы с Telegram Bot API
from telebot import types  # Модуль для создания кнопок и других элементов интерфейса
import random  # Модуль для работы со случайными числами
from random import choice  # Функция для случайного выбора элемента из списка
from menu import *  # Импорт всех переменных из файла menu.py (скорее всего, тексты меню)
import menu  # Дополнительный импорт модуля menu (возможно, содержит функции)
from urllib.request import urlopen  # Для открытия URL-адресов (используется для загрузки изображения)
from gpt_model import request  # Импорт функции для работы с GPT-моделью
import pickle  # Для сериализации/десериализации данных (сохранение состояния)
import os  # Для работы с файловой системой
from mathgenerator import mathgen  # Библиотека для генерации математических задач
from auto_learn import init_learning_module, start_learning_session,learning_sessions, send_question_gpt

# Инициализация бота
bot = telebot.TeleBot(open('API').read())  # Создание экземпляра бота, токен берется из файла API
init_learning_module(bot)

# Глобальные переменные
user_progress = {}  # Словарь для отслеживания прогресса пользователей в тестах
questions = []  # Список для хранения вопросов текущего теста
math_levels = [[1,2,3],[4,5],[11],[12]]  # Уровни сложности математических задач, сгруппированные по категориям
admin_id = ['264815709']

# Функции для работы с данными пользователей
def load_user_data():
    """Загрузка данных пользователей из файла user_data.pkl"""
    if os.path.exists('user_data.pkl'):  # Проверяем существование файла
        with open('user_data.pkl', 'rb') as f:  # Открываем файл для чтения в бинарном режиме
            return pickle.load(f)  # Загружаем и возвращаем данные
    return {}  # Возвращаем пустой словарь, если файл не существует

def save_user_data(data):
    """Сохранение данных пользователей в файл"""
    with open('user_data.pkl', 'wb') as f:  # Открываем файл для записи в бинарном режиме
        pickle.dump(data, f)  # Сериализуем и сохраняем данные

def is_user_registered(user_id):
    """Проверка, зарегистрирован ли пользователь"""
    user_data = load_user_data()  # Загружаем данные пользователей
    # Проверяем наличие пользователя и флаг регистрации
    return str(user_id) in user_data and user_data[str(user_id)].get('registered', False)

# Обработчики команд и сообщений
def gpt_model(message):
    """Обработчик запросов к GPT-модели"""
    if message.text == "Меню":  # Если пользователь ввел "Меню"
        Main_menu(message)  # Возвращаем в главное меню
        return
    # Отправляем запрос к GPT и выводим ответ пользователю
    bot.send_message(message.from_user.id, request(message.text))

def test_mode(message):
    """Режим тестирования по выбранному модулю"""
    global questions, user_progress  # Используем глобальные переменные
    if message.text == "Меню":  # Выход в меню
        Main_menu(message)
        return
    
    # Инициализация прогресса пользователя: [номер вопроса, правильные ответы, ID сообщения]
    user_progress[message.from_user.id] = [0, 0, '']
    
    # Создаем клавиатуру с основной кнопкой
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(main_button)
    
    # Получаем название темы по номеру из списка lessons
    topic = list(lessons.keys())[int(message.text)-1]
    bot.send_message(message.from_user.id, f'Начинаем тестирование по теме - {topic}', reply_markup=markup)
    
    try:
        # Читаем вопросы из файла с тестами
        questions = open('test_'+str(message.text)+'.txt').readlines()
    except BaseException:
        # Обработка ошибок при загрузке вопросов
        bot.send_message(message.from_user.id, 'Ой. Что-то сломалось, попробуйте в другой раз.')
        Main_menu(message)
        return
    
    # Отправляем первый вопрос
    send_question(message, questions[user_progress[message.from_user.id][0]])

def send_question(message, question):
    """Отправка вопроса с вариантами ответов"""
    # Создаем inline-клавиатуру с 2 колонками
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    # Разбиваем строку вопроса на части (разделитель - "_")
    parts = question.split('_')
    
    # Создаем кнопки для каждого варианта ответа (кроме первого и последнего элементов)
    for i, answer in enumerate(parts[1:-1]):
        # Формируем callback_data в формате: answer_номервопроса_номерответа_правильныйответ
        btn = types.InlineKeyboardButton(
            text=answer,
            callback_data=f'answer_{user_progress[message.from_user.id][0]}_{i}_{parts[-1]}'
        )
        markup.add(btn)
    
    # Отправляем вопрос пользователю и сохраняем ID сообщения
    msg = bot.send_message(
        message.from_user.id,
        f"{user_progress[message.from_user.id][0]+1}. Вопрос: {parts[0]}",
        reply_markup=markup
    )
    user_progress[message.from_user.id][2] = msg.message_id

def math_game(message):
    """Игра с математическими примерами"""
    if message.text == "Меню":  # Выход в меню
        Main_menu(message)
        return
    
    global user_progress
    # Инициализация прогресса: [не используется, не используется, ID сообщения]
    user_progress[message.from_user.id] = [0, 0, '']    
    # Создаем inline-клавиатуру для вариантов ответов
    markup_l = types.InlineKeyboardMarkup(row_width=2)    
    # Получаем текущий уровень математики пользователя
    level_math = load_user_data()[str(message.from_user.id)]['level_math']      
    # Генерируем случайный пример из текущего уровня сложности
    problem, answer = mathgen.genById(math_levels[level_math][random.randint(0, len(math_levels[level_math])-1)])
    # Выбираем случайную позицию для правильного ответа (0-3)
    corr = random.randint(0, 3)
    # Создаем 4 варианта ответа (1 правильный и 3 случайных)
    for i in range(4):
        # Генерируем случайный неправильный ответ
        _, fake = mathgen.genById(math_levels[level_math][random.randint(0, len(math_levels[level_math])-1)])
        
        # Создаем кнопку с ответом (правильный только в выбранной позиции)
        btn = types.InlineKeyboardButton(
            text=f'{answer if i == corr else fake}',
            callback_data=f'math_{i}_{corr}_{problem}'  # Формат: math_выбранныйответ_правильныйответ_пример
        )
        markup_l.add(btn)
    # Отправляем пример пользователю
    msg = bot.send_message(
        message.from_user.id,
        f"Решите пример: {problem}\n",
        reply_markup=markup_l
    )
    user_progress[message.from_user.id][2] = msg.message_id  # Сохраняем ID сообщения

def process_lesson_selection(message):
    if message.text == "Меню" or message.text == "Отмена":
        Main_menu(message)
        return
    
    lesson_name = message.text
    lesson_folder = lessons[lesson_name]
    
    try:
        # Отправляем все материалы из папки урока
        send_lesson_materials(message.chat.id, lesson_folder)
        
        # Подтверждение отправки
        bot.send_message(
            message.chat.id,
            f"✅ Материалы урока '{lesson_name}' отправлены. Приятного обучения!",
            reply_markup=types.ReplyKeyboardRemove()
        )
    except Exception as e:
        bot.send_message(
            message.chat.id,
            f"⚠️ Произошла ошибка при загрузке материалов. Пожалуйста, попробуйте позже.\nОшибка: {str(e)}"
        )
    Main_menu(message)

def send_lesson_materials(chat_id, folder_path):
    """Отправляет все материалы из указанной папки"""
    # Получаем список файлов в папке
    for filename in os.listdir(folder_path):
        file_path = os.path.join(folder_path, filename)
        # Определяем тип файла и отправляем соответствующим методом
        if filename.endswith('.txt'):
            with open(file_path, 'r', encoding='utf-8') as file:
                bot.send_message(chat_id, f"📄 Текст урока:\n\n{file.read()}")
        
        elif filename.endswith(('.jpg', '.jpeg', '.png')):
            with open(file_path, 'rb') as photo:
                bot.send_photo(chat_id, photo)
        
        elif filename.endswith(('.mp4', '.mov')):
            with open(file_path, 'rb') as video:
                bot.send_video(chat_id, video)
        
        elif filename.endswith('.pdf'):
            with open(file_path, 'rb') as pdf:
                bot.send_document(chat_id, pdf, caption="📚 PDF-материал")

# Обработчики callback-запросов
@bot.callback_query_handler(func=lambda call: call.data.startswith("answer_"))
def handle_answer(message):
    """Обработка ответов на вопросы теста"""
    # Разбираем callback_data: answer_номервопроса_выбранныйответ_правильныйответ
    _, ques, answ, corr = message.data.split('_')
    
    # Редактируем оригинальное сообщение с вопросом
    bot.edit_message_text(
        chat_id=message.from_user.id,
        message_id=user_progress[message.from_user.id][2],
        text=f"{questions[int(ques)].split('_')[0]}\nНомер ответа - {int(answ)+1}",
        reply_markup=None  # Удаляем кнопки
    )
    # Увеличиваем счетчик вопросов
    user_progress[message.from_user.id][0] += 1
    # Проверяем правильность ответа и увеличиваем счетчик правильных
    if int(answ) == int(corr):
        user_progress[message.from_user.id][1] += 1
    # Проверяем, остались ли вопросы
    if user_progress[message.from_user.id][0] != len(questions):
        bot.send_message(message.from_user.id, "Следующий вопрос")
        send_question(message, questions[user_progress[message.from_user.id][0]])
    else:
        # Расчет и вывод результатов теста
        score = round(user_progress[message.from_user.id][1]*100/len(questions), 2)
        bot.send_message(message.from_user.id, "Тест завершён")
        bot.send_message(message.from_user.id, 
                        f"Ты правильно ответил на {user_progress[message.from_user.id][1]} из {len(questions)} вопросов")
        bot.send_message(message.from_user.id, f"Твой результат: {score}%")
        # Обновление данных пользователя
        user_data = load_user_data()
        user_id = str(message.from_user.id)
        user_data[user_id]['midle_score'] += score
        save_user_data(user_data)

        # Проверка проходного балла (50%)
        if score >= 50:
            bot.send_message(message.from_user.id, 
                           f"Ты успешно прошёл тестирование по уровню {user_data[user_id]['level']}. Теперь можешь приступить к следующему")
            user_data[user_id]['level'] += 1
            save_user_data(user_data)
        else:
            bot.send_message(message.from_user.id, "Ты не набрал проходной минимум, попробуй снова.")

@bot.callback_query_handler(func=lambda call: call.data.startswith("math_"))
def math_answer(message):
    """Обработка ответов в математической игре"""
    # Разбираем callback_data: math_выбранныйответ_правильныйответ_пример
    _, answ, corr, problem = message.data.split('_')
    # Редактируем сообщение с примером
    bot.edit_message_text(
        chat_id=message.from_user.id,
        message_id=user_progress[message.from_user.id][2],
        text=f"Пример {problem}, ваш ответ №{answ}",
        reply_markup=None
    )
    # Загружаем данные пользователя
    user_data = load_user_data()
    user_id = str(message.from_user.id)
    # Проверяем правильность ответа
    if corr == answ:
        user_data[user_id]['score_math'] += 1
        # Повышаем уровень после 10 правильных ответов
        if user_data[user_id]['score_math'] >= 10:
            user_data[user_id]['level_math'] += 1
        save_user_data(user_data)
        bot.send_message(message.from_user.id, 
                        f"Правильно! Твой счет: {user_data[user_id]['score_math']}, уровень: {user_data[user_id]['level_math']}")
    else:
        bot.send_message(message.from_user.id,
                       f"Неверно. Твой счет: {user_data[user_id]['score_math']}, уровень: {user_data[user_id]['level_math']}")
    # Предлагаем следующий пример
    msg = bot.send_message(message.from_user.id, "Следующий пример?")
    bot.register_next_step_handler(msg, math_game)

# Основные команды бота
@bot.message_handler(commands=['start'])
def start(message):
    """Обработчик команды /start"""
    user_id = str(message.from_user.id)
    # Создаем кнопку для перехода на сайт школы
    markup = types.InlineKeyboardMarkup()
    btn1 = types.InlineKeyboardButton(text='Добро пожаловать в ТГ бот школы №__', url='https://habr.com/ru/all/')
    markup.add(btn1)
    bot.send_message(message.from_user.id, "По кнопке ниже можно перейти на сайт школы", reply_markup=markup)
    # Проверяем регистрацию пользователя
    if is_user_registered(user_id):
        # Показываем кнопку меню для зарегистрированных пользователей
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        btn2 = types.KeyboardButton("Меню")
        markup.add(btn2)
        if user_id in admin_id:
            markup.add("Админ меню")
        send_message = f'<b>Привет {message.from_user.first_name} {message.chat.id}</b>\nНажми на кнопку ниже, чтобы начать'
        bot.send_message(message.chat.id, send_message, parse_mode='html', reply_markup=markup)
    else:
        # Показываем меню регистрации для новых пользователей
        Register_menu(message)

@bot.message_handler(commands=['menu'])
def Main_menu(message):
    """Главное меню бота"""
    if not is_user_registered(message.from_user.id):
        Register_menu(message)
        return
        
    # Создаем клавиатуру главного меню
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(*main_menu.values())  # Добавляем кнопки из menu.py
    bot.send_message(message.chat.id, "👋 Вас приветствует бот навигатор для класса", reply_markup=markup)

@bot.message_handler(commands=['register'])
def Register_menu(message):
    """Меню регистрации"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    # Кнопка для отправки номера телефона
    btn_phone = types.KeyboardButton("📱 Отправить телефон", request_contact=True)
    markup.add(btn_phone)
    
    bot.send_message(
        message.chat.id, 
        "Просьба пройти регистрацию, чтобы использовать все возможности бота\n\n"
        "1. Нажмите '📱 Отправить телефон'\n"
        "2. Затем введите ваше ФИО", 
        reply_markup=markup
    )

# Обработчики специальных типов сообщений
@bot.message_handler(content_types=['contact'])
def handle_contact(message):
    """Обработка полученного контакта (номера телефона)"""
    user_id = str(message.from_user.id)
    phone = message.contact.phone_number  # Получаем номер телефона
    
    # Сохраняем номер в данных пользователя
    user_data = load_user_data()
    if user_id not in user_data:
        user_data[user_id] = {}
    user_data[user_id]['phone'] = phone
    save_user_data(user_data)
    
    # Просим ввести ФИО
    msg = bot.send_message(message.chat.id, "Теперь введите ваше ФИО:")
    bot.register_next_step_handler(msg, process_name_step)

def process_name_step(message):
    """Обработка введенного ФИО"""
    user_id = str(message.from_user.id)
    full_name = message.text  # Получаем ФИО
    
    # Сохраняем данные пользователя
    user_data = load_user_data()
    if user_id not in user_data:
        user_data[user_id] = {}
    
    user_data[user_id]['full_name'] = full_name
    user_data[user_id]['registered'] = True  # Отмечаем регистрацию
    user_data[user_id]['midle_score'] = 0  # Инициализируем средний балл
    user_data[user_id]['level'] = 1  # Начальный уровень
    user_data[user_id]['level_math'] = 0  # Уровень в математике
    user_data[user_id]['score_math'] = 0  # Счет в математике
    
    save_user_data(user_data)
    bot.send_message(message.chat.id, "✅ Регистрация завершена! Теперь вам доступны все функции бота.")
    Main_menu(message)  # Переходим в главное меню

@bot.callback_query_handler(func=lambda call: call.data.startswith("learntest_"))
def handle_learning_test_answer(call):
    """Обработка ответов на вопросы теста"""
    chat_id = str(call.message.chat.id)
    session = learning_sessions.get(chat_id)
    if not session or session['stage'] != 'testing':
        return
    
    print(call.data)
    _, q_idx, a_idx, c_idx = call.data.split('_')
    print(q_idx,a_idx, c_idx)
    q_idx, a_idx, c_idx = map(int, (q_idx, a_idx, c_idx))
    question = session['questions'][q_idx]
    
    # Формируем ответ
    response_msg = (
        f"{call.message.text}\n\n"
        f"➡ Ваш ответ: {a_idx+1}. {question['options'][a_idx]}\n"
    )
    
    if a_idx+1 == c_idx:
        session['correct_answers'] += 1
        response_msg += "✅ Верно!"
    else:
        response_msg += (
            f"❌ Неверно.\n"
            f"🔹 Правильный ответ: {c_idx}. {question['options'][c_idx-1]}"
        )
    
    # Редактируем сообщение
    bot.edit_message_text(
        chat_id=chat_id,
        message_id=session['last_question_msg'],
        text=response_msg
    )
    
    # Следующий вопрос
    send_question_gpt(chat_id, q_idx + 1)

@bot.message_handler(content_types=['text'])
def get_text_messages(message):
    user_id = str(message.from_user.id)
    """Обработка текстовых сообщений"""
    # Проверяем регистрацию для всех команд, кроме пунктов меню регистрации
    if not is_user_registered(message.from_user.id):
        if message.text not in register_menu.values():
            Register_menu(message)
            return
    
    # Обработка различных команд
    if message.text == 'Меню':
        Main_menu(message)
    elif message.text == 'Расписание столовой':
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        markup.add(main_button)
        # Загружаем и отправляем изображение расписания
        photo1 = urlopen('https://shkola4okha.shl.eduru.ru/media/2021/04/12/1249337794/stolovaya_grafik.jpg')
        bot.send_photo(message.chat.id, photo1, reply_markup=markup)
    elif message.text == 'ГПТ модель':
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        markup.add(main_button)
        msg = bot.send_message(message.from_user.id, "Напиши свой запрос ниже", reply_markup=markup)
        bot.register_next_step_handler(msg, gpt_model)
    elif message.text == 'Мой текущий балл':
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        markup.add(main_button)
        # Получаем и выводим средний балл пользователя
        score = load_user_data()[str(message.from_user.id)]['midle_score']
        bot.send_message(message.chat.id, f'Ваш текущий средний балл: {score}')
    elif message.text == 'Начать обучение':
        # Получаем текущий уровень пользователя
        user_data = load_user_data()
        user_id = str(message.from_user.id)
        level = user_data[user_id]['level']
        
        # Создаем клавиатуру с доступными уроками
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        
        # Добавляем кнопки только для доступных уроков (по уровню)
        available_lessons = list(lessons.keys())[0:level]
        print(available_lessons)
        for lesson_name in available_lessons:
            markup.add(types.KeyboardButton(lesson_name))
        markup.add("Меню")  # Кнопка возврата в меню
        
        msg = bot.send_message(
            message.chat.id,
            "📚 Выберите урок для изучения:",
            reply_markup=markup
        )
        bot.register_next_step_handler(msg, process_lesson_selection)
    elif message.text == 'Пройти тестирование по модулю':
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        level = load_user_data()[str(message.from_user.id)]['level']
        # Создаем кнопки для доступных тестов
        for i in range(level):
            markup.add(str(i+1))
        markup.add(main_button)
        msg = bot.send_message(
            message.chat.id,
            'Выберите модуль по которому хотите пройти тестирование', 
            reply_markup=markup
        )
        bot.register_next_step_handler(msg, test_mode)
    elif message.text == 'Игра в математику':
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add(main_button, "Начать!")
        msg = bot.send_message(
            message.chat.id,
            "Добро пожаловать в математический квиз\nнажмите начать",
            reply_markup=markup
        )
        bot.register_next_step_handler(msg, math_game)
    elif message.text == 'Админ меню' and user_id in admin_id:
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add(*admin_menu.values())
        bot.send_message(
            message.chat.id,
            "Добро пожаловать в админ меню",
            reply_markup=markup
        )
    elif message.text == 'Список всех пользователей' and user_id in admin_id:
        user_data = load_user_data()
        for user in user_data.keys():
            # bot.send_message(
            # message.chat.id,
            # f"Пользователь ID {user}, 'phone': {user_data[user]['phone']},"
            # f"full_name': {user_data[user]['full_name']}, 'midle_score': {user_data[user]['midle_score']}, "
            # f"'level': {user_data[user]['level']}, 'level_math': {user_data[user]['level_math']}, 'score_math': {user_data[user]['score_math']}",
            # ) альтернативный вывод
            bot.send_message(
                message.chat.id,
                f"Пользователь ID {user}, информация\n{user_data[user]},")
        bot.send_message(
            message.chat.id,
            f"Всего пользователей - {len(user_data.keys())}")
    elif message.text == 'Удалить всех пользователей' and user_id in admin_id:
        if os.path.exists('user_data.pkl'):
            os.remove('user_data.pkl')
            bot.send_message(message.chat.id,
            f"Файл успешно удалён и создан пустым.")
        else:
            bot.send_message(message.chat.id,
            f"Ошибка, файл отсуствует")
        save_user_data({})
    elif message.text == 'Изучить тему':
        start_learning_session(message)
        

# Запуск бота
if __name__ == "__main__":
    # Создаем файл данных, если он не существует
    if not os.path.exists('user_data.pkl'):
        save_user_data({})
    # Запускаем бота в режиме постоянного опроса сервера Telegram
    bot.polling(none_stop=True)