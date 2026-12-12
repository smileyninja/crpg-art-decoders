import sys,struct
def idx(path):
    d=open(path,'rb').read()
    n=struct.unpack('<H',d[:2])[0]
    raw=bytearray(d[2:2+n*8]); seed=0xac
    for i in range(len(raw)):
        raw[i]=((((raw[i]<<2)|(raw[i]>>6))&0xff)+seed)&0xff; seed+=0x67
    ents=[]
    for i in range(n):
        e=raw[i*8:i*8+8]
        id_=struct.unpack('<H',e[:2])[0]
        off=struct.unpack('<I',bytes(e[2:5])+b'\0')[0]
        sz=struct.unpack('<H',e[5:7])[0]
        ents.append((id_,off,sz,e[7]))
    return d,ents
if __name__=='__main__':
    d,e=idx(sys.argv[1])
    print(len(d),'bytes,',len(e),'entries; first 12:')
    for x in e[:12]: print('id=%04x off=%d size=%d pad=%d'%x)
    bad=[x for x in e if x[3] or x[1]+x[2]>len(d)]
    print('entries failing sanity (pad!=0 or out of range):',len(bad))
    print('max size',max(x[2] for x in e))
