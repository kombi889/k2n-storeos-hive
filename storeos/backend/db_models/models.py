import os
from django.db import models
from django.utils import timezone

def snapshot_upload_path(instance, filename):
    """
    Generates directory path for uploading snapshots.
    Organizes images by Date and Hour: media/snapshots/YYYY/MM/DD/HH/camera_<id>_<timestamp>.<ext>
    """
    now = timezone.now()
    ext = filename.split('.')[-1]
    new_filename = f"camera_{instance.camera_id}_{now.strftime('%M%S')}.{ext}"
    return os.path.join('snapshots', now.strftime('%Y/%m/%d/%H'), new_filename)


class CameraSnapshot(models.Model):
    camera_id = models.IntegerField(help_text="카메라 고유 ID")
    timestamp = models.DateTimeField(default=timezone.now, help_text="촬영 일시")
    image_file = models.ImageField(upload_to=snapshot_upload_path, help_text="스냅샷 이미지 파일")
    vlm_analysis = models.JSONField(default=dict, blank=True, help_text="VLM 분석 결과 (JSON)")

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"Camera {self.camera_id} Snapshot @ {self.timestamp}"


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', '대기 중'),
        ('preparing', '제조 중'),
        ('ready', '제조 완료'),
        ('completed', '수령 완료'),
        ('cancelled', '주문 취소'),
    ]
    created_at = models.DateTimeField(default=timezone.now, help_text="주문 생성 시간")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', help_text="주문 상태")
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="총 주문 금액")

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Order #{self.id} ({self.get_status_display()})"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    item_name = models.CharField(max_length=100, help_text="메뉴 명")
    quantity = models.PositiveIntegerField(default=1, help_text="수량")
    price = models.DecimalField(max_digits=10, decimal_places=2, help_text="단가")

    def __str__(self):
        return f"{self.item_name} x {self.quantity} (Order #{self.order.id})"


class DeviceState(models.Model):
    device_name = models.CharField(max_length=50, unique=True, help_text="기기 이름 (예: coffee_machine)")
    status = models.CharField(max_length=50, default='idle', help_text="기기 현재 동작 상태 (예: idle, brewing, error)")
    telemetry = models.JSONField(default=dict, blank=True, help_text="기기 세부 센서/진행 데이터 (JSON)")
    updated_at = models.DateTimeField(auto_now=True, help_text="최종 업데이트 시간")

    def __str__(self):
        return f"{self.device_name} ({self.status})"


class EventLog(models.Model):
    LEVEL_CHOICES = [
        ('info', 'INFO'),
        ('warning', 'WARNING'),
        ('error', 'ERROR'),
    ]
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES, default='info')
    source = models.CharField(max_length=50, help_text="로그 발생 주체 (예: VisionAgent, Orchestrator)")
    message = models.TextField(help_text="로그 본문")
    created_at = models.DateTimeField(default=timezone.now, help_text="발생 시간")

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.level.upper()}] {self.source}: {self.message[:50]}"

