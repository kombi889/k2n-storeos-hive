from django.urls import re_path
from db_models.consumers import StoreEventConsumer

websocket_urlpatterns = [
    re_path(r'ws/storeos/events/$', StoreEventConsumer.as_asgi()),
]
