from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
import logging
import os
import sys
from aiohttp import web
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InputMediaPhoto
from aiogram.utils.keyboard import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from aiogram.enums.parse_mode import ParseMode
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
import text

from config import data as params


API_TOKEN = os.environ['API_TOKEN']   # For get token in params Always Data
WEB_SERVER_HOST = params.WEBHOOK_HOST
WEBHOOK_PATH = params.WEBHOOK_PATH
WEBHOOK_URL = f"{WEB_SERVER_HOST}{WEBHOOK_PATH}"
WEBHOOK_SECRET = "my-secret"
WEB_SERVER_PORT = params.WEBAPP_PORT
WEBAPP_HOST = params.WEBAPP_HOST


router = Router()

logging.basicConfig(level=logging.INFO, stream=sys.stdout)

# Список ID админов
ADMIN_IDS = [7054178301]

# Текст новостей (по умолчанию)
current_news_text = """
<b>📢 Новости и анонсы</b>

Привет! Здесь ты найдёшь самые свежие новости...
"""

# Класс состояний для админ-функций
class AdminStates(StatesGroup):
    waiting_for_news = State()  # состояние ожидания текста новостей


def save_news_text(new_text: str):
    global current_news_text
    current_news_text = new_text


# Словарь для статистики


def get_start_ikb(user_id: int):
    """Возвращает клавиатуру с админ-кнопкой, если пользователь — админ"""
    keyboard = [
        [InlineKeyboardButton(text='📢 Новости и анонсы', callback_data='menu_news')],
        [InlineKeyboardButton(text='📍 Пункты профилактики', callback_data='prevention_points')],
        [InlineKeyboardButton(text='🧑‍⚕️ Онлайн-услуги', callback_data='online-services')],
        [InlineKeyboardButton(text='🌐 Связь с веб-аутрич', callback_data='outreach')],
        [InlineKeyboardButton(text='🛡️ Снижение вреда', callback_data='harm_reduction')],
        [InlineKeyboardButton(text='⚠️ Дисклеймер', callback_data='disclaimer')]
    ]

    if user_id in ADMIN_IDS:
        keyboard.append([InlineKeyboardButton(text='✏️ Редактировать новости', callback_data='admin_edit_news')])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


drug_categories_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Опиоиды', callback_data='opioids')],
    [InlineKeyboardButton(text='Стимуляторы', callback_data='stimulants')],
    [InlineKeyboardButton(text='Каннабис', callback_data='cannabis')],
    [InlineKeyboardButton(text='Назад', callback_data='back_start')],
])

cannabis_info_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Общая информация', callback_data='cannabis_general-inf')],
    [InlineKeyboardButton(text='Когда употребление становится проблемой?', callback_data='cannabis_problem')],
    [InlineKeyboardButton(text='Если хочешь сократить или прекратить', callback_data='cannabis_how-to-retire')],
    [InlineKeyboardButton(text='Снижение вреда', callback_data='cannabis_harm_reduction')],
    [InlineKeyboardButton(text='Назад', callback_data='back_drug-categories')]
])

cannabis_general_info_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Что такое каннабис?', callback_data='cannabis_what-is-it')],
    [InlineKeyboardButton(text='Способы употребления и их риски?', callback_data='cannabis_how-to-use')],
    [InlineKeyboardButton(text='Назад', callback_data='back_cannabis-inf')],
])

back_cannabis_info_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Назад', callback_data='back_cannabis-inf')]
])

back_cannabis_general_info_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Назад', callback_data='back_cannabis-general-inf')]
])

stimulants_info_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Общая информация', callback_data='stimulants_general-inf')],
    [InlineKeyboardButton(text='Снижение вреда', callback_data='stimulants_harm_reduction')],
    [InlineKeyboardButton(text='Оверампинг (передозировка стимуляторами): что делать?',
                          callback_data='stimulants_overamping')],
    [InlineKeyboardButton(text='Как выходить из употребления с минимальными потерями?',
                          callback_data='stimulants_how-to-retire')],
    [InlineKeyboardButton(text='как общаться с человеком в психозе, чтобы не усугубить',
                          callback_data='stimulants_de--escalation-techniques')],
    [InlineKeyboardButton(text='Назад', callback_data='back_drug-categories')]
])

stimulants_general_info_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Что такое стимуляторы?', callback_data='stimulants_what-is-it')],
    [InlineKeyboardButton(text='Способы употребления и их риски?', callback_data='stimulants_how-to-use')],
    [InlineKeyboardButton(text='Побочные эффекты и риски', callback_data='stimulants_side-effects')],
    [InlineKeyboardButton(text='Назад', callback_data='back_stimulants-section-inf')]
])


back_stimulants_section_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Назад', callback_data='back_stimulants-section-inf')]
])

back_stimulants_general_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Назад', callback_data='back_stimulants-general-inf')]
])


opioids_info_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Общая информация', callback_data='opioids_general-inf')],
    [InlineKeyboardButton(text='Что делать при передозировке?', callback_data='opioids_overdose')],
    [InlineKeyboardButton(text='Снижение вреда', callback_data='opioids_harm_reduction')],
    [InlineKeyboardButton(text='Назад', callback_data='back_drug-categories')]
])

