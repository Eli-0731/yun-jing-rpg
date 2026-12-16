import bpy,numpy as np,os,sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
for group,N in [('check',3),('close',2),('turn',2)]:
 sheets=[]
 for i in range(N*2):
  im=bpy.data.images.load(os.path.abspath('proofs/'+group+str(i)+'.png'))
  w,h=im.size
  a=np.empty(w*h*4,'f');im.pixels.foreach_get(a)
  sheets.append(a.reshape(h,w,4))
  bpy.data.images.remove(im)
 g=w//110
 out=np.zeros((2*h+g,N*w+(N-1)*g,4),'f');out[:]=(.94,.91,.85,1)
 for i,a in enumerate(sheets):
  x=i%N*(w+g);y=(1-i//N)*(h+g);out[y:y+h,x:x+w]=a
 im=bpy.data.images.new(group,out.shape[1],out.shape[0],alpha=False);im.pixels.foreach_set(out.ravel());im.update()
 im.file_format='PNG';im.filepath_raw=os.path.abspath(('proofs/' if 'fast' in sys.argv else 'out/')+group+'.png');im.save()

