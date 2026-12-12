# Compact Ethereum Keccak-256 helper; adapted from the earlier private EVM study.
MASK = (1 << 64) - 1
ROT = (0,1,62,28,27,36,44,6,55,20,3,10,43,25,39,41,45,15,21,8,18,2,61,56,14)
RC = (0x1,0x8082,0x800000000000808a,0x8000000080008000,0x808b,0x80000001,
      0x8000000080008081,0x8000000000008009,0x8a,0x88,0x80008009,0x8000000a,
      0x8000808b,0x800000000000008b,0x8000000000008089,0x8000000000008003,
      0x8000000000008002,0x8000000000000080,0x800a,0x800000008000000a,
      0x8000000080008081,0x8000000000008080,0x80000001,0x8000000080008008)

def rotate(x,n):
    return ((x<<n) | (x>>(64-n))) & MASK

def keccak(b):
    unit=136
    data=bytearray(b)+bytearray([1])
    data+=b"\0"*((-len(data))%unit)
    data[-1]|=128
    a=[0]*25
    for i in range(0,len(data),unit):
        for j in range(17):
            a[j]^=int.from_bytes(data[i+8*j:i+8*(j+1)],"little")
        for rc in RC:
            c=[a[x]^a[x+5]^a[x+10]^a[x+15]^a[x+20] for x in range(5)]
            d=[c[(x-1)%5]^rotate(c[(x+1)%5],1) for x in range(5)]
            t=[0]*25
            for y in range(5):
                for x in range(5):
                    z=x+5*y
                    t[y+5*((2*x+3*y)%5)]=rotate(a[z]^d[x],ROT[z])
            for y in range(5):
                for x in range(5):
                    a[x+5*y]=t[x+5*y]^((~t[(x+1)%5+5*y])&t[(x+2)%5+5*y])
            a[0]^=rc
    return b"".join(x.to_bytes(8,"little") for x in a[:4])
