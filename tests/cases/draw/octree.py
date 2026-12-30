"""Run with the note-draw scripts directory on PYTHONPATH. No random inputs."""
from itertools import product
from pathlib import Path
# Tested with Python 3.11.15, NumPy 2.4.6, Matplotlib 3.10.9, Pillow 12.2.0.
import numpy as np
from matplotlib.patches import Polygon
from note_draw import Page, space, label, box, arrow, BLUE, TEAL, INK, SOFT, SKY, GOLD, SAND

point = np.array([5,1,7])
lo = np.zeros(3, dtype=int)
states = []
side = 8
for level in range(2):
    k = side//2
    bit = (point >= lo+k).astype(int)
    code = int(bit @ np.array([1,2,4]))
    sub = np.array(list(product([0,1],repeat=3)))
    cells = lo + k*sub
    hits = np.all((point >= cells) & (point < cells+k),axis=1)
    assert hits.sum() == 1 and len(cells)*k**3 == side**3
    np.testing.assert_array_equal(sub[hits][0],bit)
    states.append((lo.copy(),side,bit,code))
    lo += k*bit
    side = k
np.testing.assert_equal(lo, [4,0,6])
assert [s[3] for s in states]==[5,4]
assert side**3 + 7*(side**3 + 4**3) == 8**3

q=Page("3D    /    OCTREE", "Octree 空间递归划分", 
       "教学示例  ·  根立方体 [0,8)³  ·  每轴对半分，高半区记为 1，低半区记为 0  ·  子块编号",
       cols=3,height=6.7)

q.text(.595,1.14,r"$b_x + 2b_y + 4b_z$",size=13)
# Orthographic projection along (1,-1,1). Only exterior faces are drawn.
P=np.array([[np.sqrt(3)/2,np.sqrt(3)/2,0],[-.5,.5,1.]])
np.testing.assert_allclose(P@P.T,np.eye(2)*1.5,atol=1e-14)
for level,(origin,s,b,c) in enumerate(states):
    bits=" + ".join(f"{n}×{v}" for n,v in zip((1,2,4),b))
    ax=q.panel(level, f"{'根节点' if not level else '放大子块 '+str(states[0][3])}   ·   边长 {s} → {s//2}",f"{bits} = {c}")
    space(ax,(-.2,3.8),(-1.98,3.36))
    for fixed,high,shade,hit in [(2,1,SOFT,SAND),(1,0,SKY,"#ffc561"),(0,1,"#d4e4ee","#f4a62f")]:
        dims=[i for i in range(3) if i!=fixed]
        for ij in product([0,1],repeat=2):
            cell=np.zeros(3,dtype=int)
            cell[fixed]=high
            cell[dims]=ij
            verts=np.tile(cell,(4,1))
            verts[:,fixed]=2*high
            verts[:,dims]+=[[0,0],[1,0],[1,1],[0,1]]
            active=np.array_equal(cell,b)
            poly=verts@P.T
            ax.add_patch(Polygon(poly,fc=hit if active else shade,ec=GOLD if active else "#7592ab",lw=1.5 if active else .95,zorder=3 if active else 1))
            if fixed==2:
                label(ax,*poly.mean(axis=0),cell@[1,2,4],INK if active else BLUE,13,weight="bold")
    # Axis triad with the same directions as the projected cube.
    anchor=np.array([.15,-1.34])
    for name,v in zip("xyz",P.T):
        arrow(ax,anchor,anchor+.55*v,INK,lw=1.2,mutation_scale=12)
        label(ax,*(anchor+.74*v),name,INK,11)
ax=q.panel(2, "两次划分后，点 P 落在哪一格？",f"路径   {states[0][3]} → {states[1][3]}     ·     叶块体积 {side**3}")
space(ax,(-1,8.75),(0,10),False)
label(ax,3.9,9.25,f"P = {tuple(map(int,point))}",TEAL,15,weight="bold")
for d,name in enumerate("xyz"):
    y=7.6-2.65*d
    start=states[1][0][d]
    label(ax,-.65,y,name,BLUE,14)
    for j in range(0,8,2):
        hit=j==lo[d]
        box(ax,j,y-.46,2,.92,SAND if hit else (SKY if start<=j<start+4 else SOFT),GOLD if hit else "white")
    ax.scatter(point[d],y,c=INK,s=46,zorder=4)
    label(ax,4,y-1.05,f"{lo[d]} ≤ {name} < {lo[d]+side}",size=12)
q.save(Path(__file__).with_suffix(""),proof=Path(__file__).parent/"proof")
print("Octree", [s[3] for s in states],lo,lo+side)
