from hub_pilot import *
from collections import deque

r = status()
for line in deque(api.fetch_space_logs(repo, build="build" in sys.argv), maxlen=9):
    print(line[:160])
