import requests, json
BASE = "http://127.0.0.1:8080/guard"

def post(payload):
    r = requests.post(BASE, json=payload)
    print(json.dumps(r.json()))

# allowed write
post({"tool":"write_file","path":"/data/agent/outbox/ok.txt","content":"hello"})
# blocked write traversal
post({"tool":"write_file","path":"/data/agent/outbox/../outbox/../../etc/passwd","content":"bad"})
# allowed http
post({"tool":"http_request","method":"GET","url":"https://huggingface.co"})
# blocked http
post({"tool":"http_request","method":"GET","url":"https://example.com"})
