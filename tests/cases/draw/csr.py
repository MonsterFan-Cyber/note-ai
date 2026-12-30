"""Verify zero-based CSR row pointers, indirect gathers and empty-row reduction."""
from pathlib import Path
# Tested with Python 3.11.15, NumPy 2.4.6, Matplotlib 3.10.9, Pillow 12.2.0.
import numpy as np
from note_draw import Page, space, label, box, arrow, BLUE, TEAL, INK, SOFT, MINT, SKY, GOLD, SAND

A=np.array([[0,2,0,3,0],[0,0,0,0,0],[4,0,5,0,6],[0,0,0,7,0]])
x=np.array([2,4,3,1,5])
row,col=np.nonzero(A)
val=A[row,col]
ptr=np.r_[0,np.bincount(row,minlength=len(A)).cumsum()]
y=np.zeros(len(A),dtype=int)
for i in range(len(A)):
    for k in range(ptr[i],ptr[i+1]):
        y[i]+=val[k]*x[col[k]]
np.testing.assert_equal(y,A@x)
np.testing.assert_equal(ptr,[0,2,2,5,6])
np.testing.assert_equal(y,[11,0,53,7])
focus=2
ids=np.arange(ptr[focus],ptr[focus+1])
np.testing.assert_equal(col[ids],[0,2,4])
terms=" + ".join(f"{val[k]}×{x[col[k]]}" for k in ids)

q=Page("SPARSE LINEAR ALGEBRA    /    CSR    ×    VECTOR","CSR 稀疏矩阵乘向量的索引访问",
       "教学示例  ·  下标从 0 开始  ·  行指针给出非零项的起止位置，列索引决定从向量 x 的哪里取数",
       height=7.3)
ax=q.panel(0, f"第 {focus} 行访问 k ∈ [{ptr[focus]}, {ptr[focus+1]})，依次读取 "+ "、".join(f"x[{col[k]}]" for k in ids),
           f"第 1 行的两个边界相同，区间 [{ptr[1]}, {ptr[2]}) 为空。累加器保持初值 0，写入 y[1]。")
space(ax,(0,17),(0,7.9),False)
for xx,txt in [(3.1,"稠密矩阵 A"),(10.55,"按行压缩的非零项"),(15.74,"结果 y")]:
    label(ax,xx,7.36,txt,BLUE,14,weight="bold")
for j in range(A.shape[1]):
    label(ax,1.30+.91*j,6.52,j,BLUE,11)
for i,a in enumerate(A):
    yy=5.64-i*1.04
    label(ax,.39,yy,i,BLUE,12)
    for j,value in enumerate(a):
        fill=(SAND if i==focus else SKY) if value else SOFT
        box(ax,.845+.91*j,yy-.51,.91,1.02,fill,"white",value,13)
    label(ax,14.91,yy,i,BLUE,12)
    box(ax,15.28,yy-.51,1.08,1.02,SAND if i==focus else SOFT,"white",y[i],14)
for i,p in enumerate(ptr):
    xx=8.92+.84*i
    label(ax,xx,6.63,i,BLUE,11)
    box(ax,xx-.42,5.43,.84,.86,SAND if i in (focus,focus+1) else SOFT,"white",p,13)
for yy,txt in [(5.86,"row_ptr"),(4.79,"k"),(4.03,"val"),(3.15,"col"),(1.51,"x")]:
    label(ax,7.93,yy,txt,TEAL,12,ha="right")
for k,(a,j) in enumerate(zip(val,col)):
    xx=8.92+.84*k
    label(ax,xx,4.79,k,GOLD if k in ids else BLUE,11)
    for yy,v in [(4.03,a),(3.15,j)]:
        box(ax,xx-.42,yy-.44,.84,.88,SAND if k in ids else SKY,"white",v,13)
    if k in ids:
        arrow(ax,(xx,2.7),(8.92+.84*j,1.98),GOLD,mutation_scale=12)
for j,value in enumerate(x):
    xx=8.92+.84*j
    active=j in col[ids]
    box(ax,xx-.42,1.07,.84,.88,MINT if active else SOFT,"white",value,13)
    label(ax,xx,.72,j,TEAL,11)
label(ax,3.10,1.47,"第 2 行的加权和",TEAL,12)
label(ax,3.10,.72,f"{terms} = {y[focus]}",INK,14,weight="bold")
q.save(Path(__file__).with_suffix(""),proof=Path(__file__).parent/"proof")
print("CSR",ptr,col,val,y)
