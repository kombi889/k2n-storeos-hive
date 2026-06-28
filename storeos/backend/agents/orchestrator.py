from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from db_models.models import EventLog, DeviceState
from .customer import CustomerAgent
from .vision import VisionAgent

class MainOrchestrator:
    def __init__(self):
        self.customer_agent = CustomerAgent()
        self.vision_agent = VisionAgent()
        self.channel_layer = get_channel_layer()

    def broadcast(self, event_type: str, payload: dict):
        """
        Sends real-time payloads to all connected WebSocket clients.
        """
        if self.channel_layer:
            try:
                async_to_sync(self.channel_layer.group_send)(
                    'store_events',
                    {
                        'type': 'store_message',
                        'data': {
                            'event': event_type,
                            'payload': payload
                        }
                    }
                )
            except Exception as e:
                print(f"[Orchestrator] Failed to broadcast WebSocket event: {e}")
        else:
            print("[Orchestrator] Channel layer not initialized. Skipping broadcast.")

    def handle_customer_order(self, order_text: str) -> dict:
        """
        Processes customer natural language text and updates the system.
        """
        # Log entry
        EventLog.objects.create(
            level='info',
            source='Orchestrator',
            message=f"Received order text: '{order_text}'"
        )
        self.broadcast("order_received", {"text": order_text})

        # Ask CustomerAgent to parse order
        parsed_order = self.customer_agent.run(order_text)
        
        # Dispatch parsed order status
        self.broadcast("order_parsed", parsed_order)
        
        # Return parsed JSON for API response
        return parsed_order

    def handle_camera_frame(self, camera_id: int, image_path: str) -> dict:
        """
        Processes camera snapshot using VLM.
        """
        EventLog.objects.create(
            level='info',
            source='Orchestrator',
            message=f"Analyzing snapshot from camera {camera_id} at '{image_path}'"
        )
        
        # Ask VisionAgent to analyze image
        analysis_result = self.vision_agent.run(image_path)
        
        # Log to Database if messy or security risk detected
        if analysis_result.get('messy_detected'):
            EventLog.objects.create(
                level='warning',
                source='VisionAgent',
                message=f"Messy space detected: {analysis_result.get('messy_details')}"
            )
            # Broadcast warning to admin
            self.broadcast("messy_alert", analysis_result)
            
        if analysis_result.get('security_alert'):
            EventLog.objects.create(
                level='error',
                source='VisionAgent',
                message=f"Security alert: {analysis_result.get('security_details')}"
            )
            self.broadcast("security_alert", analysis_result)

        # Update Shared Memory / Dashboard state
        self.broadcast("vision_update", {
            "camera_id": camera_id,
            "analysis": analysis_result
        })

        return analysis_result

    def trigger_device_action(self, device_name: str, action: str, details: dict = None) -> bool:
        """
        Requests Device Agent action.
        """
        # Save change in Shared Memory
        state, _ = DeviceState.objects.get_or_create(device_name=device_name)
        state.status = action
        if details:
            state.telemetry.update(details)
        state.save()

        # Log
        EventLog.objects.create(
            level='info',
            source='Orchestrator',
            message=f"Device '{device_name}' action triggered: '{action}'"
        )
        
        # Broadcast status update
        self.broadcast("device_status_changed", {
            "device_name": device_name,
            "status": action,
            "telemetry": state.telemetry
        })
        
        return True
