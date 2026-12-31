#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Simon Peter
"""Check a UFS2 image the way fsck does, on systems without fsck_ffs: who uses
each fragment and inode, compared with the free maps, the counters and the
fragment and cluster summaries. It repairs nothing.

usage: check_ufs.py <raw image>"""
import collections
import mmap
import struct
import sys

import numpy as np

if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
    sys.exit(__doc__)


class FS:
    def __init__(s,img):
        s.b=img; o=65536; g=lambda off,f='<i':struct.unpack_from(f,img,o+off)[0]
        assert g(1372)==0x19540119,hex(g(1372))
        s.iblk=g(16); s.ncg=g(44); s.bs=g(48); s.fs=g(52); s.fpg=g(188); s.ipg=g(184); s.nindir=s.bs//8
    def ino(s,i):
        cg,r=divmod(i,s.ipg); return (cg*s.fpg+s.iblk)*s.fs+r*256
    def st(s,i):
        o=s.ino(i); b=s.b
        mode,nl,uid,gid,blk,size,blocks=struct.unpack_from('<HHIIIQQ',b,o); at,mt=struct.unpack_from('<qq',b,o+32)
        return mode,nl,uid,gid,size,at,mt,o
    def blocks(s,i,size,o):
        n=(size+s.bs-1)//s.bs; out=list(struct.unpack_from('<12q',s.b,o+112))[:n]
        ind=struct.unpack_from('<3q',s.b,o+208)
        def rd(b,l):
            for x in struct.unpack_from('<%dq'%s.nindir,s.b,b*s.fs):
                if len(out)>=n: return
                if l: rd(x,l-1)
                else: out.append(x)
        for l in range(3):
            if len(out)<n: rd(ind[l],l)
        return out
    def data(s,i):
        mode,nl,u,g,size,at,mt,o=s.st(i)
        if mode>>12==10 and size<120: return bytes(s.b[o+112:o+112+size])
        r=b''.join(bytes(s.b[x*s.fs:x*s.fs+s.bs]) if x else b'\0'*s.bs for x in s.blocks(i,size,o)); return r[:size]
    def walk(s,i=2,p=''):
        d=s.data(i); q=0
        while q<len(d):
            n,rl,t,nl=struct.unpack_from('<IHBB',d,q)
            if rl==0: break
            nm=d[q+8:q+8+nl].decode('utf8','replace'); q+=rl
            if n==0 or nm in('.','..'): continue
            yield p+'/'+nm,n
            if s.st(n)[0]>>12==4: yield from s.walk(n,p+'/'+nm)

fh=open(sys.argv[1],'rb'); m=mmap.mmap(fh.fileno(),0,access=mmap.ACCESS_READ); f=FS(m); O=65536
i32=lambda o:struct.unpack_from('<i',m,O+o)[0]; i64=lambda o:struct.unpack_from('<q',m,O+o)[0]
sblk,cblk,dblk,cssize,csaddr,size,frag=i32(8),i32(12),i32(20),i32(156),i64(1096),i64(1080),f.bs//f.fs
bad=0; used=np.zeros(size,np.uint8)
def take(b,n):
    used[b:b+n]+=1
