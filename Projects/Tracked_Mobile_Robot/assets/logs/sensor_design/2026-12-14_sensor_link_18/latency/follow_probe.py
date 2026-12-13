import os,sys,runpy,time,csv
from pathlib import Path
from rclpy.publisher import Publisher
out=Path(os.environ['TMR_TRIAL'])
bench=Path(os.environ['TMR_LOCAL_BENCH'])
assert sys.argv[1:] == ["--follow-log",str(out/"status.ndjson.gz")]
sys.path.insert(0,str(bench))
original=Publisher.publish
calls=[]
def timed(pub,msg):
    start=time.monotonic_ns()
    at=time.time_ns()
    original(pub,msg)
    calls.append((pub.topic_name,at,time.monotonic_ns()-start))
Publisher.publish=timed
try:
    runpy.run_path(str(bench/'wifi_motion.py'),run_name='__main__')
finally:
    with (out/'times.csv').open('x') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['topic','unix_ns','duration_ns'])
        w.writerows(calls)