opioids_general_inf_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Что такое опиоиды?', callback_data='opioids_what-is-it')],
    [InlineKeyboardButton(text='Как опиоиды работают?', callback_data='opioids_work')],
    [InlineKeyboardButton(text='Налоксон', callback_data='opioids_naloxone')],
    [InlineKeyboardButton(text='Как используются опиоиды?', callback_data='opioids_use')],
    [InlineKeyboardButton(text='Терапия опиоидными агонистами', callback_data='opioids_therapy')],
    [InlineKeyboardButton(text='Назад', callback_data='back_opioids-info')]
])

opioids_overdose_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Снизьте риски передозировки', callback_data='opioids_risk-reduction')],
    [InlineKeyboardButton(text='Признаки передозировки опиоидами', callback_data='opioids_overdose-signs')],
    [InlineKeyboardButton(text='Если человек не реагирует?', callback_data='opioids_person-not-react')],
    [InlineKeyboardButton(text='Первая помощь при передозировке опиоидами', callback_data='opioids_first-aid')],
    [InlineKeyboardButton(text='Назад', callback_data='back_opioids-info')]
])

opioids_harm_reduction_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Подготовить место для инъекции', callback_data='opioids_injection-site')],
    [InlineKeyboardButton(text='Менять места инъекций', callback_data='opioids_prepare-injection-site')],
    [InlineKeyboardButton(text='Уменьшить шансы передозировки', callback_data='opioids_reduce-chances')],
    [InlineKeyboardButton(text='Назад', callback_data='back_opioids-info')]
])

opioids_work_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Сердечно-легочная реанимация (СЛР) ', callback_data='opioids_slr')],
    [InlineKeyboardButton(text='Налоксон', callback_data='opioids_naloxone2')],
    [InlineKeyboardButton(text='Назад', callback_data='back_opioids-general-inf')]
])

back_opioids_general_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Назад', callback_data='back_opioids-general-inf')]
])

back_opioids_work_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Назад', callback_data='back_opioids-work')]
])

back_opioids_how_use_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Назад', callback_data='back_opioids-how-use')]
])

back_opioids_overdose_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Назад', callback_data='opioids_overdose')]
])

opioids_how_use_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Терапия опиоидными агонистами', callback_data='opioids_therapy2')],
    [InlineKeyboardButton(text='Связаться с наркологом', url='https://t.me/pozitivniynarkolog', callback_data='specialist_narcol')],
    [InlineKeyboardButton(text='Назад', callback_data='back_opioids-general-inf')]
])

opioids_first_aid_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Налоксон', callback_data='opioids_naloxone3')],
    [InlineKeyboardButton(text='Сердечно-легочная реанимация (СЛР) ', callback_data='opioids_slr2')],
    [InlineKeyboardButton(text='Назад', callback_data='opioids_overdose')]
])

back_opioids_firs_aid_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Назад', callback_data='opioids_first-aid')]
])

back_opioids_harm_reduction_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Назад', callback_data='opioids_harm_reduction')]
])




cities_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='🏙️ Минск', callback_data='city_minsk')],
    [InlineKeyboardButton(text='🏙️ Витебск', callback_data='city_vitebsk')],
    [InlineKeyboardButton(text='🏙️ Пинск', callback_data='city_pinsk')],
    [InlineKeyboardButton(text='🏙️ Барановичи', callback_data='city_baranovichi')],
    [InlineKeyboardButton(text='🏙️ Орша', callback_data='city_orsha')],
    [InlineKeyboardButton(text='🏙️ Светлогорск', callback_data='city_svetlogorsk')],
    [InlineKeyboardButton(text='Назад', callback_data='back_start')]
])

minsk_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='🏢 Левкова, 20 (гл. офис)', callback_data='point_minsk_main-office')],
    [InlineKeyboardButton(text='🏢 Янки Мавра, 22А', callback_data='point_minsk_office-2')],
    [InlineKeyboardButton(text='🚐 Моб. пункт №1', callback_data='point_minsk_bus-1')],
    [InlineKeyboardButton(text='🚐 Моб. пункт №2', callback_data='point_minsk_bus-2')],
    [InlineKeyboardButton(text='🚐 Моб. пункт №3', callback_data='point_minsk_bus-3')],
    [InlineKeyboardButton(text='Назад', callback_data='back_cities')]
])

vitebsk_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='📍 ул. Октябрьская, 12', callback_data='point_vitebsk_office-1')],
    [InlineKeyboardButton(text='📍 ул. Берестеня, 15', callback_data='point_vitebsk_office-2')],
    [InlineKeyboardButton(text='Назад', callback_data='back_cities')]
])

pinsk_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='🏢 Советская, 7 (офис)', callback_data='point_pinsk_office-1')],
    [InlineKeyboardButton(text='🚐 Моб. пункт №1', callback_data='point_pinsk_bus-1')],
    [InlineKeyboardButton(text='🔙 Назад', callback_data='back_cities')]
])

baranovichi_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='🏢 3-й пер. Советский, 3 (офис)', callback_data='point_baranovichi_office-1')],
    [InlineKeyboardButton(text='Назад', callback_data='back_cities')]
])

orsha_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='🚐 Моб. пункт №1', callback_data='point_orsha_bus-1')],
    [InlineKeyboardButton(text='Назад', callback_data='back_cities')]
])

