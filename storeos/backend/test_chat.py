import requests
import json
import time
import sys

BASE_URL = "http://localhost:8887/api"
SESSION_ID = "cli_test_session"

def print_separator():
    print("-" * 50)

def chat_as_customer():
    print("🐝 [고객 모드] 키오스크 채팅을 시작합니다. (종료: 'q' 또는 'quit')")
    print_separator()
    while True:
        text = input("\n여왕벌(고객) 👑: ")
        if text.strip().lower() in ['q', 'quit', 'exit']:
            break
        if not text.strip():
            continue

        try:
            res = requests.post(
                f"{BASE_URL}/chat", 
                json={"text": text, "session_id": SESSION_ID}
            )
            data = res.json()
            print(f"\n일벌(에이전트) 🐝: {data.get('message', '')}")
            
            # 추가 데이터가 있으면 출력
            if data.get('type') == 'order_preview':
                print(f"   📋 주문 내역: {json.dumps(data.get('data'), ensure_ascii=False)}")
            elif data.get('type') == 'recommend':
                print(f"   💡 추천 메뉴: {[i['name'] for i in data.get('data', {}).get('recommended_items', [])]}")
        except Exception as e:
            print(f"오류 발생: {e}")

def chat_as_manager():
    print("🛡 [벌집지기 모드] 관리자 채팅을 시작합니다. (종료: 'q' 또는 'quit')")
    print_separator()
    while True:
        text = input("\n벌집지기 🛡: ")
        if text.strip().lower() in ['q', 'quit', 'exit']:
            break
        if not text.strip():
            continue

        try:
            res = requests.post(
                f"{BASE_URL}/manager/chat", 
                json={"text": text}
            )
            data = res.json()
            print(f"\n일벌(매니저) 📋: {data.get('message', '')}")
        except Exception as e:
            print(f"오류 발생: {e}")

def main():
    print("\n🐝 K2N StoreOS Hive - CLI 테스트 도구")
    print("현재 실행 중인 백엔드(8887 포트)로 프롬프트를 전송합니다.")
    print_separator()
    print("1. 고객(여왕벌) 키오스크 테스트")
    print("2. 매니저(벌집지기) 대시보드 채팅 테스트")
    print("3. 종료")
    print_separator()
    
    choice = input("선택 (1/2/3): ")
    if choice == '1':
        chat_as_customer()
    elif choice == '2':
        chat_as_manager()
    else:
        print("종료합니다.")
        sys.exit(0)

if __name__ == "__main__":
    main()
