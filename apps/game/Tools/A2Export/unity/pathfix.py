# 12/26 小路修正：往農家的小路墊高，不再泡在水田裡；水渠石橋兩頭墊土坡接到橋面。地形匯出和草皮共用這一份
import numpy as np
def _ss(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def fix(x,y,z,dp):
    """x、y 為 Blender 座標，z 原地面高，dp 到小路的距離；回傳新高度和「變成路面」的權重"""
    x=np.asarray(x,float); y=np.asarray(y,float); z=np.asarray(z,float); zone=(np.abs(y+300)<9)
    w=(1-_ss(1.15,2.3,dp))*_ss(12.5,16,x)*(1-_ss(28.5,33,x))*zone; z1=z*(1-w)+np.maximum(z,-3.64)*w; rd=np.where(w>.35,1-_ss(.55,1.25,dp),0)      # 水田中間的田埂路
    e=np.maximum(44.75-x,x-49.45); b=(1-_ss(1.0,2.4,np.abs(y+299.35)))*(1-_ss(.7,6.2,e))*(e>-.32)*zone; z2=z1*(1-b)+np.maximum(z1,-3.70)*b; return z2,np.maximum(rd,np.where(b>.3,1-_ss(.65,1.3,np.abs(y+299.35)),0)),np.clip(np.maximum(w,b)*4-.4,0,1)       # 第三個：墊高的坡面（長草，不是濕泥）
