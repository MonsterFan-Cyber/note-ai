"""Meridional rays in an ideal, homogeneous, spherical biconvex thick lens, mm."""
from pathlib import Path
import numpy as np
from note_draw import Page, label, space, path, arrow, BLUE, TEAL, INK, SKY

out = Path(__file__).resolve().parent
r, d, n = 40., 16., 1.5
c1 = np.array([r,0])
c2 = np.array([d-r,0])
aperture = 22.
def refract(v, normal, ni, nt):
    # Both v and normal point into the next medium.
    assert v@normal > 0
    tangent = np.array([-normal[1],normal[0]])
    sin_out = (ni/nt)*(v@tangent)
    assert abs(sin_out) < 1
    w = normal*np.sqrt(1-sin_out**2) + tangent*sin_out
    np.testing.assert_allclose(np.linalg.norm(w),1)
    np.testing.assert_allclose(ni*(v@tangent),nt*(w@tangent),atol=1e-14)
    return w

def trace(h):
    assert abs(h) <= aperture
    a = np.array([r-np.sqrt(r*r-h*h),h])
    n1 = (c1-a)/r
    v = refract(np.array([1.,0.]),n1,1,n)
    q = a-c2
    distance = -(q@v)+np.sqrt((q@v)**2+r*r-q@q)
    assert distance > 0
    b = a + distance*v
    n2 = (b-c2)/r
    np.testing.assert_allclose([np.linalg.norm(a-c1),np.linalg.norm(b-c2)],r)
    assert abs(b[1]) <= aperture
    w = refract(v,n2,n,1)
    return a,b,w,n1,n2

def focus(h):
    _,b,w,_,_ = trace(h)
    return b[0]-w[0]*b[1]/w[1]

# Independent first-order check via the thick lensmaker formula.
power = (n-1)*(2/r-(n-1)*d/(n*r**2))
paraxial = (1-d*(n-1)/(n*r))/power
np.testing.assert_allclose(focus(1e-4)-d,paraxial,rtol=1e-9)
np.testing.assert_allclose(trace(0)[2],[1,0])
heights = [8,16]
for h in heights:
    np.testing.assert_allclose(focus(h),focus(-h))
    print("h:", h, "distance from back vertex:",focus(h)-d)
assert 0 < focus(16)-d < focus(8)-d < paraxial
print("paraxial BFL:",paraxial)

p = Page("GEOMETRICAL OPTICS    /    SNELL'S LAW","平行光经双凸透镜两次折射后，外侧光线更早穿过光轴",
         f"教学示例  ·  空气折射率 1，玻璃折射率 {n:g}。两球面半径分别为 +{r:g}、−{r:g} mm，中心厚度 {d:g} mm。",height=7.8)
ax = p.panel(0,"第一次折射偏向法线，第二次折射偏离法线。灰色短虚线表示法线。",
             f"从后表面顶点量起，入射高度为 16 和 8 mm 的光线分别在 {focus(16)-d:.2f} 和 {focus(8)-d:.2f} mm 处穿轴，近轴后焦距为 {paraxial:.2f} mm。")
space(ax,(-34,75),(-26,26))
y = np.linspace(-aperture,aperture,500)
sag = r-np.sqrt(r*r-y*y)
ax.fill_betweenx(y,sag,d-sag,color=SKY,edgecolor=INK,lw=1.5)
path(ax,[(-33,0),(74,0)],"#72869b",ls="-.",lw=1.1)
label(ax,71.2,1.66,"光轴",INK,12)
label(ax,8,2.5,"玻璃",INK,12)
label(ax,-23,22,"空气",INK,13)
label(ax,34,22,"空气",INK,13)
for h,color,marker in zip(heights,[BLUE,TEAL],["o","D"]):
    for sign in [1,-1]:
        a,b,w,n1,n2 = trace(sign*h)
        end = b+(72-b[0])/w[0]*w
        path(ax,[(-32,h*sign),a,b,end],color,lw=2)
        arrow(ax,(-25,h*sign),(-16,h*sign),color,lw=1.9)
        arrow(ax,b+11*w,b+17*w,color,lw=1.9)
        if sign == 1:
            for pt,normal in [(a,n1),(b,n2)]:
                path(ax,[pt-6*normal,pt+6*normal],"#53647b",lw=1.3,ls="--")
                ax.scatter(*pt,s=40,marker=marker,color=color,zorder=6)
    label(ax,-23,h+2.25,rf"$h={h}$ mm",color,12)
    xf = focus(h)
    ax.scatter(xf,0,color=color,marker=marker,s=62,zorder=7,edgecolor="white",linewidth=.7)
    dy = 1 if h==8 else -1
    path(ax,[(xf,dy*1.1),(xf,dy*13)],color,ls=":",lw=1.4)
    label(ax,xf,dy*15.3,f"{focus(h)-d:.2f} mm",color,14)
label(ax,36,-21.5,r"$n_1\sin\theta_1=n_2\sin\theta_2$",INK,14)
p.save(out/"lens", proof=out/"proofs")

