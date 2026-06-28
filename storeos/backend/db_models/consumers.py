import json
from channels.generic.websocket import AsyncWebsocketConsumer

class StoreEventConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_group_name = 'store_events'

        # Join group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()
        
        # Send initial success confirmation
        await self.send(text_data=json.dumps({
            'type': 'connection_established',
            'message': 'Connected to StoreOS Event Channel'
        }))

    async def disconnect(self, close_code):
        # Leave group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    # Receive message from WebSocket (from client)
    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Invalid JSON data received'
            }))
            return

        # Echo or handle incoming request (e.g., client requests device action)
        message_type = data.get('type', 'unknown')
        
        # We can echo it back to the whole group
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'store_message',
                'sender': self.channel_name,
                'data': data
            }
        )

    # Receive message from room group (broadcast to websocket clients)
    async def store_message(self, event):
        data = event['data']
        # Send message to WebSocket
        await self.send(text_data=json.dumps(data))
