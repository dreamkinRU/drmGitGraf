"""Measure repeated full test processes on the same checkout and runner."""
import json
import subprocess
import sys
import time
from drmgitgraf.performance import summarize

def main():
    samples=[]
    for _ in range(5):
        start=time.perf_counter()
        subprocess.run([sys.executable,"-m","unittest","discover","-s","tests"],check=True)
        samples.append(time.perf_counter()-start)
    print("REPEATED_MODEL_TIMING",json.dumps({"samples":samples,"summary":summarize(samples)}))

if __name__=="__main__":
    main()
