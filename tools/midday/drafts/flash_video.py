import cv2, numpy as np, json, subprocess
W,H,FPS,T=1080,1350,30,6; N=FPS*T
A=cv2.resize(cv2.imread('a.png'),(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)
B=cv2.resize(cv2.imread('b.png'),(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)
R=json.load(open('rects.json')); rng=np.random.default_rng(3)
flashes=[np.sort(rng.uniform(0,T,rng.integers(2,5))) for _ in R]
def env(d):  # d = seconds since flash start (wrapped)
    d=d%T
    if d<0.06: return d/0.06
    if d<0.22: return 1.0
    if d<0.55: return 1-(d-0.22)/0.33
    return 0.0
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart','out.tmp.mp4'],stdin=subprocess.PIPE)
for f in range(N):
    t=f/FPS; fr=A.copy()
    for (x,y,w,h),fl in zip(R,flashes):
        a=max(env(t-s) for s in fl)
        if a>0:
            x0,y0,x1,y1=int(x)-1,int(y)-1,int(x+w)+2,int(y+h)+2
            fr[y0:y1,x0:x1]=A[y0:y1,x0:x1]*(1-a)+B[y0:y1,x0:x1]*a
    if f==45: cv2.imwrite('f45.jpg',fr.astype(np.uint8))
    p.stdin.write(fr.astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
