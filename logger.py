import os 
import csv
from datetime import datetime       

def log_chat(session_id: str, user_query: str, bot_response: str, is_crisis: bool):
    logfile = 'chat_logs.csv'
    file_exists = os.path.isfile(logfile)

    with open(logfile, mode='a', newline='', encoding='utf-8') as file:
        fieldnames = ['timestamp', 'session_id', 'user_query', 'bot_response', 'is_crisis']
        writer = csv.DictWriter(file, fieldnames=fieldnames)

        if not file_exists:
            writer.writeheader()

        writer.writerow({
            'timestamp': datetime.now().isoformat(),
            'session_id': session_id,
            'user_query': user_query,
            'bot_response': bot_response,
            'is_crisis': is_crisis
        })