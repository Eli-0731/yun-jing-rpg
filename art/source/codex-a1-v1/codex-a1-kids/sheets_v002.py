import bpy,numpy as np,os,sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
for group,N in [('check',3),('close',2),('turn',2)]:
 if group not in sys.argv:continue
 rows=3 if group=='close' else 2
 sheets=[]
 for i in range(N*rows):
  im=bpy.data.images.load(os.path.abspath('proofs/v002/'+group+str(i)+'.png'))
  w,h=im.size
  a=np.empty(w*h*4,'f');im.pixels.foreach_get(a)
  sheets.append(a.reshape(h,w,4))
  bpy.data.images.remove(im)
 g=w//110
 out=np.zeros((rows*h+(rows-1)*g,N*w+(N-1)*g,4),'f');out[:]=(.94,.91,.85,1)
 for i,a in enumerate(sheets):
  x=i%N*(w+g);y=(rows-1-i//N)*(h+g);out[y:y+h,x:x+w]=a
 im=bpy.data.images.new(group,out.shape[1],out.shape[0],alpha=False);im.pixels.foreach_set(out.ravel());im.update()
 im.file_format='PNG';im.filepath_raw=os.path.abspath(('proofs/v002/' if 'fast' in sys.argv else 'out/')+group+'_v002.png');im.save()
