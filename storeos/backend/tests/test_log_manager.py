import json
import os
from django.core.management import call_command
from django.utils import timezone
from datetime import timedelta
import pytest
from db_models.models import SystemEventLog, EventType

@pytest.fixture
def sample_logs():
    event_type1 = EventType.objects.create(code="LLM_PROMPT", name="LLM Input")
    event_type2 = EventType.objects.create(code="SYS_ERROR", name="System Error")
    
    now = timezone.now()
    
    SystemEventLog.objects.create(
        event_type=event_type1,
        component="CustomerAgent",
        session_id="session_123",
        level="INFO",
        message="User requested menu",
        payload={"raw_text": "메뉴가 뭐야?"},
        created_at=now - timedelta(hours=2)
    )
    SystemEventLog.objects.create(
        event_type=event_type2,
        component="OllamaAPI",
        level="ERROR",
        message="Connection Timeout",
        payload={"error": "timeout"},
        created_at=now - timedelta(hours=1)
    )
    
    return now

@pytest.mark.django_db
def test_backup_and_clear_logs(sample_logs, tmp_path):
    # Test Backup
    out_file = str(tmp_path / "test_backup.json")
    call_command('log_manager', action='backup', out=out_file)
    
    assert os.path.exists(out_file)
    with open(out_file, 'r') as f:
        data = json.load(f)
        assert len(data) == 2
        assert data[0]['event_type_code'] == "LLM_PROMPT"
        assert data[1]['event_type_code'] == "SYS_ERROR"
        
    # Test Clear
    call_command('log_manager', action='clear')
    assert SystemEventLog.objects.count() == 0

@pytest.mark.django_db
def test_restore_logs_until(sample_logs, tmp_path):
    now = sample_logs
    out_file = str(tmp_path / "test_backup.json")
    
    # Backup all
    call_command('log_manager', action='backup', out=out_file)
    
    # Clear all
    call_command('log_manager', action='clear')
    assert SystemEventLog.objects.count() == 0
    
    # Restore until the time between first and second log
    until_time = (now - timedelta(minutes=90)).isoformat()
    call_command('log_manager', action='restore', file=out_file, until=until_time)
    
    # Should only restore the first log
    assert SystemEventLog.objects.count() == 1
    restored_log = SystemEventLog.objects.first()
    assert restored_log.event_type.code == "LLM_PROMPT"
