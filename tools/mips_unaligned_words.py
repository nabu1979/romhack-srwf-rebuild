"""Little-endian MIPS word merges for the private instruction-model probe.
Pure byte effects only; caller separately models paired-load forwarding/delay.
"""
def merge(op,old,word,offset):
    if op not in (34,38,42,46) or type(offset)is not int or not 0<=offset<4:
        raise ValueError('unaligned merge opcode/offset')
    if any(type(x)is not int or not 0<=x<=0xffffffff for x in (old,word)):
        raise ValueError('uint32 words')
    if op==34:return ((old&(0x00ffffff>>(offset*8)))|(word<<((3-offset)*8)))&0xffffffff
    if op==38:return ((old&((0xffffff00<<((3-offset)*8))&0xffffffff))|(word>>(offset*8)))&0xffffffff
    if op==42:return (old&((0xffffff00<<(offset*8))&0xffffffff))|(word>>((3-offset)*8))
    return (old&((1<<(offset*8))-1))|((word<<(offset*8))&0xffffffff)
