import os, sys, struct, numpy as np
from oled import OUT
from PIL import Image
name=sys.argv[1]; idx=[int(a) for a in sys.argv[2:]]
b=open(os.path.join(OUT, f'{name}.bin'),'rb').read()
n=struct.unpack_from('<H',b,0)[0]; off=2+2*n
def frame(i):
    f=np.frombuffer(b,np.uint8,6656,off+i*6656)
    lv=np.empty(208*64,np.uint8); lv[0::2]=f&15; lv[1::2]=f>>4
    g=(lv.reshape(64,208)*17).astype(np.uint8)
    return Image.fromarray(np.kron(g,np.ones((3,3),np.uint8))).convert('RGB')
out=[frame(i) for i in idx]
w,h=out[0].size
cols=2 if len(out)>3 else 1
rows=(len(out)+cols-1)//cols
s=Image.new('RGB',(w*cols+4*(cols-1),h*rows+4*(rows-1)),(70,0,0))
for k,o in enumerate(out): s.paste(o,((k%cols)*(w+4),(k//cols)*(h+4)))
s.save(os.path.join(OUT, f'{name}_sheet.png'))
