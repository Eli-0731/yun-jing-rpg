# 12/23 全村換成即時材質版：舊檔全部移到備份（不刪）→ 新格子＋A1H_* 放進 Unity → 移掉重複的舊原型 instance
import json, os, shutil, glob, math
R='D:/chengtian/4-素材與快取/a1-scene/'; U='D:/chengtian/1-進行中/unity63-main/apps/game/Assets/YunJing/Models/A1'; NEW=R+'unity_a1_v5'; BK=R+'unity_backup_1223y'
VC={'-1_-1','-1_0','0_-1','0_0'}
os.makedirs(BK,exist_ok=True)
L=json.load(open(f'{U}/A1_layout.json',encoding='utf-8')); N=json.load(open(f'{NEW}/A1_layout.json',encoding='utf-8'))
if not os.path.exists(f'{BK}/A1_layout.json'): shutil.copy2(f'{U}/A1_layout.json',f'{BK}/A1_layout.json')
KEEP=lambda c: c['fbx'].startswith(('A1B_V_Hills','A1S_'))
done={c.get('cell') for c in N['cells'] if not c.get('skip')}; print('cells in new',len(done&VC),'missing',sorted(VC-done))
def files(c): return [f for f in set([c['fbx']]+(c.get('lods') or [])+[c.get('albedo'),c.get('normal')]) if f]
CC=VC; old=[c for c in L['cells'] if c.get('cell') in CC and not KEEP(c)]; mv=0
for c in old:
    for f in files(c):
        for e in('','.meta'):
            if os.path.exists(f'{U}/{f}{e}'): shutil.move(f'{U}/{f}{e}',f'{BK}/{f}{e}'); mv+=1
for p in glob.glob(f'{U}/A1H_*'): shutil.move(p,f'{BK}/{os.path.basename(p)}')
newc=[c for c in N['cells'] if c.get('cell') in CC and not c.get('skip') and not KEEP(c)]; cp=0; miss=[]
for c in newc:
    for f in files(c):
        if os.path.exists(f'{NEW}/{f}'): shutil.copy2(f'{NEW}/{f}',f'{U}/{f}'); cp+=1
        else: miss.append(f)
h=0
for d in('m2','hv'):
    for p in glob.glob(R+f'pave-trial/{d}/A1H_*.fbx'): shutil.copy2(p,U); h+=1
for p in glob.glob(f'{U}/A1T_*'): shutil.move(p,f'{BK}/{os.path.basename(p)}')
tn=0
for p in glob.glob(R+'pave-trial/tex3/A1T_*'):
    b=os.path.basename(p); shutil.copy2(p,f'{U}/'+(b[:-6]+'_Normal.png' if b.endswith('_N.png') else b)); tn+=1
J=json.load(open(R+"pave-trial/A1_smoke.json")); J["smoke"]=[k for k in J["smoke"] if k["hi"][1]-k["lo"][1]>1]; json.dump(J,open(f"{U}/A1_smoke.json","w")); print('A1T',tn)
L['cells']=[c for c in L['cells'] if c.get('cell') not in CC or KEEP(c)]+newc
ALL=set(open(R+'pave-trial/vc.txt').read().strip().split(',')); PF=set(json.load(open(R+'pave-trial/protofam.json'))); base=lambda n: n if n in PF else n.rsplit('_m',1)[0]
n0=len(L['instances']); L['instances']=[i for i in L['instances'] if not (base(i['proto']) in PF and f"{math.floor(i['pos'][0]/50)}_{math.floor(i['pos'][2]/50)}" in ALL)]
L['instances']=[i for i in L['instances'] if 'MS02_' not in i['proto'] or 'Canopy' not in i['proto']]
L.setdefault('notes',[]).append('12/23 全村：石頭、木頭、屋瓦、牆、地面、土路、石板、陶罐、茅草改即時材質；其他每物件一塊方格；舊檔在 unity_backup_1223x')
json.dump(L,open(f'{U}/A1_layout.json','w',encoding='utf-8'),ensure_ascii=False)
print('MERGE old',len(old),'moved',mv,'new',len(newc),'copied',cp,'A1H',h,'inst',n0,'->',len(L['instances']),'missing',miss[:5])
