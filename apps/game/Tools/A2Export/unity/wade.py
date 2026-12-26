# 水面高度表：water.sh 量出的 Captures/A12/water.bin → Generated/A2/Wade.bytes（主角涉水用；0.5 公尺一格，單位公分，沒水＝-32768）
import struct,sys,numpy as np
G='D:/chengtian/1-進行中/unity63-main/apps/game/'; w=open(G+'Captures/A12/water.bin','rb').read(); nx,nz=struct.unpack_from('<ii',w,0); a=np.frombuffer(w,'<f4',offset=20).reshape(nx,nz,2)
lv=np.where((a[:,:,0]>-90)&(a[:,:,1]>-90)&(a[:,:,0]-a[:,:,1]>.012),np.round(a[:,:,0]*100),-32768).astype('<i2'); out=w[:20]+lv.tobytes(); p=G+'Assets/YunJing/Generated/A2/Wade.bytes'
if 'check' in sys.argv:
    o=open(p,'rb').read(); b=np.frombuffer(o,'<i2',offset=20).reshape(nx,nz); print(len(o)==len(out),(b!=lv).sum(),'cells differ', 'wet',(b>-32768).sum(),(lv>-32768).sum(), np.argwhere(b!=lv)[:3].tolist(), [(b[tuple(q)],lv[tuple(q)],a[tuple(q)].tolist()) for q in np.argwhere(b!=lv)[:4]])
else: open(p,'wb').write(out)