for c in range(f.ncg): take(c*f.fpg+(sblk if c else 0),dblk-(sblk if c else 0))
take(csaddr,-(-cssize//f.fs)); inodes={2}; dirs=1; links=collections.Counter(); links[2]=0
allp=[('',2)]+list(f.walk())
seen=set()
for p,n in allp:
    mode,nl,u,g,sz,a,t,o=f.st(n); inodes.add(n)
    if n in seen: continue
    seen.add(n); k=mode>>12
    if k in(1,2,3,4,6)and k!=4 or k==12 or (k==10 and sz<120): cnt=0
    else:
        cnt=0; nb=-(-sz//f.bs)
        for x,b in enumerate(f.blocks(n,sz,o)):
            c=frag if x>=12 else min(frag,-(-(sz-x*f.bs)//f.fs))
            if b: take(b,c); cnt+=c
        ind=struct.unpack_from('<3q',m,o+208)
        def walk(b,l,left):
            global cnt2
            r=1; take(b,frag)
            if l:
                for x in struct.unpack_from('<%dq'%f.nindir,m,b*f.fs):
                    if x: r+=walk(x,l-1,0)
            return r
        for l in range(3):
            if ind[l]: cnt+=frag*walk(ind[l],l,0)
    blk=struct.unpack_from('<Q',m,o+24)[0]
    if blk!=cnt*f.fs//512: bad+=1; print('di_blocks',p,blk,cnt*8)
    if k==4: dirs+=n!=2
if (used>1).any(): bad+=1; print('used twice',np.nonzero(used>1)[0][:5])
tot=[0]*4; al=np.zeros(f.ncg*f.ipg,bool); al[list(inodes)]=True; al[:2]=True; wasted=0
for c in range(f.ncg):
    q=(c*f.fpg+cblk)*f.fs; g=lambda o:struct.unpack_from('<i',m,q+o)[0]; assert g(4)==0x90255
    n=g(20); fr=np.unpackbits(np.frombuffer(m,np.uint8,(n+7)//8,q+g(96)),bitorder='little')[:n].astype(bool); us=used[c*f.fpg:c*f.fpg+n]>0
    if (fr==us).any(): bad+=1; print('cg',c,'fragments used but free',int((fr&us).sum()),'free but not marked so',int((~fr&~us).sum()))
    B=~us[:n//frag*frag].reshape(-1,frag); full=B.all(1); nb=int(full.sum()); nf=int((~us).sum())-nb*frag
    s=[0]*8
    for r in B[~full&B.any(1)]:
        for run in ''.join('1' if x else '0' for x in r).split('0'):
            if run: s[len(run)]+=1
    iu=np.unpackbits(np.frombuffer(m,np.uint8,f.ipg//8,q+g(92)),bitorder='little').astype(bool); mine=al[c*f.ipg:(c+1)*f.ipg]
    if (iu!=mine).any(): bad+=1; print('cg',c,'inode map',int((iu!=mine).sum()))
    have=[g(28),g(32),g(36)]; want=[nb,int((~mine).sum()),nf]; cs=struct.unpack_from('<4i',m,csaddr*f.fs+16*c)
    if have!=want or list(cs[1:])!=want or cs[0]!=g(24): bad+=1; print('cg',c,'counts',have,'should be',want,'summary',cs)
    if s[1:]!=[g(52+4*i) for i in range(1,8)]: bad+=1; print('cg',c,'fragment sums',s,[g(52+4*i) for i in range(8)])
    if g(112):
        cm=np.unpackbits(np.frombuffer(m,np.uint8,(g(112)+7)//8,q+g(108)),bitorder='little')[:g(112)].astype(bool)
        if (cm[:len(full)]!=full[:len(cm)]).any(): bad+=1; print('cg',c,'cluster map')
        mx=i32(168) and struct.unpack_from('<i',m,O+1316)[0]; runs=collections.Counter(); r=0
        for x in list(full)+[False]:
            if x: r+=1
            elif r: runs[r]+=1; r=0
        L=(g(108)-g(104))//4-1; ws=[sum(v for k,v in runs.items() if min(k,L)==i) for i in range(1,L+1)]; hs=[g(g(104)+4*i) for i in range(1,L+1)]
        if ws!=hs: bad+=1; print('cg',c,'cluster sums',ws,hs)
    tot=[a+b for a,b in zip(tot,[g(24)]+want)]
ct=list(struct.unpack_from('<4q',m,O+1008))
if ct!=tot or ct[0]!=dirs: bad+=1; print('totals',ct,tot,dirs)
print('problems',bad,'| MB used %d free %d'%((used>0).sum()*f.fs/1e6,(used==0).sum()*f.fs/1e6),'| dirs',dirs,'inodes free',ct[2])
sys.exit(bad>0)
