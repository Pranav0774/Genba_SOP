"""Task 3: time a video from upload to Word file with the app's own functions.
python time_run.py <English|Japanese> <video.mp4> <upload name>   (run from the test copy)"""
import ctypes, json, os, sys, time
sys.path.insert(0, os.getcwd())
import app_core as core

class P(ctypes.Structure):
    _fields_ = [("ac", ctypes.c_byte), ("flag", ctypes.c_byte), ("pct", ctypes.c_byte), ("r", ctypes.c_byte), ("a", ctypes.c_ulong), ("b", ctypes.c_ulong)]
def on_charger():
    p = P(); ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(p)); return p.ac == 1

ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # do not sleep while this runs
language, source, upload = sys.argv[1:4]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.path.splitext(upload)[0] + "_timing.json")
res = {"language": language, "source": source, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "charger_at_start": on_charger(), "stages": []}
t0 = time.time()

def stage(name, fn):
    print(f"== {name} {time.strftime('%H:%M:%S')}", flush=True)
    t = time.time(); value = fn()
    res["stages"].append({"stage": name, "seconds": round(time.time() - t, 1), "charger": on_charger()})
    res["total_seconds"] = round(time.time() - t0, 1)
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"   {res['stages'][-1]['seconds']} s", flush=True)
    return value

def script(name):
    def go():
        for item in core.run_stage(name, res["video"]):
            if isinstance(item, int):
                if item: sys.exit(f"{name} stopped with exit code {item}")
            else: print("  ", item, flush=True)
    return go

data = open(source, "rb").read()
res["video"] = stage("Upload (save the file)", lambda: core.save_upload(language, upload, data))
res["video_minutes"] = round(core.video_duration(core.paths(res["video"])["video"]) / 60, 2)
stage("Speech to text", script("transcribe_video.py"))
stage("Split into steps", script("step_split.py"))
stage("Tools and safety", script("extract_tools_safety.py"))
r = core.initial_review(res["video"])
def pick():
    for s, t in zip(r["steps"], core.auto_pick_frames(res["video"], r["steps"])):
        if t is not None: s["photo"] = t
stage("Pick photos", pick)
res["word_file"] = stage("Build the Word file", lambda: core.build_sop(res["video"], r["steps"], r["tools"], r["safety"]))
res.update(steps=len(r["steps"]), tools=len(r["tools"]), safety=len(r["safety"]), finished=time.strftime("%H:%M:%S"))
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("TOTAL", res["total_seconds"], "s", res["word_file"], flush=True)