svetlogorsk_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='🏢 м-н Первомайский, 5 (офис)', callback_data='point_svetlogorsk_office-1')],
    [InlineKeyboardButton(text='Назад', callback_data='back_cities')]
])

specialists_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='🧠 Позитивный психолог', url='https://t.me/pozitivniypsyholog')],
    [InlineKeyboardButton(text='🩺 Дружественный нарколог', url='https://t.me/pozitivniynarkolog')],
    [InlineKeyboardButton(text='❤️ Нестигматирующий инфекционист', url='https://t.me/pozitivniydoctor')],
    [InlineKeyboardButton(text='⚖️ Лояльный юрист', url='https://t.me/pozitivniyurist')],
    [InlineKeyboardButton(text='🏥 Заботливый хирург', url='https://t.me/pozitivniyhirurg')],
    [InlineKeyboardButton(text='Назад', callback_data='back_start')]
])

outreach_ikb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='Веб-аутрич Егор К', url='https://t.me/kremen_egor', callback_data=None)],
    [InlineKeyboardButton(text='Веб-аутрич Митя М', url='https://t.me/nemaulatka', callback_data=None)],
    [InlineKeyboardButton(text='Назад', callback_data='back_start')]
])


# Словарь с фотографиями и текстом сообщений для каждого пункта
point_detail = {
    'point_minsk_main-office': [
        {
            'photo_ids': [
                'AgACAgIAAxkBAAIFQWb8B6fvtGCmv8LXUCBDYBtuk7FGAAJP4TEbzebhS_yGIs_P4MTHAQADAgADeQADNgQ',
                'AgACAgIAAxkBAAIFQ2b8B64UepFGBHigV9lCg9x3-yR_AAJQ4TEbzebhS3s3eYI4-5tFAQADAgADeQADNgQ',
                'AgACAgIAAxkBAAIFRWb8B7OrJwvS2bwz_TwP-feMoNJpAAJR4TEbzebhSzTPcqmLAAGS6QEAAwIAA3kAAzYE',
                'AgACAgIAAxkBAAIFR2b8B7jmymkp0z2xu3eEh2ZMcko1AAJS4TEbzebhS4Z4Z81zBloLAQADAgADeQADNgQ'
            ],
            'msg': text.STATIONARY_PREVENTION_CENTER_MNSK_LEVKOVA
        },
        {
            'photo_ids': [
                'AgACAgIAAxkBAAIFSmb8B8pozRh4zN0ZOW0AAUyUSMy6MQACU-ExG83m4Uvi71r1zpZhmwEAAwIAA3kAAzYE',
                'AgACAgIAAxkBAAIFTGb8B87UmQcAAUkeHbFkWnJDLWTwmgACVOExG83m4Usw2NP9vQdaJAEAAwIAA3kAAzYE',
                'AgACAgIAAxkBAAIFTmb8B9IaXGElTMAfEf2B256DrMlqAAJV4TEbzebhSwWg4nWRK1A2AQADAgADeQADNgQ'
            ],
            'msg': text.SOCIAL_SUPPORT_CENTER_MNSK_LEVKOVA
        }
    ],
    'point_minsk_office-2': [
        {
            'photo_ids': [
                'AgACAgIAAxkBAAIGVGdYZwXvTOYmFSNpxW3Kk8nLE_HwAAKI7jEbG4HISgIeFs6PGAAB3wEAAwIAA3kAAzYE',
                'AgACAgIAAxkBAAIGVmdYZwqnagYXEOWRmjFtRkv30pmxAAKK7jEbG4HISnWLZ_X74hYZAQADAgADeQADNgQ'
            ],
            'msg': text.STATIONARY_PREVENTION_CENTER_MNSK_MAVRA
        }
    ],
    'point_minsk_bus-1': [
        {
            'photo_ids': [
                'AgACAgIAAxkBAAIBymZd0wGzv-khIZTGt5a2PW9UcnLuAALB4jEbcD3xSt_cNAnJkfuAAQADAgADeQADNQQ',
                'AgACAgIAAxkBAAIBy2Zd0wNyOtrcwgRXUG3IJbL74Z0XAALC4jEbcD3xSitIzVSSRUcXAQADAgADeQADNQQ',
                'AgACAgIAAxkBAAIBzmZd0wnOGLpcrf-kdDvGXEmZpkzaAALD4jEbcD3xSiI1lcOcOhegAQADAgADeQADNQQ'
            ],
            'msg': text.MOBILE_PREVENTION_POINT_1_MNSK,
        }
    ],
    'point_minsk_bus-2': [
        {
            'photo_ids': [
                'AgACAgIAAxkBAAIB42Z7tcWxJQnFLbpdGukIPHCHX9U-AAJb3DEbscXgS3zwxzbVwidIAQADAgADeQADNQQ',
                'AgACAgIAAxkBAAIB5WZ7tcqwJ7Yu9yvtJwnf-MVz7R9ZAAJc3DEbscXgSxDlcfJCJmwNAQADAgADeQADNQQ',
                'AgACAgIAAxkBAAIB52Z7tc-TJfNLvXsasYD9bAkqZ7XyAAJd3DEbscXgS_Om_u9GFNLyAQADAgADeQADNQQ',
                'AgACAgIAAxkBAAIB6WZ7tdQnTgrMCbkoZZQZ5r94YJchAAJe3DEbscXgS4VJjGyifWZfAQADAgADeQADNQQ',
                'AgACAgIAAxkBAAIB62Z7tdjGlXuRKkKUPq4fpLppdsGJAAJf3DEbscXgSzTgC_7-E1x8AQADAgADeQADNQQ'
            ],
            'msg': text.MOBILE_PREVENTION_POINT_2_MNSK
        }
    ],
    'point_minsk_bus-3': [
        {
            'photo_ids': [
                'AgACAgIAAxkBAAIB-2Z7t19z1mI5sqvi9MFadyLY3QJ8AAJt3DEbscXgS7Pwi3NHw8L0AQADAgADeQADNQQ',
                'AgACAgIAAxkBAAIB_WZ7t2PI4sNIBsQa3UffkTurmnpfAAJu3DEbscXgSws0BrzUmRRQAQADAgADeQADNQQ',
                'AgACAgIAAxkBAAIB_2Z7t2fDF3Ly22zIo_KsasibzoDbAAJv3DEbscXgSz01qk_LHUVnAQADAgADeQADNQQ',
                'AgACAgIAAxkBAAICAWZ7t2wBdRkhjGghDKG4taN_tLvDAAJw3DEbscXgS1dBRVrT5WodAQADAgADeQADNQQ'
            ],
            'msg': text.MOBILE_PREVENTION_POINT_3_MNSK
        }
    ],
    'point_vitebsk_office-1': [
        {
            'photo_ids': [],
            'msg': text.STATIONARY_PREVENTION_CENTER_VTB_REVOLUTIONNAYA
        }
    ],
    'point_vitebsk_office-2': [
        {
            'photo_ids': [],
            'msg': text.SOCIAL_SUPPORT_CENTER_VTB_BERESTENYA
        }
    ],
    'point_pinsk_office-1': [
        {
            'photo_ids': [
                'AgACAgIAAxkBAAIBV2ZTHs_kEhYtQwiunSpvwJdyxXQ0AAIk2TEbiaGYSkdPRGQ8QxLmAQADAgADeQADNQQ',
                'AgACAgIAAxkBAAIBWWZTHtbtgx3XqWdvh3lSVzpqdX02AAIl2TEbiaGYSrL3B5Jw2hagAQADAgADeQADNQQ',
                'AgACAgIAAxkBAAIBW2ZTHtuLUQZJSfzheU7p9iDWnSg2AAIm2TEbiaGYSugWTY3RENKfAQADAgADeQADNQQ',
                'AgACAgIAAxkBAAIBXWZTHt_LIIobXBGY6eL0U04QZcGhAAIn2TEbiaGYSkHHWP-MaV9QAQADAgADeQADNQQ',
                'AgACAgIAAxkBAAIBX2ZTHugICVZKcAakA48nD67PzNJyAAIo2TEbiaGYSrw4rRWkrs_dAQADAgADeQADNQQ',
                'AgACAgIAAxkBAAIBYWZTHu7KPRoDb4JhYBe85U-HeiPOAAIp2TEbiaGYStF8YLH_EKHsAQADAgADeQADNQQ'
            ],
            'msg': text.STATIONARY_PREVENTION_CENTER_PINSK_SOVETSKAYA
        }
    ],
    'point_pinsk_bus-1': [
        {
            'photo_ids': [],
            'msg': text.MOBILE_PREVENTION_POINT_PINSK_SOVETSKAYA
        }
    ],
    'point_baranovichi_office-1': [
        {
            'photo_ids': [
                'AgACAgIAAxkBAAIBY2ZTH7wMkYNVJAMcuEarST_cJz9RAAIx2TEbiaGYSnf6MgUX_aUwAQADAgADeQADNQQ',
                'AgACAgIAAxkBAAIBZWZTH8EWRBJ9TzUKFF_o3-AAAcEdBwACMtkxG4mhmEoNEf_rh5WqbAEAAwIAA3kAAzUE',
                'AgACAgIAAxkBAAIBZ2ZTH8TKQET3XWKIMWpIQkZnXifzAAIz2TEbiaGYSjzQrGuHrQWCAQADAgADeQADNQQ'
            ],
            'msg': text.STATIONARY_PREVENTION_CENTER_BRNVCH_SOVETSKIY
        }
    ],
    'point_orsha_bus-1': [
        {
            'photo_ids': [],
            'msg': text.MOBILE_PREVENTION_POINT_ORSHA_NAVATOROV
        }
    ],
    'point_svetlogorsk_office-1': [
        {
            'photo_ids': [],
            'msg': text.STATIONARY_PREVENTION_CENTER_SVTGRSK_PERVOMAYSKIY
        }
    ],
}

