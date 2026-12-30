"""Token-choice top-2 routing with no capacity drops and scalar experts."""
from pathlib import Path
# Tested with Python 3.11.15, NumPy 2.4.6, Matplotlib 3.10.9, Pillow 12.2.0.
import numpy as np
from note_draw import Page, space, label, box, arrow, BLUE, TEAL, INK, SOFT, MINT, SKY, GOLD, SAND

names="ABC"
x=np.array([2,3,4])
probs=np.array([[.63,.27,.10],[.1,.54,.36],[.10,.18,.72]])
np.testing.assert_allclose(probs.sum(1),1)
keep=np.argsort(-probs,axis=1)[:,:2]
mask=np.zeros_like(probs,dtype=bool)
np.put_along_axis(mask,keep,True,axis=1)
w=np.where(mask,probs,0)
w/=w.sum(axis=1,keepdims=True)
np.testing.assert_allclose(w.sum(1),1)
experts,tokens=np.nonzero(mask.T)
outputs=(experts+1)*x[tokens]
y=np.zeros_like(x,dtype=float)
np.add.at(y,tokens,w[tokens,experts]*outputs)
np.testing.assert_allclose(y,[2.6,7.2,11.2])
np.testing.assert_equal(np.bincount(experts),[1,3,2])
np.testing.assert_equal(np.bincount(tokens),[2,2,2])

q=Page("MIXTURE OF EXPERTS    /    TOP-2", "MoE 路由与专家分配",
       "教学示例  ·  每个词元选概率最高的两位专家，入选概率重新归一化  ·  专家容量充足，所有路由均保留",
       height=7.15)
ax=q.panel(0,"三个词元分成六个任务，按专家分组计算，再按原词元合并",
           "E1 收到三个任务，E0 只收到一个。即使各词元选取的专家数量相同，专家负载也会不同。")
space(ax,(0,15),(0,7.4),False)
for xx,txt in [(2.1,"词元与路由概率"),(7.5,"专家批次与输出"),(12.7,"加权合并")]:
    label(ax,xx,6.93,txt,BLUE,14,weight="bold")
colors=[BLUE,TEAL,GOLD]
fills=[SKY,MINT,SAND]
for e in range(3):
    label(ax,1.52+e*1.04,6.16,f"E{e}",size=12)
ys=[5.33,3.10,.87]
for t,(cy,c,f) in enumerate(zip(ys,colors,fills)):
    label(ax,.51,cy,names[t],c,15,weight="bold")
    label(ax,.51,cy-.65,f"x={x[t]}",INK,11)
    for e in range(3):
        xx=1.52+e*1.04
        on=mask[t,e]
        box(ax,xx-.49,cy-.43,.98,.86,f if on else SOFT,c if on else "white",f"{probs[t,e]:.2f}",11.5)
        if on: label(ax,xx,cy-.79,f"{w[t,e]:.1f}",c,12,weight="bold")
    ids=np.flatnonzero(tokens==t)
    terms=" + ".join(f"{w[t,experts[i]]:.1f}×{outputs[i]}" for i in ids)
    box(ax,11.05,cy-.66,3.45,1.32,f)
    label(ax,12.775,cy+.23,terms,INK,12)
    label(ax,12.775,cy-.30,f"{names[t]}   →   {y[t]:g}",c,13,weight="bold")
label(ax,7.55,6.16,"输入     专家函数       输出",size=11.5)
for i,(t,e,out) in enumerate(zip(tokens,experts,outputs)):
    yy=5.38-.81*i-.32*e
    c,f=colors[t],fills[t]
    box(ax,5.75,yy-.37,3.5,.74,f)
    label(ax,6.2,yy,names[t],c,13,weight="bold")
    label(ax,7.5,yy,f"E{e}   {e+1}x",INK,12)
    label(ax,8.77,yy,out,c,13,weight="bold")
    sign=.15 if i==np.flatnonzero(tokens==t)[0] else -.15
    arrow(ax,(4.15,ys[t]+sign),(5.73,yy),c,lw=1.5)
    arrow(ax,(9.28,yy),(11.03,ys[t]+sign),c,lw=1.5)
q.save(Path(__file__).with_suffix(""),proof=Path(__file__).parent/"proof")
print("MoE",experts,tokens,w,y)
