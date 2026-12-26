# 12/26 A2 北端接 A1 青溪村。接縫在 y=-177：A2 地面 y -222→-181 之間慢慢墊成 A1 的高度，溪水面也抬到 A1 的水位；-173 以北不要
import numpy as np, struct
import os
SEAM=-177.; TOP=-164.; C='D:/chengtian/1-進行中/unity63-main/apps/game/Captures/A12/'
def _ss(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
UDJ='D:/chengtian/4-素材與快取/a2-plan/unity/joinfix.npz'
def _lk(H,x0,z0,s,x,y):
    u=np.clip((x-x0)/s,0,H.shape[0]-1.001); v=np.clip((y-z0)/s,0,H.shape[1]-1.001); i,j=u.astype(int),v.astype(int); u,v=u-i,v-j; return H[i,j]*(1-u)*(1-v)+H[i+1,j]*u*(1-v)+H[i,j+1]*(1-u)*v+H[i+1,j+1]*u*v
_H=_F=None
def _use(q):
    global _H,_x0,_z0,_s,_F,_fx,_fz,_fs,D,X0,Y0,R,ZT,_AW
    _H,_F,D,ZT,_AW=(q[k] for k in ('H','F','D','ZT','AW')); _x0,_z0,_s,_fx,_fz,_fs,X0,Y0,R=(float(v) for v in q['c'])
def a1h(x,y):
    x=np.asarray(x,float); y=np.maximum(np.asarray(y,float),-180.); n=_lk(_H,_x0,_z0,_s,x,np.minimum(y,-101)); f=_lk(_F,_fx,_fz,_fs,x,np.minimum(y,-101)); w=_ss(150,195,np.abs(x+30)); return n*(1-w)+f*w
CK=np.array([(-143,-222),(-128.5,-205),(-113,-190),(-98.5,-177),(-86,-165),(-71.5,-150)],float)      # 溪的中心線（兩邊一樣）
def creek_x(y): return np.interp(y,CK[::-1][::-1][:,1],CK[:,0])
def level(y): return -1.98+.93*_ss(-240,-180,y)      # 溪水面：A2 -1.98 → A1 -1.05
def prep(Z,GZ): return ZT,_AW       # 事先用 python joinfix.py 算好（Blender 裡沒有 scipy）
def delta(x,y): return _lk(D,X0,Y0,R,np.asarray(x,float),np.asarray(y,float))
def far(x,y,z): w=_ss(-330,-185,y); return np.where(z<-30,z,z*(1-w)+(a1h(x,y)-.25)*w)
def shift(y): return 1.4*_ss(-215,-180,y)       # 路往東移 1.4 m 對上 A1 的路
if __name__=='__main__':
    from scipy.ndimage import gaussian_filter as _gf
    def _grid(f):
        r=open(C+f,'rb').read(); a,b=np.frombuffer(r,'<i4',2); x0,z0,st=np.frombuffer(r,'<f4',3,8); H=np.frombuffer(r,'<f4',a*b,20).reshape(a,b).astype(float); bad=H<-900
        if bad.any():
            from scipy.ndimage import distance_transform_edt as e; i=e(bad,return_distances=False,return_indices=True); H=H[tuple(i)]
        return H,float(x0),float(z0),float(st)
    from scipy.ndimage import gaussian_filter as _gf
    _H,_x0,_z0,_s=_grid('h_near.bin'); _H=_gf(_H,1.6); _F,_fx,_fz,_fs=_grid('h_far.bin'); _F=_gf(_F,1.0)
    _H,_x0,_z0,_s=_grid('h_near.bin'); _H=_gf(_H,1.6); _F,_fx,_fz,_fs=_grid('h_far.bin'); _F=_gf(_F,1.0)
    def build(Z,GZ):
        """Z＝fields、GZ＝目前地面 → 設定 D（每格要抬高多少）、AW（離水面高度）"""
        global D,X0,Y0,R,ZT
        X0,Y0,R=float(Z['X0']),float(Z['Y0']),float(Z['RES']); a,b=GZ.shape; x,y=np.meshgrid(X0+np.arange(a)*R,Y0+np.arange(b)*R,indexing='ij'); G=np.asarray(GZ,float); ok=((np.asarray(Z['DH'])>2.8)&(np.asarray(Z['DC'])>14)).astype(float); s=9/R; base=_gf(G*ok,s)/np.maximum(_gf(ok,s),1e-3); tr=np.asarray(Z['DH'])<2.8
        y0=-222+20*_ss(22,44,x); w=_ss(0,1,(y-y0)/(-181-y0)); mic=G-base; G1=G+w*(a1h(x,y)-base)-.8*w*mic*(~tr)+.03*_ss(-186,-181,y)
        d=np.abs(x-creek_x(y))*.74; k=_ss(-236,-214,y)*(1-_ss(9.5,17,d)); lv=level(y); bed=np.minimum(lv-1.15+2.0*(np.minimum(d,14)/9.4)**2,np.maximum(G1,lv+.45)); G1=G1*(1-k)+bed*k; G1=G1-.7*((x>-1.2)&(x<79)&(y>-178.2)); D=G1-G; ZT=G1; AW=np.asarray(Z['AW'],float).copy(); q=(y>-240)&(d<17); AW[q]=(G1-lv)[q]; AW[(y>-240)&~q]=9; return G1,AW
    import pathfix; Z=dict(np.load('fields.npz',allow_pickle=True).items()); a_,b_=Z['GZ'].shape; xx,yy=np.meshgrid(float(Z['X0'])+np.arange(a_)*float(Z['RES']),float(Z['Y0'])+np.arange(b_)*float(Z['RES']),indexing='ij'); G1,AW=build(Z,pathfix.fix(xx,yy,Z['GZ'],Z['DP'])[0])
    np.savez_compressed(UDJ,H=_H,F=_F,D=D,ZT=ZT,AW=AW,c=np.array([_x0,_z0,_s,_fx,_fz,_fs,X0,Y0,R])); print('joinfix saved',D.min(),D.max())
else: _use(np.load(UDJ))