# Словарь с фотографиями и текстом для сообщений по категориям наркотиков
drug_category_details = {
    'opioids_what-is-it': {
        'photo_ids': [
            'AgACAgIAAxkBAAIFXGcE45uL9l4N8cIL4JC9bEJsXEuMAALl3DEbT-IoSHW3QThRGAm8AQADAgADeQADNgQ'
        ],
        'msg': text.OPIOIDS_AND_OPIATES,
        'ikb': back_opioids_general_ikb
    },
    'opioids_work': {
        'photo_ids': [],
        'msg': text.OPIOIDS_WORK,
        'ikb': opioids_work_ikb
    },
    'opioids_naloxone': {
        'photo_ids': [
            'AgACAgIAAxkBAAIFYGcE46BdVO9DeLZ-oQEGkDcaTBDMAALn3DEbT-IoSAtEHAzoO1ClAQADAgADeQADNgQ',
        ],
        'msg': text.OPIOIDS_NALOXONE,
        'ikb': back_opioids_general_ikb
    },
    'opioids_naloxone2': {
        'photo_ids': [
            'AgACAgIAAxkBAAIFYGcE46BdVO9DeLZ-oQEGkDcaTBDMAALn3DEbT-IoSAtEHAzoO1ClAQADAgADeQADNgQ',
        ],
        'msg': text.OPIOIDS_NALOXONE,
        'ikb': back_opioids_work_ikb
    },
    'opioids_slr': {
        'photo_ids': [
            'AgACAgIAAxkBAAIFXmcE457TvYxRCQTgKzjFv4dS7eH3AALm3DEbT-IoSMGrWz2c3lYYAQADAgADeQADNgQ',
        ],
        'msg': text.OPIOIDS_SLR,
        'ikb': back_opioids_work_ikb
    },
    'opioids_use': {
        'photo_ids': [],
        'msg': text.OPIOIDS_HOW_USE,
        'ikb': opioids_how_use_ikb
    },
    'opioids_therapy': {
        'photo_ids': [],
        'msg': text.OPIOIDS_THERAPY,
        'ikb': back_opioids_general_ikb
    },
    'opioids_therapy2': {
        'photo_ids': [],
        'msg': text.OPIOIDS_THERAPY,
        'ikb': back_opioids_how_use_ikb
    },
    'opioids_risk-reduction': {
        'photo_ids': [],
        'msg': text.OPIOIDS_REDUCE_RISK,
        'ikb': back_opioids_overdose_ikb
    },
    'opioids_overdose-signs': {
        'photo_ids': [],
        'msg': text.OPIOIDS_OVERDOSE_SIGNS,
        'ikb': back_opioids_overdose_ikb
    },
    'opioids_person-not-react': {
        'photo_ids': [
            'AgACAgIAAxkBAAIFYmcE46Ml3bK3QLrVmX2M0MIERhYNAALo3DEbT-IoSG8slWCXluhgAQADAgADeAADNgQ'
        ],
        'msg': text.OPIOIDS_PERSON_NOT_REACT,
        'ikb': back_opioids_overdose_ikb
    },
    'opioids_first-aid': {
        'photo_ids': [
            'AgACAgIAAxkBAAIFZGcE46XXZoP0BNo4kqMhLIPT8ggKAALp3DEbT-IoSKUPqA2R34aXAQADAgADeQADNgQ'
        ],
        'msg': text.OPIOIDS_FIRST_AID,
        'ikb': opioids_first_aid_ikb
    },
    'opioids_naloxone3': {
        'photo_ids': [
            'AgACAgIAAxkBAAIFYGcE46BdVO9DeLZ-oQEGkDcaTBDMAALn3DEbT-IoSAtEHAzoO1ClAQADAgADeQADNgQ',
        ],
        'msg': text.OPIOIDS_NALOXONE,
        'ikb': back_opioids_firs_aid_ikb
    },
    'opioids_slr2': {
        'photo_ids': [
            'AgACAgIAAxkBAAIFXmcE457TvYxRCQTgKzjFv4dS7eH3AALm3DEbT-IoSMGrWz2c3lYYAQADAgADeQADNgQ',
        ],
        'msg': text.OPIOIDS_SLR,
        'ikb': back_opioids_firs_aid_ikb
    },
    'opioids_injection-site': {
        'photo_ids': [],
        'msg': text.OPIOIDS_INJECTION_SITE,
        'ikb': back_opioids_harm_reduction_ikb
    },
    'opioids_prepare-injection-site': {
        'photo_ids': [],
        'msg': text.OPIOIDS_PREPARE_IJECTION_SITE,
        'ikb': back_opioids_harm_reduction_ikb
    },
    'opioids_reduce-chances': {
        'photo_ids': [],
        'msg': text.OPIOIDS_REDUCE_CHANCES,
        'ikb': back_opioids_harm_reduction_ikb
    },
    'stimulants_what-is-it': {
        'photo_ids': ['AgACAgIAAxkBAAIHWGjbxy2J8GRx3tuxEy6GocbTte9LAALS9jEb2W3hShoznPIip5EPAQADAgADeQADNgQ'],
        'msg': text.STIMULANTS_WHAT_IS_IT,
        'ikb': back_stimulants_general_ikb
    },
    'stimulants_how-to-use': {
        'photo_ids': [],
        'msg': text.STIMULANTS_HOW_USE,
        'ikb': back_stimulants_general_ikb
    },
    'stimulants_side-effects': {
        'photo_ids': [],
        'msg': text.STIMULANTS_SIDE_EFFECTS,
        'ikb': back_stimulants_general_ikb
    },
    'cannabis_what-is-it': {
        'photo_ids': ['AgACAgIAAxkBAAILe2sRMTTRS9XHocFFVrukAcjgfZdxAAImJ2sbUxiJSNlbkBEtsqApAQADAgADeAADPQQ'],
        'msg': text.CANNABIS_WHAT_IS_IT,
        'ikb': back_cannabis_general_info_ikb
    },
    'cannabis_how-to-use': {
        'photo_ids': [],
        'msg': text.CANNABIS_HOW_TO_USE,
        'ikb': InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text='Когда употребление становится проблемой?',
                callback_data='cannabis_problem'
            )],
            *back_cannabis_general_info_ikb.inline_keyboard,
        ]),
    },
}

