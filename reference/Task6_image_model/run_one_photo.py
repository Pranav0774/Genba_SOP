# usage: run.py <caption|tools> <width> <out.json> <image>...: one answer per photo, saved after each one, resumes
import base64, io, json, os, sys, time, requests
from PIL import Image
P={"caption":"Read the on-screen text in this video frame. Copy the caption or title exactly as written, in its original language. Ignore logos and signs on vehicles or buildings. If there is no caption, answer NONE. Output only the text.",
"tools":"This is a frame from a workshop training video. List the hand tools, power tools and materials you can clearly see being used or lying ready for use. Do not guess. If you are not sure what something is, leave it out. Output only a comma-separated list, or NONE."}
mode,w,out=sys.argv[1],int(sys.argv[2]),sys.argv[3]
d=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else {}
for f in sys.argv[4:]:
    n=os.path.basename(f)
    if n in d: continue
    im=Image.open(f).convert("RGB")
    if im.width>w: im=im.resize((w,round(im.height*w/im.width)))
    b=io.BytesIO(); im.save(b,"JPEG",quality=90); t=time.time()
    r=requests.post("http://localhost:11434/api/generate",json={"model":"qwen2.5vl:7b","prompt":P[mode],"images":[base64.b64encode(b.getvalue()).decode()],"stream":False,"keep_alive":"10m","options":{"temperature":0,"seed":7,"num_predict":80,"num_ctx":4096}},timeout=900); r.raise_for_status(); r=r.json()
    d[n]={"text":r["response"].strip(),"seconds":round(time.time()-t,1)}
    json.dump(d,open(out,"w",encoding="utf-8"),ensure_ascii=False,indent=1); print(n,d[n],flush=True)
print("ALL-DONE")
