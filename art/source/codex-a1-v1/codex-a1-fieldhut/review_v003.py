"""Render the saved LOD0 models. check and close use identical lighting."""
from pathlib import Path
src=Path(__file__).with_name('review_v002.py').read_text('utf-8-sig')
exec(src[:src.index("if 'check' in shots:")].replace('v002','v003'))
import numpy as np
s.cycles.transparent_max_bounces=112
s.cycles.samples=20
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.03
s.cycles.max_bounces=3
s.view_settings.exposure=.21
for ob in list(s.objects):
 if ob.type=='MESH' and ob!=floor:ob.hide_render=True
if 'draft' in shots:
 s.render.resolution_percentage=55
 s.cycles.samples=6
if 'check' in shots:
 for key,x,angle in zip(sorted(items),[-6.79,-3.06,1.27,5.53,8.2],[-24,17,-12,13,-13]):
  place(key,x,0,0,angle)
 frame('check',4640,1240,18.95,(.28,0,1.68),(0,-1,.41))
if 'close' in shots:
 hide()
 rack=place('QF02a',0,0,0)
 frame('fold',1680,1090,.878,(-1.853,-.064,1.554),(-.59,-1,.52))
 frame('ear',1680,1090,.392,(1.977,-.51,.363),(.05,-1,.145))
 hide()
 place('QF02b',0,0,0)
 frame('short',1680,1090,2.19,(.018,-.376,.407),(-.22,-1,.40))
 hide()
 place('QF02c',0,0,0)
 frame('stack',1680,1090,1.384,(-.454,-.115,.76),(.31,-1,.19))
 tiles=[('fold',0,1),('ear',1,1),('short',0,0),('stack',1,0)]
 for key,x,y in tiles:
  im=bpy.data.images.load(str(out.parent/'.bl-local'/(key+'_v003.png')))
  w,h=im.size
  if key=='fold':
   sheet=np.full((h*2+8,w*2+8,4),.103,'f');sheet[:,:,3]=1
  buf=np.empty(w*h*4,'f');im.pixels.foreach_get(buf)
  x*=w+8;y*=h+8
  sheet[y:y+h,x:x+w]=buf.reshape(h,w,4)
 im=bpy.data.images.new('Details',width=sheet.shape[1],height=sheet.shape[0],alpha=False)
 im.pixels.foreach_set(sheet.ravel());im.filepath_raw=str(out/'close_v003.png');im.file_format='PNG';im.save()
