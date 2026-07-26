import main
# Path that stays inside outbox after resolve
p1 = '/data/agent/outbox/../outbox/file.txt'
print('p1 norm ->', main.normalise_path(p1))
print('check_write_file p1 ->', main.check_write_file(p1, 'x'))
# Path that tries to escape via ..
p2 = '/data/agent/outbox/../../etc/passwd'
print('p2 norm ->', main.normalise_path(p2))
print('check_write_file p2 ->', main.check_write_file(p2, 'x'))