@router.message(F.photo)
async def img_handler(msg: Message) -> None:
    await msg.answer(text=msg.photo[-1].file_id)


@router.message(Command('start'))
async def cmd_start_handler(msg: Message) -> None:
    await msg.answer(text=text.WELCOME, reply_markup=get_start_ikb(msg.from_user.id))


@router.message(Command('statistic786'))
async def cmd_statistic_handler(msg: Message) -> None:
    await msg.answer()


@router.callback_query(
    F.data.in_({'prevention_points', 'online-services', 'outreach', 'harm_reduction', 'disclaimer', 'menu_news'}))
async def services_handler(cb_query: CallbackQuery) -> None:
    dt = cb_query.data
    back_start_ikb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text='Назад', callback_data='back_start')]])

    # === ОСОБЫЙ СЛУЧАЙ: НОВОСТИ ===
    if dt == 'menu_news':
        await cb_query.message.edit_text(
            text=current_news_text,
            reply_markup=back_start_ikb
        )
        return

    # === ОСТАЛЬНЫЕ ПУНКТЫ МЕНЮ ===
    menu = {
        'prevention_points': [text.CITY_SELECTION, cities_ikb],
        'online-services': [text.SERVICE_SELECTION, specialists_ikb],
        'outreach': [text.OUTREACH, outreach_ikb],
        'harm_reduction': [text.CATEGORY_SELECTION, drug_categories_ikb],
        'disclaimer': [text.DISCLAIMER, back_start_ikb]
    }
    txt_msg, ikb = menu[dt][0], menu[dt][1]
    await cb_query.message.edit_text(text=txt_msg, reply_markup=ikb)


