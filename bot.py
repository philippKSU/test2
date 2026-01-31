import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
import pika
import json
import os

RABBITMQ_URL = os.getenv('RABBITMQ_URL')
TOKEN = os.getenv('TELEGRAM_TOKEN')

bot = Bot(token = TOKEN)
dp = Dispatcher()

@dp.message(Command('weather'))
async def get_weather(message: types.Message):
    parts = message.text.split(maxsplit = 1)
    if len(parts) < 2:
        await message.reply('укажите город, например: /weather Москва')
        return
    city = parts[1]
    chat_id = message.chat.id
    connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
    channel = connection.channel()
    channel.queue_declare(queue="weather")
    body = json.dumps({'city': city, 'chat_id': chat_id})
    channel.basic_publish(exchange="", routing_key='weather', body = body)
    connection.close()
    await message.reply('запрос на погоду в обработке')

@dp.message(Command('forecast'))
async def get_forecast(message: types.Message):
    parts = message.text.split(maxsplit = 1)
    if len(parts) < 2:
        await message.reply('укажите город, например: /forecast Москва')
        return
    city = parts[1].strip()
    chat_id = message.chat.id
    connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
    channel = connection.channel()
    channel.queue_declare(queue="forecast")
    body = json.dumps({'city': city, 'chat_id': chat_id})
    channel.basic_publish(exchange="", routing_key='forecast', body = body)
    connection.close()
    await message.reply('запрос на прогноз в обработке')

async def main():
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())