import os
import requests
from datetime import datetime
from .base import BaseAgent


class ContextAgent(BaseAgent):
    """
    🐝🌤 일벌 센서 — 날짜/시간/날씨/계절 정보를 수집하여 다른 에이전트에 제공합니다.
    """

    def __init__(self):
        super().__init__(name="ContextAgent", system_prompt="")
        self.weather_api_key = os.getenv('OPENWEATHER_API_KEY', '')
        self.city = os.getenv('WEATHER_CITY', 'Seoul')

    def run(self, input_data: str = None, *args, **kwargs) -> dict:
        return self.get_context()

    def get_context(self) -> dict:
        now = datetime.now()

        # Time period classification
        hour = now.hour
        if hour < 6:
            time_period = "새벽"
        elif hour < 11:
            time_period = "아침"
        elif hour < 14:
            time_period = "점심"
        elif hour < 17:
            time_period = "오후"
        elif hour < 21:
            time_period = "저녁"
        else:
            time_period = "밤"

        # Day of week (Korean)
        days_kr = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
        day_of_week = days_kr[now.weekday()]
        is_weekend = now.weekday() >= 5

        # Season
        month = now.month
        if month in [3, 4, 5]:
            season = "봄"
        elif month in [6, 7, 8]:
            season = "여름"
        elif month in [9, 10, 11]:
            season = "가을"
        else:
            season = "겨울"

        # Weather (API or fallback)
        weather_data = self._fetch_weather()

        # Temperature range classification
        temp = weather_data.get("temperature", 20)
        if temp >= 28:
            temp_range = "high"
        elif temp <= 5:
            temp_range = "low"
        else:
            temp_range = "mid"

        context = {
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M"),
            "day_of_week": day_of_week,
            "is_weekend": is_weekend,
            "time_period": time_period,
            "season": season,
            "weather": weather_data.get("weather", "맑음"),
            "weather_icon": weather_data.get("icon", "☀️"),
            "temperature": temp,
            "humidity": weather_data.get("humidity", 50),
            "temp_range": temp_range,
            "summary": f"{temp}°C {weather_data.get('weather', '맑음')} {season} {day_of_week} {time_period}",
        }
        return context

    def _fetch_weather(self) -> dict:
        """OpenWeatherMap API로 현재 날씨를 가져오거나 fallback 반환"""
        if not self.weather_api_key:
            return self._fallback_weather()

        try:
            url = f"https://api.openweathermap.org/data/2.5/weather?q={self.city}&appid={self.weather_api_key}&units=metric&lang=kr"
            resp = requests.get(url, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                weather_desc = data['weather'][0]['description']
                icon = self._weather_to_emoji(data['weather'][0]['main'])
                return {
                    "weather": weather_desc,
                    "icon": icon,
                    "temperature": round(data['main']['temp']),
                    "humidity": data['main']['humidity'],
                }
        except Exception as e:
            print(f"[ContextAgent] Weather API failed: {e}")

        return self._fallback_weather()

    def _fallback_weather(self) -> dict:
        """API 실패 시 계절 기반 기본 날씨 반환"""
        month = datetime.now().month
        if month in [6, 7, 8]:
            return {"weather": "맑음", "icon": "☀️", "temperature": 28, "humidity": 65}
        elif month in [12, 1, 2]:
            return {"weather": "맑음", "icon": "❄️", "temperature": -2, "humidity": 35}
        elif month in [3, 4, 5]:
            return {"weather": "맑음", "icon": "🌸", "temperature": 15, "humidity": 45}
        else:
            return {"weather": "맑음", "icon": "🍂", "temperature": 18, "humidity": 50}

    def _weather_to_emoji(self, weather_main: str) -> str:
        emoji_map = {
            "Clear": "☀️", "Clouds": "☁️", "Rain": "🌧",
            "Drizzle": "🌦", "Thunderstorm": "⛈", "Snow": "🌨",
            "Mist": "🌫", "Fog": "🌫", "Haze": "🌫",
        }
        return emoji_map.get(weather_main, "🌤")