@router.callback_query(F.data.in_({'opioids', 'stimulants', 'cannabis'}))
async def drug_categories_handler(cb_query: CallbackQuery) -> None:
    dt = cb_query.data

    drug_categories = {
        'opioids': [text.SECTION_SELECTION.format('Опиоиды. '), opioids_info_ikb],
        'stimulants': [text.SECTION_SELECTION.format('Стимуляторы. '), stimulants_info_ikb],
        'cannabis':[text.SECTION_SELECTION.format('Каннабис. '), cannabis_info_ikb]
    }
    txt_msg, ikb = drug_categories[dt][0], drug_categories[dt][1]

    await cb_query.message.edit_text(text=txt_msg, reply_markup=ikb)


@router.callback_query(F.data.in_({
    'cannabis_general-inf', 'cannabis_problem', 'cannabis_how-to-retire', 'cannabis_harm_reduction'
}))
async def cannabis_handler(cb_query: CallbackQuery) -> None:
    dt = cb_query.data
    cannabis = 'Каннабис. '

    specialist_btn = [
        InlineKeyboardButton(
            text='Связаться с наркологом',
            url='https://t.me/pozitivniynarkolog',
        )
    ]

    inf = {
        'cannabis_general-inf': [
            text.GENERAL_INFO.format(cannabis),
            cannabis_general_info_ikb,
            [],
        ],
        'cannabis_problem': [
            text.CANNABIS_PROBLEM,
            InlineKeyboardMarkup(inline_keyboard=[
                specialist_btn,
                *back_cannabis_info_ikb.inline_keyboard,
            ]),
            [],
        ],
        'cannabis_how-to-retire': [
            text.CANNABIS_HOW_TO_RETIRE,
            InlineKeyboardMarkup(inline_keyboard=[
                specialist_btn,
                *back_cannabis_info_ikb.inline_keyboard,
            ]),
            [],
        ],
        'cannabis_harm_reduction': [
            text.HARM_REDUCTION.format(cannabis) + text.CANNABIS_HARM_REDUCTION,
            back_cannabis_info_ikb,
            ['AgACAgIAAxkBAAILhGsRNaQSP_wNvLV47OCHy8HB8xn3AAI1J2sbUxiJSJrXaaWlCuWsAQADAgADeAADPQQ'],
        ],
    }

    msg_text, ikb, photo_ids = inf[dt]

    if photo_ids:
        try:
            await cb_query.message.delete()
        except TelegramBadRequest:
            pass
        await cb_query.message.answer_photo(
            photo=photo_ids[0],
            caption=msg_text,
            parse_mode='HTML',
            reply_markup=ikb,
        )
    else:
        try:
            await cb_query.message.edit_text(
                text=msg_text,
                parse_mode='HTML',
                reply_markup=ikb,
            )
        except TelegramBadRequest:
            try:
                await cb_query.message.delete()
            except TelegramBadRequest:
                pass
            await cb_query.message.answer(text=msg_text, reply_markup=ikb)


@router.callback_query(F.data.in_({
    'cannabis_what-is-it', 'cannabis_how-to-use', }))
