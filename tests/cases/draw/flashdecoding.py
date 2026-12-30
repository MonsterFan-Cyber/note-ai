"""Single-query scalar attention using symbolic log scores and 3-way parallel reduction."""
from pathlib import Path
# Tested with Python 3.11.15, NumPy 2.4.6, Matplotlib 3.10.9, Pillow 12.2.0.
import numpy as np
from note_draw import Page, space, label, box, arrow, BLUE, TEAL, INK, SOFT, MINT, SKY, GOLD, SAND

exp_s = np.array([1,2,1,4,1,1,2,3])
s = np.log(exp_s)
v = np.array([1,3,1,5,2,2,1,3])
width = 3
chunks = [np.arange(i,min(i+width,len(v))) for i in range(0,len(v),width)]
np.testing.assert_equal(np.concatenate(chunks),np.arange(len(v)))
def reduce(logits):
    L, O = [], []
    for ids in chunks:
        maximum = logits[ids].max()
        weights = np.exp(logits[ids]-maximum)
        O.append(weights@v[ids]/weights.sum())
        L.append(maximum + np.log(weights.sum()))
    L = np.array(L)
    mix = np.exp(L - np.logaddexp.reduce(L))
    np.testing.assert_allclose(mix.sum(),1)
    return L,np.array(O),mix,mix@O

L,O,mix,y=reduce(s)
mass = np.rint(np.exp(L)).astype(int)
den = mass.sum()
num = int(exp_s@v)
np.testing.assert_allclose(y,num/exp_s.sum())
np.testing.assert_allclose(reduce(s+1000)[-1],y)
np.testing.assert_allclose(mass,[4,6,5])
np.testing.assert_allclose(O,[2,4,2.2])
np.testing.assert_allclose(mix,mass/den)

q=Page("ATTENTION    /    FLASHDECODING", "FlashDecoding 序列分块与跨块归约",
       "教学示例  ·  单个查询，8 对键值  ·  s 为缩放后的注意力分数，V 为标量  ·  末块斜线位置不参与计算",
       height=7.65)
ax=q.panel(0, "沿序列轴并行处理三块，每块返回局部输出 O 和对数归一化因子 L",
           "归约权重来自各块的指数和。块内只需保留 O 和 L，即可合并出全序列的注意力输出。")
space(ax,(0,12),(0,6.8),False)
for y0,t in [(6.33,"位置"),(5.62,r"$e^{s}$"),(4.92,"V"),(3.55,"块内"),(2.03,"权重")]:
    label(ax,.58,y0,t,TEAL,13,weight="bold")

for block,(ids,fill,edge) in enumerate(zip(chunks,[SKY,MINT,SAND],[BLUE,TEAL,GOLD])):
    x0=1.1+block*3.65
    mid=x0+1.6

    for k in range(width):
        x=x0+k*(3.2/width)
        w=3.2/width
        if k>=len(ids):
            box(ax,x,4.57,w,1.4,SOFT,"#98a9ba",hatch="///")
            continue
        i=ids[k]
        label(ax,x+w/2,6.33,i,edge,12)
        for v0,cy in [(exp_s[i],5.62),(v[i],4.92)]:
            box(ax,x,cy-.35,w,.7,fill,"white",v0,14)
    arrow(ax,(mid,4.55),(mid,4.06),edge)
    box(ax,x0,3.10,3.2,.95,"white",edge,lw=1.2)
    label(ax,mid,3.55,rf"$O_{block} = {int(exp_s[ids]@v[ids])}/{mass[block]} = {O[block]:g} \quad L_{block} = \ln {mass[block]}$",INK,12)
    arrow(ax,(mid,3.08),(mid,2.58),edge)
    box(ax,x0,1.55,3.2,1.0,fill)
    label(ax,mid,2.03,rf"$e^{{L_{block}}} / \sum_j e^{{L_j}} = {mass[block]} / {den}$",INK,13)
    arrow(ax,(mid,1.52),(mid+(6.35-mid)*.5,1.0),edge)
formula = " + ".join(f"{z} \\cdot {o:g}" for z,o in zip(mass,O))
box(ax,1.08,.04,10.55,.91,SOFT)
label(ax,6.35,.485,rf"$O = ({formula}) / {den} = {num}/{den} \approx {y:.4f}$",TEAL,16)
q.save(Path(__file__).with_suffix(""),proof=Path(__file__).parent/"proof")
print("FlashDecoding",mass,O,y)
