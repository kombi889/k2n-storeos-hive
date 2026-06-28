import json
from typing import List, Dict, Any
from decimal import Decimal
from django.shortcuts import get_object_or_404
from ninja import NinjaAPI, Schema, UploadedFile, Form
from db_models.models import Order, OrderItem, CameraSnapshot, DeviceState, EventLog

api = NinjaAPI(title="K2N StoreOS API", version="1.0.0")

# --- Schemas ---

class OrderItemSchema(Schema):
    item_name: str
    quantity: int
    price: float

class CreateOrderSchema(Schema):
    items: List[OrderItemSchema]

class OrderResponseSchema(Schema):
    id: int
    created_at: str
    status: str
    total_price: float
    items: List[Dict[str, Any]]

class DeviceStateSchema(Schema):
    device_name: str
    status: str
    telemetry: Dict[str, Any] = {}

class DeviceStateResponseSchema(Schema):
    device_name: str
    status: str
    telemetry: Dict[str, Any]
    updated_at: str

class SnapshotResponseSchema(Schema):
    id: int
    camera_id: int
    timestamp: str
    image_url: str
    vlm_analysis: Dict[str, Any]

# --- Routes ---

@api.post("/orders", response=OrderResponseSchema)
def create_order(request, data: CreateOrderSchema):
    total = Decimal(0.0)
    order = Order.objects.create(status='pending')
    
    order_items = []
    for item in data.items:
        item_total = Decimal(item.price) * item.quantity
        total += item_total
        OrderItem.objects.create(
            order=order,
            item_name=item.item_name,
            quantity=item.quantity,
            price=Decimal(item.price)
        )
    
    order.total_price = total
    order.save()
    
    # Log event
    EventLog.objects.create(
        level='info',
        source='api',
        message=f"Created Order #{order.id} with total price {total}"
    )
    
    # Format response
    items_data = [{"item_name": i.item_name, "quantity": i.quantity, "price": float(i.price)} for i in order.items.all()]
    return {
        "id": order.id,
        "created_at": order.created_at.isoformat(),
        "status": order.status,
        "total_price": float(order.total_price),
        "items": items_data
    }

@api.get("/orders/{order_id}", response=OrderResponseSchema)
def get_order(request, order_id: int):
    order = get_object_or_404(Order, id=order_id)
    items_data = [{"item_name": i.item_name, "quantity": i.quantity, "price": float(i.price)} for i in order.items.all()]
    return {
        "id": order.id,
        "created_at": order.created_at.isoformat(),
        "status": order.status,
        "total_price": float(order.total_price),
        "items": items_data
    }

@api.post("/snapshots", response=SnapshotResponseSchema)
def upload_snapshot(
    request, 
    camera_id: int = Form(...), 
    vlm_analysis_str: str = Form("{}"), 
    image_file: UploadedFile = Form(...)
):
    try:
        analysis_data = json.loads(vlm_analysis_str)
    except json.JSONDecodeError:
        analysis_data = {"error": "Invalid JSON format for vlm_analysis_str"}

    snapshot = CameraSnapshot.objects.create(
        camera_id=camera_id,
        image_file=image_file,
        vlm_analysis=analysis_data
    )

    EventLog.objects.create(
        level='info',
        source='VisionAgent',
        message=f"Uploaded snapshot for camera {camera_id} - analysis: {vlm_analysis_str}"
    )

    return {
        "id": snapshot.id,
        "camera_id": snapshot.camera_id,
        "timestamp": snapshot.timestamp.isoformat(),
        "image_url": snapshot.image_file.url,
        "vlm_analysis": snapshot.vlm_analysis
    }

@api.get("/snapshots", response=List[SnapshotResponseSchema])
def list_snapshots(request):
    snapshots = CameraSnapshot.objects.all()[:50]
    result = []
    for snapshot in snapshots:
        result.append({
            "id": snapshot.id,
            "camera_id": snapshot.camera_id,
            "timestamp": snapshot.timestamp.isoformat(),
            "image_url": snapshot.image_file.url if snapshot.image_file else "",
            "vlm_analysis": snapshot.vlm_analysis
        })
    return result

@api.post("/devices/status", response=DeviceStateResponseSchema)
def update_device_status(request, data: DeviceStateSchema):
    state, created = DeviceState.objects.get_or_create(
        device_name=data.device_name,
        defaults={"status": data.status, "telemetry": data.telemetry}
    )
    if not created:
        state.status = data.status
        state.telemetry = data.telemetry
        state.save()

    # Log device change
    EventLog.objects.create(
        level='info',
        source='DeviceAgent',
        message=f"Device '{data.device_name}' status changed to '{data.status}'"
    )

    return {
        "device_name": state.device_name,
        "status": state.status,
        "telemetry": state.telemetry,
        "updated_at": state.updated_at.isoformat()
    }
