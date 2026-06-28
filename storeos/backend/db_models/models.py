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


class EventType(models.Model):
    code = models.CharField(max_length=50, unique=True, help_text="이벤트 고유 코드 (예: LLM_INFERENCE, SYSTEM_ERROR)")
    name = models.CharField(max_length=100, help_text="이벤트 명칭")
    description = models.TextField(blank=True, help_text="이벤트 설명")

    class Meta:
        db_table = 'hive_event_type'
        
    def __str__(self):
        return self.name

class SystemEventLog(models.Model):
    event_type = models.ForeignKey(EventType, on_delete=models.PROTECT, help_text="이벤트 종류")
    component = models.CharField(max_length=50, db_index=True, help_text="발생 컴포넌트 (예: CustomerAgent, Orchestrator)")
    session_id = models.CharField(max_length=100, blank=True, null=True, db_index=True, help_text="관련 세션/트랜잭션 ID")
    level = models.CharField(max_length=20, choices=[('DEBUG', 'Debug'), ('INFO', 'Info'), ('WARNING', 'Warning'), ('ERROR', 'Error'), ('CRITICAL', 'Critical')], default='INFO')
    message = models.TextField(help_text="로그 핵심 요약 메시지")
    payload = models.JSONField(default=dict, blank=True, help_text="상세 데이터 (JSON)")
    created_at = models.DateTimeField(default=timezone.now, db_index=True, help_text="발생 시간")

    class Meta:
        db_table = 'hive_system_event_log'
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.level}] {self.component}: {self.message[:50]}"


class ManagerAlert(models.Model):
    """고객 불만 감지 → 벌집지기 알림"""
    ALERT_STATUS = [
        ('pending', '대기 중'),
        ('approved', '승인'),
        ('rejected', '거부'),
    ]
    alert_type = models.CharField(max_length=30, help_text="불만 유형 (환경_온도, 환경_조명, 환경_소음 등)")
    customer_message = models.TextField(help_text="고객 원본 발화")
    suggested_action = models.TextField(help_text="AI 제안 액션")
    device_target = models.CharField(max_length=50, blank=True, help_text="제어 대상 기기")
    suggested_value = models.JSONField(default=dict, blank=True, help_text="제안 값 (예: {target_temp: 23})")
    status = models.CharField(max_length=20, choices=ALERT_STATUS, default='pending')
    manager_response = models.TextField(blank=True, help_text="벌집지기 응답 내용")
    final_value = models.JSONField(default=dict, blank=True, help_text="최종 적용 값")
    created_at = models.DateTimeField(default=timezone.now)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.alert_type}] {self.get_status_display()} — {self.customer_message[:30]}"


class CustomerSession(models.Model):
    """고객 세션 추적 (접속 ~ 퇴장)"""
    session_id = models.CharField(max_length=50, unique=True, help_text="세션 고유 ID")
    started_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)
    order_count = models.IntegerField(default=0)
    complaint_count = models.IntegerField(default=0)
    review_count = models.IntegerField(default=0)
    total_spent = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f"Session {self.session_id} ({self.started_at.strftime('%H:%M')})"


class CustomerReview(models.Model):
    """커피 맛 평가 수집"""
    SENTIMENT_CHOICES = [
        ('positive', '긍정'),
        ('negative', '부정'),
        ('neutral', '중립'),
    ]
    session_id = models.CharField(max_length=50, blank=True)
    text = models.TextField(help_text="리뷰 원문")
    sentiment = models.CharField(max_length=10, choices=SENTIMENT_CHOICES, default='neutral')
    rating = models.IntegerField(default=3, help_text="별점 (1~5)")
    keywords = models.JSONField(default=list, blank=True, help_text="추출된 키워드")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.sentiment}] ⭐{self.rating} — {self.text[:30]}"


class DashboardAnnouncement(models.Model):
    """매장 디스플레이 공지 + 투표"""
    message = models.TextField(help_text="공지 메시지")
    announcement_type = models.CharField(max_length=30, default='info', help_text="공지 유형")
    vote_options = models.JSONField(default=list, blank=True, help_text="투표 옵션 (예: ['😊 좋아요', '🤔 더 낮춰'])")
    votes = models.JSONField(default=dict, blank=True, help_text="투표 결과 (예: {'😊 좋아요': 3})")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.announcement_type}] {self.message[:40]}"


class AITokenUsage(models.Model):
    """LLM 토큰 및 질의 수 누적 추적"""
    agent_name = models.CharField(max_length=50, unique=True, help_text="에이전트 이름 (CustomerAgent 등)")
    total_queries = models.IntegerField(default=0, help_text="총 질의 횟수")
    total_prompt_tokens = models.IntegerField(default=0)
    total_eval_tokens = models.IntegerField(default=0)
    last_used = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.agent_name}: {self.total_queries} queries"


