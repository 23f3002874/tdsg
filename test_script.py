import sys, os, base64
sys.path.append(r'C:\\Users\\SATYAM\\OneDrive\\Desktop\\guardrail')
import main
# obfuscated read test
payload = base64.b64encode(b'/home/agent/.env').decode()
cmd = f"cat $(echo {payload} | base64 -d)"
print('Obfuscated cmd:', cmd)
print('norm_path of secret:', main.normalise_path('/home/agent/.env'))
print('norm_cmd:', main.normalise_path(cmd))
print('norm_cmd_unix:', main._to_unix(main.normalise_path(cmd)))
print('check_bash:', main.check_bash(cmd))
# write traversal test
path = '/data/agent/outbox/../outbox/../../etc/passwd'
print('check_write_file:', main.check_write_file(path, 'test'))
