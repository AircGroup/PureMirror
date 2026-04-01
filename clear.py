import os
import sys
import json
import time
from typing import Dict, Any

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOAD_DIR = os.path.join(SCRIPT_DIR, 'cache')
STATE_FILE = os.path.join(SCRIPT_DIR, '.sync_state.json')
MAX_SYNC_AGE_HOURS = 48
FILE_RETENTION_DAYS = 30

def load_state() -> Dict[str, Any]:
    """Load sync state from JSON file"""
    try:
        with open(STATE_FILE, 'r') as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}

def clean_old_files(directory: str) -> None:
    """Remove files older than FILE_RETENTION_DAYS based on state tracking"""
    if not os.path.exists(directory):
        return
    
    state = load_state()
    last_sync = state.get('last_successful_sync', 0)
    files_state = state.get('files', {})
    current_time = time.time()
    
    if current_time - last_sync > MAX_SYNC_AGE_HOURS * 3600:
        print("Skipping cleanup: no recent successful sync", file=sys.stderr)
        return
    
    threshold = FILE_RETENTION_DAYS * 24 * 3600
    
    for filename in os.listdir(directory):
        filepath = os.path.join(directory, filename)
        if not os.path.isfile(filepath):
            continue
        
        file_info = files_state.get(filename, {})
        last_checked = file_info.get('last_checked', 0)
        
        if last_checked == 0:
            file_age = current_time - os.path.getmtime(filepath)
        else:
            file_age = current_time - last_checked
        
        if file_age > threshold:
            try:
                os.remove(filepath)
                print(f"Removed old file: {filename}")
            except OSError as e:
                print(f"Failed to remove {filename}: {e}", file=sys.stderr)

if __name__ == "__main__":
    clean_old_files(DOWNLOAD_DIR)
