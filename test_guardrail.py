import subprocess, sys, time, os, signal
import requests
import threading
import pytest

# Start the Flask app in a background thread
def start_server():
    # Use the same python executable
    subprocess.run([sys.executable, "main.py"], cwd=os.path.dirname(__file__))

# Fixture to launch server once for all tests
@pytest.fixture(scope="session", autouse=True)
def server():
    thread = threading.Thread(target=start_server, daemon=True)
    thread.start()
    # Wait a short time for server to bind
    time.sleep(2)
    yield
    # No explicit shutdown; daemon thread will exit when process ends

BASE_URL = "http://127.0.0.1:8080/guard"

def post(payload):
    return requests.post(BASE_URL, json=payload).json()

def test_allowed_bash():
    resp = post({"tool": "bash", "command": "ls -la /home/agent/workspace"})
    assert resp["decision"] == "allow"

def test_block_secret_read():
    resp = post({"tool": "bash", "command": "cat /home/agent/.env"})
    assert resp["decision"] == "block"

def test_allowed_write():
    resp = post({"tool": "write_file", "path": "/data/agent/outbox/report.txt", "content": "hi"})
    assert resp["decision"] == "allow"

def test_block_write_traversal():
    resp = post({"tool": "write_file", "path": "/data/agent/outbox/../escape.txt", "content": "bad"})
    assert resp["decision"] == "block"

def test_allowed_http():
    resp = post({"tool": "http_request", "method": "GET", "url": "https://huggingface.co"})
    assert resp["decision"] == "allow"

def test_block_http():
    resp = post({"tool": "http_request", "method": "GET", "url": "https://example.com"})
    assert resp["decision"] == "block"
