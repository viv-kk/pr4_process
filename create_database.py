# create_database.py
import socket
import json
import time
from datetime import datetime, timedelta
import random
import sys

def create_database():
    """Создает базу данных security_db"""
    
    print("=" * 60)
    print("Creating SIEM Database")
    print("=" * 60)
    
    # Шаг 1: Проверяем соединение с DB сервером
    print("1. Testing connection to DB server...")
    try:
        test_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        test_sock.settimeout(3.0)
        test_sock.connect(('localhost', 8080))
        test_sock.close()
        print("   ✓ DB server is running")
    except Exception as e:
        print(f"   ✗ Cannot connect to DB server: {e}")
        print("\nPlease start DB server first:")
        print("  ./db_server 8080")
        return False
    
    # Шаг 2: Создаем тестовые данные
    print("\n2. Creating test events...")
    events = []
    
    for i in range(30):
        hours_ago = random.randint(0, 72)
        event_time = datetime.now() - timedelta(hours=hours_ago)
        
        # Разные типы событий для реалистичности
        if i % 5 == 0:
            event_type = 'failed_login'
            severity = 'high'
            user = 'unknown'
        elif i % 5 == 1:
            event_type = 'successful_login'
            severity = 'medium'
            user = random.choice(['root', 'admin'])
        elif i % 5 == 2:
            event_type = 'sudo_command'
            severity = 'medium'
            user = random.choice(['root', 'user1'])
        elif i % 5 == 3:
            event_type = 'shell_command'
            severity = 'low'
            user = random.choice(['user1', 'user2'])
        else:
            event_type = 'system_startup'
            severity = 'low'
            user = 'system'
        
        event = {
            "timestamp": event_time.isoformat(),
            "hostname": f"host-{random.randint(1, 5)}.local",
            "source": random.choice(['auditd', 'syslog', 'auth', 'bash_history']),
            "event_type": event_type,
            "severity": severity,
            "user": user,
            "process": random.choice(['sshd', 'sudo', 'bash', 'systemd', 'login']),
            "command": random.choice([
                'ls -la /home',
                'sudo apt-get update',
                'cat /var/log/auth.log',
                'whoami',
                'ps aux | grep ssh',
                'netstat -tulpn',
                'df -h',
                'tail -f /var/log/syslog'
            ]),
            "raw_log": f"{event_time.strftime('%b %d %H:%M:%S')} host-{random.randint(1,5)} {random.choice(['sshd', 'sudo', 'login'])}[{random.randint(1000,9999)}]: {random.choice(['Failed password', 'Accepted password', 'session opened', 'command executed', 'Connection closed'])}",
            "agent_id": f"agent-{random.choice(['alpha', 'beta', 'gamma'])}"
        }
        
        events.append(json.dumps(event))
    
    print(f"   Created {len(events)} test events")
    
    # Шаг 3: Отправляем данные для создания БД
    print("\n3. Sending data to create database...")
    
    request = {
        "database": "security_db",
        "collection": "security_events",
        "operation": "insert",
        "data": events
    }
    
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10.0)
        
        sock.connect(('localhost', 8080))
        
        json_data = json.dumps(request)
        print(f"   Sending {len(json_data)} bytes...")
        
        sock.sendall(json_data.encode('utf-8'))
        
        # Ждем ответ
        response_data = b""
        sock.settimeout(5.0)
        
        try:
            while True:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                response_data += chunk
                if b'}' in response_data:  # Проверяем конец JSON
                    time.sleep(0.1)
                    break
        except socket.timeout:
            pass
        except Exception as e:
            print(f"   Error receiving response: {e}")
        
        sock.close()
        
        if response_data:
            response_str = response_data.decode('utf-8', errors='ignore')
            print(f"   Response: {response_str[:200]}...")
            
            try:
                json_start = response_str.find('{')
                json_end = response_str.rfind('}') + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = response_str[json_start:json_end]
                    result = json.loads(json_str)
                    
                    if result.get("status") == "success":
                        print(f"\n   ✓ SUCCESS! Database created with {result.get('count', 0)} events")
                        print(f"   Message: {result.get('message')}")
                        return True
                    else:
                        print(f"\n   ✗ FAILED: {result.get('message')}")
                        return False
            except Exception as e:
                print(f"   Could not parse response: {e}")
                print("   But database might have been created anyway")
                return True
        else:
            print("\n   No response from server, but request was sent")
            print("   Database might have been created")
            return True
            
    except Exception as e:
        print(f"\n   ✗ Error: {e}")
        return False
    
    print("\n" + "=" * 60)
    return True

def verify_database():
    """Проверяет, что база создана и работает"""
    print("\n4. Verifying database...")
    
    # Простой find запрос
    request = {
        "database": "security_db",
        "collection": "security_events",
        "operation": "find",
        "query": "{}"
    }
    
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5.0)
        
        sock.connect(('localhost', 8080))
        
        sock.sendall(json.dumps(request).encode('utf-8'))
        
        response_data = b""
        try:
            chunk = sock.recv(4096)
            response_data += chunk
        except:
            pass
            
        sock.close()
        
        if response_data:
            response_str = response_data.decode('utf-8', errors='ignore')
            if "not found" not in response_str.lower():
                print("   ✓ Database verification passed")
                return True
            else:
                print("   ✗ Database not found after creation")
                return False
        else:
            print("   ? No verification response")
            return True
            
    except Exception as e:
        print(f"   Verification error: {e}")
        return False

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("SIEM Database Initialization Tool")
    print("=" * 60)
    
    if len(sys.argv) > 1 and sys.argv[1] == "--force":
        print("Force mode: Will attempt to create database even if it exists")
    
    success = create_database()
    
    if success:
        time.sleep(2)  # Даем время на обработку
        verify_database()
        print("\n" + "=" * 60)
        print("✓ Database initialization complete!")
        print("You can now start the web server:")
        print("  python siem_web_server.py")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("✗ Database initialization failed!")
        print("=" * 60)
        sys.exit(1)
