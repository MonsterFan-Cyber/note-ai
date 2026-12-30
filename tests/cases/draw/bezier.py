"""Three de Casteljau reductions evaluated against the Bernstein basis."""
from pathlib import Path
import numpy as np
from note_draw import Page, space, path, label, BLUE, TEAL, INK, RED

out = Path(__file__).resolve().parent
P = np.array([[0,0],[1,4],[5,4],[6,0]], dtype=float)
t = .4
def levels(u):
    v = [P]
    while len(v[-1]) > 1:
        points = v[-1]
        v.append((1-u)*points[:-1] + u*points[1:])
    return v
_, Q, R, (B,) = levels(t)
u = np.linspace(0,1,401)
curve = np.array([levels(v)[-1][0] for v in u])
bernstein = np.stack([(1-u)**3, 3*u*(1-u)**2, 3*(1-u)*u**2, u**3], axis=1)
np.testing.assert_allclose(curve, bernstein @ P, atol=1e-14)
np.testing.assert_allclose(B, curve[round(t*400)])
np.testing.assert_array_equal(curve[[0,-1]], P[[0,-1]])
np.testing.assert_allclose(R[1]-R[0], np.array([(1-t)**2,2*t*(1-t),t*t]) @ np.diff(P,axis=0))
print("de Casteljau:", Q.tolist(), R.tolist(), B.tolist(), "max residual", np.max(abs(curve-bernstein@P)))

p = Page("COMPUTATIONAL GEOMETRY    /    DE CASTELJAU","de Casteljau 算法如何构造三次 Bézier 曲线",
         f"教学示例  ·  取 t = {t:g}。从左到右，在每对相邻点的连线上前进 {t:.0%}。重复三轮，得到曲线上的一个点。",cols=2,height=6.7)

def mark(ax, points, offsets, name, color, marker):
    ax.scatter(*points.T,marker=marker,s=66,color=color,edgecolors="white",linewidth=1,zorder=6)
    for i, (xy, delta) in enumerate(zip(points,offsets)):
        txt = rf"${name}_{i}$" if name else r"$B$"
        label(ax,*(xy+delta),txt,color,14)

for i in range(2):
    if i == 0:
        ax = p.panel(0, "第一轮   /   4 个控制点生成 3 个分点", r"$Q_i=0.6P_i+0.4P_{i+1},\quad i=0,1,2$")
    else:
        ax = p.panel(1, "第二、三轮   /   先取两个分点，再取曲线点",
                     rf"$R_i=0.6Q_i+0.4Q_{{i+1}},\quad B=0.6R_0+0.4R_1$")
    space(ax,(-.65,6.65),(-.83,4.82))
    path(ax,P,"#72869b",ls="--",lw=1.6)
    path(ax,Q,TEAL,lw=2.2)
    if not i:
        for j, (xy, delta) in enumerate(zip(P,[(.06,-.43),(-.12,.43),(.12,.43),(-.06,-.43)])):
            label(ax,*(xy+delta),rf"$P_{j}({xy[0]:g},{xy[1]:g})$",INK,13)
        ax.scatter(*P.T,s=54,color=INK,zorder=5)
        label(ax,3,.8,rf"$Q_0=({Q[0,0]:g},{Q[0,1]:g})$",TEAL,14)
    else:
        path(ax,R,BLUE,lw=2.2)
        path(ax,curve,RED,lw=2.6)
        mark(ax,R,[(-.29,.34),(.28,.31)],"R",BLUE,"s")
        mark(ax,B[None,:],[(.13,-.42)],"",RED,"o")
        label(ax,3,.76,rf"$B({t:g})=({B[0]:g},{B[1]:g})$",RED,15)
        label(ax,3,-.27,"改变 t，红点沿整条曲线移动",RED,12)
    mark(ax,Q,[(-.45,.05),(0,.44),(.45,.05)],"Q",TEAL,"D")
p.save(out/"bezier", proof=out/"proofs")

