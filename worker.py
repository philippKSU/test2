import pika
import requests
import json
import os

API_URL = os.getenv('API_URL')  # Будет http://your-fastapi.onrender.com или internal
RABBITMQ_URL = os.getenv('RABBITMQ_URL')
TOKEN = os.getenv('TELEGRAM_TOKEN')

def send_to_telegram(chat_id, text):
    url = f'https://api.telegram.org/bot{TOKEN}/sendMessage'
    data  = {'chat_id': chat_id, 'text': text}
    requests.post(url, json = data)


def callback(ch, method, properties, body):
    try:
        data = json.loads(body)
        city = data['city']
        chat_id = data['chat_id']
        response = requests.get(f'{API_URL}/get_weather?city={city}')
        if 'error' in response.json():
            send_to_telegram(chat_id, response.json()['error'])
        else:
            weather = response.json()
            text = f'погода в {weather['city']}: {weather['temp']}°C, {weather['description']}, влажность{weather['humidity']}%'
            send_to_telegram(chat_id, text)
    except Exception as e:
        print(f'ошибка: {e}')
    ch.basic_ack(delivery_tag = method.delivery_tag)

def callback_forecast(ch, method, properties, body):
    try:
        data = json.loads(body)
        city = data['city']
        chat_id = data['chat_id']
        
        response = requests.get(f'{API_URL}/get_forecast?city={city}')
        
        print(f"DEBUG: Status code from FastAPI: {response.status_code}")  
        print(f"DEBUG: Response text: {response.text[:200]}")  
        
        if response.status_code != 200:
            send_to_telegram(chat_id, f"Ошибка от сервера: {response.status_code} - {response.text}")
            return
        
        forecast_data = response.json()
        
        if 'error' in forecast_data:
            send_to_telegram(chat_id, forecast_data['error'])
            return
        elif 'detail' in forecast_data and 'error' in forecast_data['detail']:  # Если HTTPException
            send_to_telegram(chat_id, forecast_data['detail']['error'])
            return
        else:
            text = f"Прогноз погоды в {forecast_data['city']} на 5 дней:\n\n"
            for day in forecast_data['forecast']:
                text += (f"{day['date']}: {day['min_temp']}..{day['max_temp']}°C, "
                         f"{day['description']}, влажность ~{day['avg_humidity']}%\n")
            send_to_telegram(chat_id, text)
    
    except json.JSONDecodeError as je:
        print(f"Ошибка парсинга JSON: {je}")
        send_to_telegram(chat_id, "Ошибка: сервер вернул невалидные данные 😔")
    except Exception as e:
        print(f"Ошибка в forecast: {e}")
        send_to_telegram(chat_id, "Произошла ошибка при получении прогноза 😔")
    
    finally:
        if method:
            ch.basic_ack(delivery_tag=method.delivery_tag)


connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
channel = connection.channel()
channel.queue_declare(queue='forecast')  # Обязательно объявляем очередь
channel.basic_consume(queue='forecast', on_message_callback=callback_forecast)
channel.queue_declare(queue='weather')
channel.basic_consume(queue='weather', on_message_callback=callback)
print('worker запущен....')
channel.start_consuming()