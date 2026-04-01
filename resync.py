import os
import sys
import json
import time
import requests
from urllib.parse import urlparse
from typing import List, Dict, Any
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
API_URL = "https://api.github.com/repos/{OWNER}/{REPO}/releases"
OWNER = "ventureoo"
REPO = "PKGBUILDs"

DOWNLOAD_DIRECTORY = os.path.join(SCRIPT_DIR, 'cache')
TEMP_DIRECTORY = os.path.join(SCRIPT_DIR, 'cache.tmp')
STATE_FILE = os.path.join(SCRIPT_DIR, '.sync_state.json')

REQUEST_TIMEOUT = 30
DOWNLOAD_TIMEOUT = 60
CHUNK_SIZE = 8192

TOKEN = os.environ.get("GITHUB_TOKEN", "")

def load_state() -> Dict[str, Any]:
    """Load sync state from JSON file"""
    try:
        with open(STATE_FILE, 'r') as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {"files": {}}

def save_state(state: Dict[str, Any]) -> None:
    """Save sync state to JSON file"""
    try:
        with open(STATE_FILE, 'w') as f:
            json.dump(state, f, indent=2)
    except OSError as e:
        print(f"Warning: failed to write state file: {e}", file=sys.stderr)

def parse_iso_timestamp(timestamp: str) -> int:
    """Convert ISO 8601 timestamp to Unix time"""
    try:
        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        return int(dt.timestamp())
    except (ValueError, AttributeError):
        return 0

headers = {}
if TOKEN:
    headers = {'Authorization': f'token {TOKEN}'}

try:
    response = requests.get(API_URL.format(OWNER=OWNER, REPO=REPO), headers=headers, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    releases_json: List[Dict[str, Any]] = response.json()
except (requests.RequestException, ValueError) as e:
    print(f"Failed to fetch releases: {e}", file=sys.stderr)
    sys.exit(1)

os.makedirs(TEMP_DIRECTORY, exist_ok=True)
os.makedirs(DOWNLOAD_DIRECTORY, exist_ok=True)

state = load_state()
files_state = state.get("files", {})
failed_downloads: List[str] = []

for release in releases_json:
    assets = release.get('assets', [])
    for asset in assets:
        download_url = asset.get('browser_download_url')
        if not download_url:
            continue
        
        filename = os.path.basename(urlparse(download_url).path)
        updated_at = asset.get('updated_at', '')
        remote_timestamp = parse_iso_timestamp(updated_at)
        final_path = os.path.join(DOWNLOAD_DIRECTORY, filename)
        
        cached_timestamp = files_state.get(filename, {}).get('updated_at', 0)
        
        if os.path.exists(final_path) and cached_timestamp == remote_timestamp:
            print(f"File {filename} is up-to-date. Skipping download...")
            files_state[filename] = {
                'updated_at': remote_timestamp,
                'last_checked': int(time.time())
            }
            continue
        
        if os.path.exists(final_path) and not filename.startswith("pure."):
            print(f"File {filename} exists but outdated. Updating...")
        else:
            print(f"Downloading: {filename}")
        
        temp_path = os.path.join(TEMP_DIRECTORY, filename)
        
        try:
            file_response = requests.get(download_url, stream=True, timeout=DOWNLOAD_TIMEOUT)
            file_response.raise_for_status()
            
            with open(temp_path, 'wb') as f:
                for chunk in file_response.iter_content(chunk_size=CHUNK_SIZE):
                    f.write(chunk)
            
            os.rename(temp_path, final_path)
            
            files_state[filename] = {
                'updated_at': remote_timestamp,
                'last_checked': int(time.time())
            }
            
            print(f"File {filename} downloaded successfully\n")
        except (requests.RequestException, OSError) as e:
            print(f"Failed to download {filename}: {e}\n", file=sys.stderr)
            failed_downloads.append(filename)
            if os.path.exists(temp_path):
                os.remove(temp_path)

if failed_downloads:
    print(f"Failed downloads: {', '.join(failed_downloads)}", file=sys.stderr)
    sys.exit(1)

state['last_successful_sync'] = int(time.time())
state['files'] = files_state
save_state(state)

print("Sync completed successfully.")