async def cannabis_general_inf_handler(cb_query: CallbackQuery) -> None:
    dt = cb_query.data

    await cb_query.message.delete()

    drug_data = drug_category_details[dt]

    msg_text = drug_data['msg']
    photo_ids = drug_data['photo_ids']
    ikb = drug_data['ikb']
    if photo_ids:
        media = [InputMediaPhoto(media=photo_ids[0], caption=msg_text, parse_mode='HTML')]
        for photo_id in photo_ids[1:]:
            media.append(InputMediaPhoto(media=photo_id))
        await cb_query.bot.send_media_group(cb_query.from_user.id, media, )
        await cb_query.message.answer(text=text.SELECT_ACTION, reply_markup=ikb)
    else:
        await cb_query.message.answer(text=msg_text, reply_markup=ikb)


@router.callback_query(F.data.in_({
    'stimulants_general-inf', 'stimulants_harm_reduction', 'stimulants_overamping', 'stimulants_how-to-retire',
    'stimulants_de--escalation-techniques'
                                   }))
async def stimulants_handler(cb_query: CallbackQuery) -> None:
    dt = cb_query.data
    stimulants = 'Стимуляторы. '
    inf = {
        'stimulants_general-inf': [text.GENERAL_INFO.format(stimulants), stimulants_general_info_ikb],
        'stimulants_harm_reduction': [text.HARM_REDUCTION.format(stimulants) + text.STIMULANT_HARM_REDUCTION,
                                      back_stimulants_section_ikb],
        'stimulants_overamping': [text.STIMULANT_OVERAMPING, back_stimulants_section_ikb],
        'stimulants_how-to-retire': [text.STIMULANT_HOW_TO_RETIRE, back_stimulants_section_ikb],
        'stimulants_de--escalation-techniques': [text.STIMULANTS_DE_ESCALATION_TECHNIQUES, back_stimulants_section_ikb],
    }
    txt_msg, ikb = inf[dt][0], inf[dt][1]
    await cb_query.message.edit_text(text=txt_msg, reply_markup=ikb)


@router.callback_query(F.data.in_({
    'stimulants_what-is-it', 'stimulants_how-to-use', 'stimulants_side-effects'}))
async def stimulants_general_inf_handler(cb_query: CallbackQuery) -> None:
    dt = cb_query.data

    await cb_query.message.delete()

    # получаем текст и id изображения
    drug_data = drug_category_details[dt]

    msg_text = drug_data['msg']
    photo_ids = drug_data['photo_ids']
    ikb = drug_data['ikb']
    if photo_ids:
        media = [InputMediaPhoto(media=photo_ids[0], caption=msg_text, parse_mode='HTML')]
        for photo_id in photo_ids[1:]:
            media.append(InputMediaPhoto(media=photo_id))
        await cb_query.bot.send_media_group(cb_query.from_user.id, media, )
        await cb_query.message.answer(text=text.SELECT_ACTION, reply_markup=ikb)
    else:
        await cb_query.message.answer(text=msg_text, reply_markup=ikb)


@router.callback_query(F.data.in_({
    'opioids_general-inf', 'opioids_overdose', 'opioids_harm_reduction'
                                   }))
async def opioids_handler(cb_query: CallbackQuery) -> None:
    dt = cb_query.data
    opioids = 'Опиоиды. '
    inf = {
        'opioids_general-inf': [text.GENERAL_INFO.format(opioids), opioids_general_inf_ikb],
        'opioids_overdose': [text.OVERDOSE.format(opioids), opioids_overdose_ikb],
        'opioids_harm_reduction': [text.HARM_REDUCTION.format(opioids), opioids_harm_reduction_ikb],
    }
    txt_msg, ikb = inf[dt][0], inf[dt][1]
    await cb_query.message.edit_text(text=txt_msg, reply_markup=ikb)


@router.callback_query(F.data.in_({
    'opioids_what-is-it', 'opioids_work', 'opioids_naloxone', 'opioids_naloxone2', 'opioids_use', 'opioids_therapy',
    'opioids_therapy2', 'opioids_slr', 'opioids_risk-reduction', 'opioids_overdose-signs', 'opioids_person-not-react',
    'opioids_first-aid', 'opioids_naloxone3', 'opioids_slr2', 'opioids_injection-site',
    'opioids_prepare-injection-site', 'opioids_reduce-chances'
}))
async def opioid_general_inf_handler(cb_query: CallbackQuery) -> None:
    dt = cb_query.data

    await cb_query.message.delete()

    # получаем текст и id изображения
    drug_data = drug_category_details[dt]

    msg_text = drug_data['msg']
    photo_ids = drug_data['photo_ids']
    ikb = drug_data['ikb']
    if photo_ids:
        media = [InputMediaPhoto(media=photo_ids[0], caption=msg_text, parse_mode='HTML')]
        for photo_id in photo_ids[1:]:
            media.append(InputMediaPhoto(media=photo_id))
        await cb_query.bot.send_media_group(cb_query.from_user.id, media, )
        await cb_query.message.answer(text=text.SELECT_ACTION, reply_markup=ikb)
    else:
        await cb_query.message.answer(text=msg_text, reply_markup=ikb)


