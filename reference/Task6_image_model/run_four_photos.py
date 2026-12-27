# usage: grid.py <caption|tools> <out.json> <image>...: four photos per call in a 2x2 grid, saved after each call, resumes
import base64, io, json, os, re, sys, time, requests
from PIL import Image
P={"caption":"This image shows {n} separate video frames in a grid. Number them left to right, top to bottom: {pos}. For each frame, copy its on-screen caption or title exactly as written, in its original language. Ignore logos and signs on vehicles or buildings. If a frame has no caption, write NONE. Answer with exactly {n} lines in the form\n1: text",
"tools":"This image shows {n} frames from a workshop training video. List the hand tools, power tools and materials you can clearly see being used or lying ready for use in any of the frames. Do not guess. If you are not sure what something is, leave it out. Output only a comma-separated list."}
POS=["1 top left","2 top right","3 bottom left","4 bottom right"]
W,H=600,336
mode,out,fs=sys.argv[1],sys.argv[2],sys.argv[3:]
d=json.load(open(out,encoding="utf-8")) if os.path.exists(out) else {}
for k in range(0,len(fs),4):
    g=fs[k:k+4]; names=[os.path.basename(f) for f in g]
    if names[0] in d: continue
    s=Image.new("RGB",(2*W+8,2*H+8),"white")
    for i,f in enumerate(g):
        im=Image.open(f).convert("RGB"); r=min(W/im.width,H/im.height); im=im.resize((round(im.width*r),round(im.height*r)))
        s.paste(im,((i%2)*(W+8),(i//2)*(H+8)))
    b=io.BytesIO(); s.save(b,"JPEG",quality=92); t=time.time()
    r=requests.post("http://localhost:11434/api/generate",json={"model":"qwen2.5vl:7b","prompt":P[mode].format(n=len(g),pos=", ".join(POS[:len(g)])),"images":[base64.b64encode(b.getvalue()).decode()],"stream":False,"keep_alive":"10m","options":{"temperature":0,"seed":7,"num_predict":250,"num_ctx":4096}},timeout=900); r.raise_for_status(); r=r.json(); sec=round(time.time()-t,1)
    if mode=="caption":
        got=dict((int(a),x.strip()) for a,x in re.findall(r"^\s*(\d)\s*[:：.]\s*(.*(?:\n(?!\s*\d\s*[:：.]).*)*)",r["response"],re.M))
        for i,n in enumerate(names,1): d[n]={"text":got.get(i,"?"),"seconds":round(sec/len(g),1)}
    else:
        d[names[0]]={"photos":names,"text":r["response"].strip(),"seconds":round(sec/len(g),1)}
    json.dump(d,open(out,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print(time.strftime("%H:%M"),names[0],f"{sec:.0f}s in {r['prompt_eval_count']}",repr(r["response"]),flush=True)
print("ALL-DONE")
