import threading, time, logging

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [PID %(process)d] [%(threadName)s] %(message)s"
)

def worker(i):
    logging.info(f"doing task {i}")
    time.sleep(1)
    logging.info(f"done {i}")

threads = []
for i in range(10):
    t = threading.Thread(target=worker, args=(i,), name=f"Worker-{i:02d}", daemon=False)
    t.start()
    threads.append(t)

for t in threads:
    t.join()