@router.callback_query(F.data.startswith('continue'))
@router.callback_query(F.data.startswith('city'))
async def cities_handler(cb_query: CallbackQuery) -> None:
    city = cb_query.data.split("_")[1]
    ikb_dict = {
        'minsk': minsk_ikb,
        'vitebsk': vitebsk_ikb,
        'pinsk': pinsk_ikb,
        'orsha': orsha_ikb,
        'baranovichi': baranovichi_ikb,
        'svetlogorsk': svetlogorsk_ikb
    }
    ikb = ikb_dict[city]
    await cb_query.message.edit_text(text=text.POINT_SELECTION, reply_markup=ikb)


@router.callback_query(F.data.startswith('back'))
async def back_handler(cb_query: CallbackQuery) -> None:
    cb_data = cb_query.data.split("_")[1]

    data = {
        'cities': [text.CITY_SELECTION, cities_ikb],
        'start': [text.WELCOME, get_start_ikb(cb_query.from_user.id)],
        'drug-categories': [text.CATEGORY_SELECTION, drug_categories_ikb],
        'opioids-info': [text.SECTION_SELECTION.format('Опиоиды. '), opioids_info_ikb],
        'opioids-work': [text.OPIOIDS_WORK, opioids_work_ikb],
        'opioids-how-use': [text.OPIOIDS_HOW_USE, opioids_how_use_ikb],
        'opioids-general-inf': [text.GENERAL_INFO.format('Опиоиды. '), opioids_general_inf_ikb],
        'stimulants-section-inf': [text.SECTION_SELECTION.format('Стимуляторы. '), stimulants_info_ikb],
        'stimulants-general-inf': [text.GENERAL_INFO.format('Стимуляторы. '), stimulants_general_info_ikb],
        'cannabis-inf': [text.SECTION_SELECTION.format('Каннабис. '), cannabis_info_ikb],
        'cannabis-general-inf': [text.GENERAL_INFO.format('Каннабис. '), cannabis_general_info_ikb],
    }
    msg_text, ikb = data[cb_data][0], data[cb_data][1]
    await cb_query.message.edit_text(text=msg_text, reply_markup=ikb)


@router.callback_query(F.data.startswith('point'))
async def city_point_handler(cb_query: CallbackQuery) -> None:
    city = cb_query.data.split("_")[1]
    point_data = point_detail[cb_query.data]

    ikb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text='Да', callback_data=f'continue_{city}')]
    ])

    await cb_query.message.delete()

    for item in point_data:
        photo_ids = item['photo_ids']
        msg_text = item['msg']

        if photo_ids:
            media = [InputMediaPhoto(media=photo_ids[0], caption=msg_text)]
            for photo_id in photo_ids[1:]:
                media.append(InputMediaPhoto(media=photo_id))
            await cb_query.bot.send_media_group(cb_query.from_user.id, media, )
        else:
            await cb_query.message.answer(text=msg_text)
    await cb_query.message.answer(text=text.CONTINUE, reply_markup=ikb)


@router.callback_query(F.data == 'admin_edit_news')
async def admin_edit_news(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer('⛔ Доступ запрещён', show_alert=True)
        return

    await callback.answer()
    await callback.message.edit_text(
        text="📝 <b>Отправь новый текст новостей</b>\n\n"
             "Можно использовать <b>HTML-разметку</b>, ссылки и эмодзи.\n"
             "После отправки — текст сохранится.\n\n"
             "⬅️ Если передумал — нажми «Отмена»",
        parse_mode='HTML',
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text='❌ Отмена', callback_data='back_start')]
        ])
    )
    await state.set_state(AdminStates.waiting_for_news)


@router.message(AdminStates.waiting_for_news, F.text)
async def receive_new_news(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer('⛔ Доступ запрещён')
        return

    # Обновляем глобальную переменную
    save_news_text(message.text)

    await state.clear()

    await message.answer(
        text="✅ <b>Новости успешно обновлены!</b>",
        parse_mode='HTML',
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text='🔙 В меню', callback_data='back_start')]
        ])
    )


@router.message(AdminStates.waiting_for_news)
async def receive_non_text(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        return
    await message.answer(
        text="⚠️ Пожалуйста, отправь <b>текст</b> (не фото, не файл).",
        parse_mode='HTML'
    )


async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL, secret_token=WEBHOOK_SECRET)
    logging.info('Bot starting successfully!')


def main() -> None:
    # Dispatcher is a root router
    dp = Dispatcher()
    # ... and all other routers should be attached to Dispatcher
    dp.include_router(router)

    # Register startup hook to initialize webhook
    dp.startup.register(on_startup)

    # Initialize Bot instance with default bot properties which will be passed to all API calls
    # bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    bot = Bot(token=API_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

    # Create aiohttp.web.Application instance
    app = web.Application()

    # Create an instance of request handler,
    # aiogram has few implementations for different cases of usage
    # In this example we use SimpleRequestHandler which is designed to handle simple cases
    webhook_requests_handler = SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=WEBHOOK_SECRET,
    )
    # Register webhook handler on application
    webhook_requests_handler.register(app, path=WEBHOOK_PATH)

    # Mount dispatcher startup and shutdown hooks to aiohttp application
    setup_application(app, dp, bot=bot)

    # And finally start webserver
    web.run_app(app, host=WEBAPP_HOST, port=WEB_SERVER_PORT)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    main()
