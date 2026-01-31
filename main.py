from fastapi import FastAPI, HTTPException
import requests
import time
from datetime import datetime
from collections import defaultdict
import os  

app = FastAPI()

API_KEY_WEATHER = os.getenv('API_KEY_WEATHER')  

@app.get('/get_weather')
async def get_weather(city: str):
    url = f'http://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY_WEATHER}&units=metric&lang=ru'
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json()
        return {
            'city': data['name'],
            'temp': data['main']['temp'],
            'description': data['weather'][0]['description'],
            'humidity': data['main']['humidity']
        }
    else:
        return {'error': 'город не найден или ошибка API'}

@app.get('/get_forecast')
async def get_forecast(city: str):
    try:
        url = f'http://api.openweathermap.org/data/2.5/forecast?q={city}&appid={API_KEY_WEATHER}&units=metric&lang=ru'
        response = requests.get(url)
        if response.status_code != 200:
            raise ValueError(f'OpenWeather API error: {response.status_code} - {response.text}')

        data = response.json()
        current_unix = int(time.time())
        future_list = [item for item in data['list'] if item['dt'] > current_unix]

        if not future_list:
            return {'error': 'нет доступного прогноза на будущее'}
        daily = defaultdict(lambda: {'temps': [], 'descs': [], 'hums': []})
        for item in future_list:
            dt = datetime.fromtimestamp(item['dt'])
            date_key = dt.strftime('%Y-%m-%d')
            daily[date_key]['temps'].append(item['main']['temp'])
            daily[date_key]['descs'].append(item['weather'][0]['description'])
            daily[date_key]['hums'].append(item['main']['humidity'])

        forecast = []
        sorted_days = sorted(daily.keys())[:5]
        for date_key in sorted_days:
            info = daily[date_key]
            if not info['temps']:
                continue
            min_temp = min(info['temps'])
            max_temp = max(info['temps'])
            avg_hum = sum(info['hums']) / len(info['hums'])
            main_desc = max(set(info['descs']), key=info['descs'].count)
            forecast.append({
                'date': date_key,
                'min_temp': min_temp,
                'max_temp': max_temp,
                'description': main_desc.capitalize(),
                'avg_humidity': round(avg_hum)  # Правильный ключ!
            })
        return {'city': data['city']['name'], 'forecast': forecast}
    except Exception as e:
        raise HTTPException(status_code=500, detail={"error": f"Внутренняя ошибка: {str(e)}"})