#!/bin/bash
# usage: svc.sh start <name> <port> <dir> <module> [DELAY_MS] | stop <name>
R=/home/meter-peter/development/driveby
case $1 in
 start) docker rm -f rt-$2 >/dev/null 2>&1
   docker run -d --name rt-$2 -p 127.0.0.1:$3:8000 -v $4:/app:ro -e DELAY_MS=${6:-0} driveby-rt-base uvicorn $5:app --host 0.0.0.0 --port 8000 >/dev/null
   for i in $(seq 40); do curl -s -o /dev/null http://127.0.0.1:$3/test/health && exit 0; sleep 0.25; done; echo "FAILED $2"; docker logs rt-$2 | tail; exit 1;;
 stop) docker rm -f rt-$2 >/dev/null 2>&1;;
esac
