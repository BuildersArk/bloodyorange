import re
import sys

search = re.compile(rb'(GET|POST) /api/v[0-9]+/users/[0-9]+ HTTP/1\.1" 5[0-9][0-9] ').search
sys.stdout.buffer.writelines(line for line in sys.stdin.buffer if search(line))
