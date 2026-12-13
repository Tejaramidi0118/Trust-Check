from hub_pilot import *
import os

assert api.whoami()["name"] == "TejaRamidi"
os.environ["HF_TOKEN"] = api.token
os.execv(os.environ["Z"], [os.environ["Z"], "live.py"])
