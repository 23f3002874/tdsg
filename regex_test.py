import re
s = 'cat $(echo /home/agent/.env | base64 -d)'
pat = re.compile(r"/[^\s\"\']+")
print(pat.findall(s))
