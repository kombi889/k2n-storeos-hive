import json
import datetime
from django.core.management.base import BaseCommand
from django.utils.dateparse import parse_datetime
from db_models.models import SystemEventLog, EventType

class Command(BaseCommand):
    help = '시스템 이벤트 로그 관리 도구 (백업, 초기화, 복원)'

    def add_arguments(self, parser):
        parser.add_argument('--action', type=str, choices=['backup', 'clear', 'restore'], required=True, help='수행할 액션')
        parser.add_argument('--out', type=str, help='백업 파일 경로 (backup 시)')
        parser.add_argument('--file', type=str, help='복원 파일 경로 (restore 시)')
        parser.add_argument('--until', type=str, help='특정 시점까지만 복원 (예: 2026-06-28T15:30:00)')

    def handle(self, *args, **options):
        action = options['action']
        
        if action == 'backup':
            self.backup_logs(options.get('out'))
        elif action == 'clear':
            self.clear_logs()
        elif action == 'restore':
            self.restore_logs(options.get('file'), options.get('until'))

    def backup_logs(self, out_path):
        if not out_path:
            out_path = f"backup_logs_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}.json"
            
        logs = SystemEventLog.objects.all().order_by('created_at')
        data = []
        for log in logs:
            data.append({
                'event_type_code': log.event_type.code,
                'event_type_name': log.event_type.name,
                'component': log.component,
                'session_id': log.session_id,
                'level': log.level,
                'message': log.message,
                'payload': log.payload,
                'created_at': log.created_at.isoformat()
            })
            
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            
        self.stdout.write(self.style.SUCCESS(f"성공적으로 {len(data)}개의 로그를 {out_path}에 백업했습니다."))

    def clear_logs(self):
        count, _ = SystemEventLog.objects.all().delete()
        self.stdout.write(self.style.SUCCESS(f"총 {count}개의 시스템 이벤트 로그를 삭제(초기화)했습니다."))

    def restore_logs(self, in_path, until_str):
        if not in_path:
            self.stderr.write(self.style.ERROR("--file 경로를 지정해주세요."))
            return
            
        until_dt = parse_datetime(until_str) if until_str else None
        
        with open(in_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        restored_count = 0
        for item in data:
            dt = parse_datetime(item['created_at'])
            if until_dt and dt > until_dt:
                continue # 지정된 시점 이후의 로그는 복원 안함
                
            event_type, _ = EventType.objects.get_or_create(
                code=item['event_type_code'],
                defaults={'name': item.get('event_type_name', 'Unknown')}
            )
            
            SystemEventLog.objects.create(
                event_type=event_type,
                component=item['component'],
                session_id=item.get('session_id'),
                level=item.get('level', 'INFO'),
                message=item.get('message', ''),
                payload=item.get('payload', {}),
                created_at=dt
            )
            restored_count += 1
            
        self.stdout.write(self.style.SUCCESS(f"성공적으로 {restored_count}개의 로그를 복원했습니다."))
