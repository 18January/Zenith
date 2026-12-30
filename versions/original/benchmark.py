"""Small exact-answer smoke benchmark. Costs 40 upstream calls."""
import os,json,urllib.request,sys
if sys.argv[1:]!=["--run"]:
    sys.exit("Use python3 benchmark.py --run to authorize 40 model calls.")
tasks=[
("How many ordered pairs of positive integers sum to 31 and have product divisible by 5?",12),
("How many six-bit binary strings have no adjacent ones?",21),
("A bag has 4 red and 6 blue balls. Draw two without replacement. What is the probability of equal colors, expressed in fifteenths? Return the numerator.",7),
("Three machines finish one batch in 6, 10 and 15 minutes respectively. Working together at constant rates, how many minutes for 17 batches?",51),
("How many distinct arrangements of BANANA have no two As adjacent?",12)]
for level in ["direct","max"]:
    score=0
    for q,expected in tasks:
        data=dict(model="zenith",reasoning_effort=level,messages=[dict(role="user",content=q+" Return just the integer, no punctuation.")])
        req=urllib.request.Request("http://127.0.0.1:"+os.getenv("ZENITH_PORT","8787")+"/v1/chat/completions",json.dumps(data).encode(),{"Authorization":"Bearer "+os.environ["ZENITH_KEY"],"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=800) as resp:
            r=json.load(resp)
        answer=r["choices"][0]["message"]["content"].strip()
        score+=answer==str(expected)
        print(level,repr(answer),"expected",expected,r["zenith"],flush=True)
    print(level,score,"/ 5")
