"""Generation speed of the model the vLLM server is serving: the same prompts, one at a time and 4 at once.
  python3 speed_test.py <out.json>
"""
import concurrent.futures as cf, json, sys, time, urllib.request

API = "http://localhost:8000/v1"
MODEL = json.load(urllib.request.urlopen(API + "/models"))["data"][0]["id"]
PROMPTS = [
    "For ROS 2 Jazzy, write a complete C++ node that subscribes to sensor_msgs/msg/LaserScan and publishes the minimum range as std_msgs/msg/Float32, with CMakeLists.txt and package.xml.",
    "Explain the ROS 2 lifecycle node states and transitions, then write a Python lifecycle node for ROS 2 Humble that publishes a counter while active.",
    "Write a ROS 2 Kilted launch file in Python that starts a robot_state_publisher with a URDF, a joint_state_publisher_gui and RViz, with arguments for the URDF path and use_sim_time.",
]


def one(p):
    body = json.dumps({"model": MODEL, "messages": [{"role": "user", "content": p}], "max_tokens": 700,
                       "temperature": 0, "reasoning_effort": "low", "ignore_eos": True}).encode()
    t = time.time()
    r = json.load(urllib.request.urlopen(urllib.request.Request(API + "/chat/completions", body,
                                                                {"Content-Type": "application/json"}), timeout=600))
    return r["usage"]["completion_tokens"], time.time() - t


one("warm up")
single = [one(p) for p in PROMPTS]
t = time.time()
with cf.ThreadPoolExecutor(4) as ex:
    conc = list(ex.map(one, PROMPTS + PROMPTS[:1]))
wall = time.time() - t
res = {"model": MODEL,
       "single_request_tok_s": round(sum(n for n, _ in single) / sum(s for _, s in single), 1),
       "single_request_each": [round(n / s, 1) for n, s in single],
       "four_concurrent_total_tok_s": round(sum(n for n, _ in conc) / wall, 1),
       "four_concurrent_per_request_tok_s": round(sum(n / s for n, s in conc) / len(conc), 1)}
json.dump(res, open(sys.argv[1], "w"), indent=1)
print(json.dumps(res))
