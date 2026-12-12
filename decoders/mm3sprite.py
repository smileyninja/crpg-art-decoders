"""MM3 sprite decoder. decode_file(data) -> frames [(w,h,{(x,y):colour})]. See docs/FORMATS.md."""
"""MM3 sprite decoder, 2-bit opcode hypothesis (op>>6): 0 literal n+1, 1 = CLASS40, 2 skip n+1, 3 repeat n+3.
n = op & 0x3f. Line header: uint16 len (bytes after it), uint16 x. len==0 -> uint16 skip-count follows."""
import struct
def decode_cell(data, off, canvas, c40, strict_w=True):
    xo,w,yo,h=struct.unpack_from('<4H',data,off); p=off+8; y=yo; yc=h
    while yc>0:
        L=struct.unpack_from('<H',data,p)[0]; p+=2
        if L==0:
            y+=1; yc-=1; continue        # MM3: a zero length word is one blank line (no skip count)
        x=struct.unpack_from('<H',data,p)[0]; p+=2; bc=2; start=p
        while bc<L:
            op=data[p]; p+=1; bc+=1; n=op&0x3f; k=op>>6
            if k==0 or (k==1 and c40=='lit7'):
                for _ in range((op&0x7f)+1): canvas[(x,y)]=data[p]; p+=1; bc+=1; x+=1
            elif k==2: x+=n+1
            elif k==3:
                v=data[p]; p+=1; bc+=1
                for _ in range(n+3): canvas[(x,y)]=v; x+=1
            else:
                if c40=='pair':
                    a,b=data[p],data[p+1]; p+=2; bc+=2
                    for _ in range(n+2): canvas[(x,y)]=a; x+=1; canvas[(x,y)]=b; x+=1
                elif c40=='copy':
                    back=struct.unpack_from('<H',data,p)[0]; p+=2; bc+=2; s=p-back
                    if s<0: raise ValueError('copy<0')
                    for i in range(n+4): canvas[(x,y)]=data[s+i]; x+=1
                elif c40=='rep2':
                    v=data[p]; p+=1; bc+=1
                    for _ in range(n+1): canvas[(x,y)]=v; x+=1
                elif c40=='none': raise ValueError('class40 used')
        if bc!=L: raise ValueError('len mismatch')
        if strict_w and x>xo+w+1: raise ValueError('overflow width %d>%d'%(x,xo+w))
        y+=1; yc-=1
    return xo+w,yo+h
def decode_file(data,c40='lit7',strict_w=True):
    cnt=struct.unpack_from('<H',data,0)[0]
    if cnt==0 or 2+cnt*4>len(data): raise ValueError('bad count')
    fr=[]
    for i in range(cnt):
        o1,o2=struct.unpack_from('<2H',data,2+i*4)
        if o1>=len(data) or o2>=len(data): raise ValueError('offset')
        cv={}; W,H=decode_cell(data,o1,cv,c40,strict_w)
        if o2:
            W2,H2=decode_cell(data,o2,cv,c40,strict_w); W,H=max(W,W2),max(H,H2)
        fr.append((W,H,cv))
    return fr
