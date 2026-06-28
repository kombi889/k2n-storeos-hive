# K2N StoreOS Hive — Café Menu Data

MENU_ITEMS = [
    {
        "id": 1,
        "name": "아메리카노",
        "name_en": "Americano",
        "price": 3000,
        "category": "coffee",
        "description": "깊고 진한 에스프레소에 물을 더한 클래식 커피",
        "emoji": "☕",
        "tags": ["클래식", "기본", "인기"],
        "temperature_options": ["HOT", "ICE"],
    },
    {
        "id": 2,
        "name": "카페라떼",
        "name_en": "Cafe Latte",
        "price": 4000,
        "category": "coffee",
        "description": "부드러운 우유와 에스프레소의 조화",
        "emoji": "🥛",
        "tags": ["부드러운", "우유", "인기"],
        "temperature_options": ["HOT", "ICE"],
    },
    {
        "id": 3,
        "name": "에스프레소",
        "name_en": "Espresso",
        "price": 2500,
        "category": "coffee",
        "description": "강렬하고 진한 에스프레소 원샷",
        "emoji": "⚡",
        "tags": ["진한", "강렬", "클래식"],
        "temperature_options": ["HOT"],
    },
    {
        "id": 4,
        "name": "바닐라라떼",
        "name_en": "Vanilla Latte",
        "price": 4500,
        "category": "coffee",
        "description": "달콤한 바닐라 시럽이 들어간 라떼",
        "emoji": "🍦",
        "tags": ["달콤", "바닐라", "디저트"],
        "temperature_options": ["HOT", "ICE"],
    },
    {
        "id": 5,
        "name": "카푸치노",
        "name_en": "Cappuccino",
        "price": 4000,
        "category": "coffee",
        "description": "풍성한 우유 거품이 올라간 에스프레소",
        "emoji": "☁️",
        "tags": ["거품", "부드러운", "클래식"],
        "temperature_options": ["HOT"],
    },
]

# Context-based recommendation rules (used by CustomerAgent fallback)
RECOMMENDATION_RULES = {
    # (season, temperature_range, time_period) → recommended menu IDs + reason
    "여름_high_아침": {"ids": [1], "temp": "ICE", "reason": "무더운 여름 아침엔 시원한 아이스 아메리카노로 상쾌하게 시작하세요!"},
    "여름_high_오후": {"ids": [2, 4], "temp": "ICE", "reason": "더운 오후엔 시원한 아이스 라떼가 딱이에요!"},
    "여름_mid_아침": {"ids": [1], "temp": "ICE", "reason": "화창한 아침, 아이스 아메리카노 한 잔 어떠세요?"},
    "겨울_low_아침": {"ids": [2, 5], "temp": "HOT", "reason": "추운 겨울 아침엔 따뜻한 라떼로 몸을 녹이세요!"},
    "겨울_low_오후": {"ids": [4], "temp": "HOT", "reason": "쌀쌀한 오후엔 달콤한 바닐라라떼를 추천합니다!"},
    "봄_mid_아침": {"ids": [1, 5], "temp": "HOT", "reason": "포근한 봄 아침, 카푸치노의 부드러운 거품을 즐겨보세요!"},
    "가을_mid_오후": {"ids": [2, 4], "temp": "HOT", "reason": "가을 오후엔 따뜻한 라떼 한 잔의 여유를 즐겨보세요!"},
}

# Store facility info (for info_request responses)
STORE_INFO = {
    "wifi_ssid": "HiveCafe_5G",
    "wifi_password": "bee2026!",
    "seats": {
        "1번": {"type": "2인석", "features": ["창가"], "has_outlet": False},
        "2번": {"type": "4인석", "features": ["벽쪽"], "has_outlet": True},
        "3번": {"type": "2인석", "features": ["창가"], "has_outlet": False},
        "4번": {"type": "소파석", "features": ["안쪽", "조용"], "has_outlet": False},
        "5번": {"type": "1인석", "features": ["바 카운터"], "has_outlet": True},
        "6번": {"type": "4인석", "features": ["중앙"], "has_outlet": False},
        "7번": {"type": "2인석", "features": ["벽쪽", "창가"], "has_outlet": True},
    },
    "restroom": "매장 안쪽 왼편에 위치해 있습니다",
    "parking": "건물 지하 1층 주차장 이용 가능 (1시간 무료)",
}
