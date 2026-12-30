import numpy as np
from . import (Partition,Plan,Page,stages,arrow,box,label,matrix,tiles,space,path,INK,BLUE,TEAL,RED,GOLD,SOFT,MINT,SAND,SKY)

from itertools import product,combinations
from matplotlib.patches import Circle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]

def segment(a,b,c,d,eps=1e-10):
    a,b,c,d=np.asarray([a,b,c,d],float)
    u,v=b-a,d-c
    det=cross(u,v)
    if abs(det)>eps:
        t,s=cross(c-a,v)/det,cross(c-a,u)/det
        return [a+t*u] if -eps<=min(t,s) and max(t,s)<=1+eps else []
    def on(x,y,z):
        return abs(cross(z-y,x-y))<=eps and (x-y)@(x-z)<=eps
    return np.unique([p for p in (a,b,c,d) if on(p,a,b) and on(p,c,d)],axis=0)

def outline(ax,pts,fc=SKY,ec=BLUE):
    ax.fill(*np.asarray(pts).T,color=fc,ec=ec,lw=1.6)
    ax.scatter(*np.asarray(pts).T,c=ec,s=25,zorder=4)

def graham(points):
    origin=min(points,key=lambda x:(x[1],x[0]))
    def key(p):
        d=p-origin
        return np.arctan2(d[1],d[0]),d@d
    stack=[]
    for p in sorted(points,key=key):
        while len(stack)>1 and cross(stack[-1]-stack[-2],p-stack[-1])<=0:
            dropped=stack.pop()
            yield stack.copy(),p,dropped
        stack.append(p)
    yield stack,None,None

def clip(poly,axis,sign,value):
    result=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        inside=lambda p:sign*(p[axis]-value)>=0
        if inside(a):result.append(a)
        if inside(a)!=inside(b):
            result.append(a+(b-a)*((value-a[axis])/(b[axis]-a[axis])))
    return np.array(result)

def crossings(poly,x,y):
    """Half-open edge contributions. A tangency can produce two equal abscissae."""
    hits=[]
    for a,b in zip(poly,np.roll(poly,1,axis=0)):
        if len(segment((x,y),(x,y),a,b)):return None
        if (a[1]>y)!=(b[1]>y):
            t=a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1])
            if t>x:hits.append(t)
    return hits

def plane():
    q=Page("CG 01    /    SEGMENTS","线段相交有时产生一段公共区间","蓝与绿为输入，红色标出公共点或重叠区间   ·   检查平行分支后再计算交点",cols=4)
    for i,(c,d) in enumerate([((0,2),(4,0)),((0,1),(4,3)),((2,1),(5,2.5)),((4,2),(5,0))]):
        a,b=(0,0),(4,2)
        hit=segment(a,b,c,d)
        np.testing.assert_equal(len(hit),[1,0,2,1][i])
        ax=q.panel(i,["交叉","平行","共线重叠","端点接触"][i],["(2, 1)","无公共点","[2, 4] 上重合","(4, 2)"][i])
        space(ax,(-.4,5.4),(-1,4))
        path(ax,[a,b],lw=3)
        path(ax,[c,d],TEAL,lw=3)
        if len(hit):path(ax,hit,RED,lw=4,marker="o")
    yield q
    pts=np.array([[0,0],[5,1],[3,2],[5,5],[2,4],[0,5]])
    q=Page("CG 02    /    GRAHAM SCAN","遇到非左转，先弹栈再测试新边","以点 0 为极点，按极角递增扫描   ·   蓝 栈内边    橙 被移除的折线    绿 新边",cols=3)
    for i,(stack,cur,old) in enumerate(graham(pts)):
        ids=[int(np.where((pts==a).all(1))[0][0]) for a in stack]
        ax=q.panel(i,["弹出 2","弹出 4","闭合凸包"][i],"栈   "+" → ".join(map(str,ids)))
        space(ax,(-.8,5.8),(-.6,6))
        ax.scatter(*pts.T,c=INK)
        for t,(x,y) in enumerate(pts):label(ax,x,y+.4,t)
        if cur is not None:
            path(ax,stack)
            path(ax,[stack[-1],old,cur],RED,ls="--")
            arrow(ax,stack[-1],cur)
        else:
            outline(ax,stack)
            for x,y in zip(stack,stack[1:]+stack[:1]):
                np.testing.assert_array_less(-1e-8,[cross(y-x,z-x) for z in pts])
    yield q
    q=Page("CG 03    /    DUALITY","相邻三角形的外心连线垂直于公共边","蓝 Delaunay 边    绿 Voronoi 边    虚线 外接圆   ·   本例只展开一条有界对偶边",cols=3)
    pts=np.array([[0.,0.],[4,0],[1,3],[2,-3]])
    centers=[]
    for i in [0,1,2]:
        ax=q.panel(i,["上侧空圆","下侧空圆","对偶关系"][i],["第四点在圆外","第三点在圆外","两外心的横坐标均为 2"][i])
        space(ax,(-2,6),(-4,4))
        path(ax,pts[[0,2,1,3,0]],marker="o")
        path(ax,pts[:2])
        if i<2:
            a=pts[[1,i+2]]
            c=np.linalg.solve(2*a,(a*a).sum(1))
            centers.append(c)
            rad=np.linalg.norm(c)
            np.testing.assert_allclose(np.linalg.norm(a-c,axis=1),rad)
            np.testing.assert_array_less(rad,np.linalg.norm(pts[3-i]-c))
            ax.add_patch(Circle(c,rad,fill=False,ec=RED,ls="--"))
            ax.scatter(*c,c=TEAL)
        else:
            path(ax,centers,TEAL,lw=3,marker="o")
            np.testing.assert_allclose((centers[1]-centers[0])@pts[1],0)
    yield q
    poly=np.array([[-1,2],[2,-1],[6,2],[3,6]],float)
    q=Page("CG 04    /    SUTHERLAND–HODGMAN","四次半平面裁剪得到窗口内部多边形","灰色为上轮边界，蓝色为保留区域，红色为当前裁剪线   ·   窗口 [0,4] × [0,4]",cols=4)
    for i,(axis,sign,b) in enumerate([(0,1,0),(0,-1,4),(1,1,0),(1,-1,4)]):
        old=poly
        poly=clip(poly,axis,sign,b)
        ax=q.panel(i,["x ≥ 0","x ≤ 4","y ≥ 0","y ≤ 4"][i],f"{len(poly)} 个顶点")
        space(ax,(-1.5,6.5),(-1.5,6.5))
        path(ax,np.vstack((old,old[0])),"#8897ab",ls="--")
        outline(ax,poly)
        path(ax,[[b,-1],[b,6]] if not axis else [[-1,b],[6,b]],RED)
    np.testing.assert_equal(((poly>=0)&(poly<=4)).all(),True)
    yield q
    q=Page("CG 05    /    RAY CASTING","先判边界，再用射线交点的奇偶性分类","只计跨越 y 的边，端点采用半开区间   ·   红色标出射线的有效交点",cols=3)
    poly=np.array([[0,0],[5,0],[5,5],[3,2],[0,5]])
    for i,(x,y) in enumerate([(1,1),(3,4),(4,0)]):
        ax=q.panel(i,["内部","外部","边界"][i],["一次穿越","两次穿越","落在水平边上"][i])
        space(ax,(-1,7),(-1,6))
        outline(ax,poly)
        hits=crossings(poly,x,y)
        np.testing.assert_equal(None if hits is None else len(hits),[1,2,None][i])
        if hits:
            arrow(ax,(x,y),(6.7,y))
            ax.scatter(hits,[y]*len(hits),c=RED,zorder=7)
        ax.scatter(x,y,c=INK,zorder=9)
    yield q

def ray_triangle(o,d,tri):
    a,b,c=tri
    e,f=b-a,c-a
    h=np.cross(d,f)
    det=e@h
    if abs(det)<1e-10:return None
    s=o-a
    q=np.cross(s,e)
    t,u,v=f@q/det,s@h/det,d@q/det
    if min(t,u,v,1-u-v)<-1e-10:return None
    return t,np.array([1-u-v,u,v])

def slab(o,d,lo,hi):
    enter,leave=0.,np.inf
    for a,b,c,e in zip(o,d,lo,hi,strict=True):
        if b==0:
            if not c<=a<=e:return None
        else:
            t=sorted(((c-a)/b,(e-a)/b))
            enter,leave=max(enter,t[0]),min(leave,t[1])
    return (enter,leave) if enter<=leave else None

def volume(ax,lo,hi,col):
    for a,b in combinations(product(*zip(lo,hi)),2):
        if sum(x!=y for x,y in zip(a,b))==1:path(ax,[a,b],col,lw=1)

def view(ax,lo,hi):
    ax.set(xlim=(lo[0],hi[0]),ylim=(lo[1],hi[1]),zlim=(lo[2],hi[2]))
    ax.set_box_aspect(np.subtract(hi,lo),zoom=1.2)
    ax.view_init(24,-65)

def optics(theta,n1,n2):
    sine=n1/n2*np.sin(np.deg2rad(theta))
    return None if abs(sine)>1 else np.rad2deg(np.arcsin(sine))

def spatial():
    q=Page("3D 01    /    MÖLLER–TRUMBORE","射线击中三角形内部，三个重心权重均为正","A = (0,0,0)    B = (4,0,0)    C = (0,4,0)    ·    O = (0,1,3)    d = (1,0,−3)",cols=2,height=7)
    tri=np.array([[0.,0,0],[4,0,0],[0,4,0]])
    o,d=np.array([0.,1,3]),np.array([1.,0,-3])
    t,w=ray_triangle(o,d,tri)
    h=o+t*d
    np.testing.assert_allclose(w@tri,h)
    ax=q.panel(0,"空间交点   /   t = 1","P = (1,1,0)   ·   绿为法向量，虚线为延长线",True)
    view(ax,[-1,-1,-1],[4,4,3])
    ax.add_collection3d(Poly3DCollection([tri],facecolors=SKY,edgecolors=BLUE,alpha=.6))
    path(ax,[o,h],RED,lw=2,marker="o")
    path(ax,[h,h+d*.4],RED,ls="--")
    ax.quiver(*h,0,0,2,color=TEAL)
    ax=q.panel(1,"俯视   /   面积比","P = %.2f A + %.2f B + %.2f C"%tuple(w))
    space(ax,(-.6,4.6),(-.6,4.6))
    for j,c in enumerate([SAND,SKY,MINT]):
        outline(ax,[h[:2],tri[j-2,:2],tri[j-1,:2]],c)
        label(ax,*np.mean([h[:2],tri[j-2,:2],tri[j-1,:2]],axis=0),w[j])
    for x,y,s in [(-.25,0,"A"),(4.3,0,"B"),(0,4.3,"C")]:label(ax,x,y,s)
    yield q
    q=Page("3D 02    /    SLABS","三轴区间的交集就是射线留在盒内的时间","O = (−1, −2, −3)   ·   d = (1,1,1)   ·   AABB 从 (0,0,0) 到 (4,4,4)",cols=2,height=6.5)
    o=np.array([-1,-2,-3])
    d=np.ones(3)
    a,b=slab(o,d,[0]*3,[4]*3)
    np.testing.assert_equal([a,b],[3,5])
    ax=q.panel(0,"空间射线","红色为盒内部分",True)
    view(ax,[-2,-2,-3],[6,5,4])
    volume(ax,[0]*3,[4]*3,BLUE)
    path(ax,[o,o+7*d],TEAL)
    path(ax,[o+a*d,o+b*d],RED,lw=3,marker="o")
    ax=q.panel(1,"参数 t   →","进入取最大，离开取最小")
    space(ax,(-1,8),(-1,4))
    for y,(l,r) in enumerate([(a,b),(3,7),(2,6),(1,5)]):
        label(ax,-.5,y,["∩","z","y","x"][y])
        path(ax,[(l,y),(r,y)],RED if not y else BLUE,lw=4)
        label(ax,l-.32,y,f"{l:g}")
        label(ax,r+.32,y,f"{r:g}")
    yield q
    q=Page("3D 03    /    SNELL","折射角随折射率改变，超过临界角时只剩反射","入射平面剖面   ·   虚线为法向量   ·   角度相对法线   ·   橙 入射    蓝 反射    绿 折射",cols=3)
    for i,(theta,n,m) in enumerate([(45,1,1.5),(30,1.5,1),(50,1.5,1)]):
        angle=optics(theta,n,m)
        ax=q.panel(i,f"n = {n} → {m}   /   入射 {theta}°","全反射" if angle is None else f"折射角 {angle:.2f}°")
        space(ax,(-1.1,1.1),(-1.1,1.1))
        box(ax,-1.1,-1.1 if n==1 else 0,2.2,1.1,SKY)
        path(ax,[(-1,0),(1,0)],INK)
        path(ax,[(0,-1),(0,1)],INK,ls="--")
        x,y=np.sin(np.deg2rad(theta)),np.cos(np.deg2rad(theta))
        arrow(ax,(-x,y),(0,0),RED)
        arrow(ax,(0,0),(x,y),BLUE)
        if angle is not None:arrow(ax,(0,0),(np.sin(np.deg2rad(angle)),-np.cos(np.deg2rad(angle))))
    yield q
    q=Page("3D 04    /    RIGID TRANSFORM","先绕 z 轴旋转 90°，再平移坐标系","蓝 x    橙 y    绿 z   ·   虚线从局部原点指向同一个点   ·   世界原点固定为黑点",cols=3,height=6.3)
    r=np.array([[0,-1,0],[1,0,0],[0,0,1]])
    for i in range(3):
        rot=r if i else np.eye(3)
        t=np.array([2,0,1]) if i==2 else np.zeros(3)
        v=t+rot@[1,1,1]
        ax=q.panel(i,["局部","R","R 与平移 (2,0,1)"][i],"P = (%g, %g, %g)"%tuple(v),True)
        view(ax,[-2,-1,-1],[3,3,3])
        for col,e in zip([BLUE,RED,TEAL],rot.T):ax.quiver(*t,*e,length=1.6,color=col)
        path(ax,[t,v],INK,ls="--",marker="o")
        ax.scatter(0,0,0,c=INK)
    np.testing.assert_equal(v,[1,1,2])
    yield q
    q=Page("3D 05    /    BVH","先测包围盒，整棵跳过未命中的子树","橙色射线沿 x 轴正向   ·   任意命中查询   ·   蓝色 A 盒命中，绿色 B 盒错过   ·   树中虚线表示剪枝",cols=3,height=6.8)
    o=np.array([-1,.5,.5])
    d=np.array([1,0,0])
    faces=[np.array([[x,y,0],[x,y+2,0],[x,y,2]]) for x,y in [(0,0),(1,0),(3,2),(4,2)]]
    for i in range(2):
        ax=q.panel(i,["三角网格","根盒 → 子盒"][i],["A₀、A₁ 和 B₀、B₁","A 中首个交点 t = 1"][i],True)
        view(ax,[-1,0,0],[5,4,2])
        for f,c in zip(faces,[BLUE]*2+[TEAL]*2):ax.add_collection3d(Poly3DCollection([f],facecolors=c,edgecolors=c,alpha=.35))
        path(ax,[o,o+6*d],RED,lw=2)
        if i:
            for a,b,c,ok in [([0]*3,[4,4,2],INK,True),([0]*3,[1,2,2],BLUE,True),([3,2,0],[4,4,2],TEAL,False)]:
                volume(ax,a,b,c)
                np.testing.assert_equal(slab(o,d,a,b) is not None,ok)
    np.testing.assert_equal(ray_triangle(o,d,faces[0])[0],1)
    ax=q.panel(2,"遍历树   /   先测试两个子盒","先访问 A₀，命中后提前结束")
    space(ax,(0,8),(0,8))
    for x,y,t,c in [(4,7,"Root",SOFT),(2,4,"A",SKY),(6,4,"B",MINT),(1,1,"A₀",SAND),(3,1,"A₁",SKY),(5,1,"B₀",MINT),(7,1,"B₁",MINT)]:
        if y<7:path(ax,[(x,y+.6),(4 if y==4 else 2 if x<4 else 6,y+2.4)],BLUE if x<4 else TEAL,ls="--" if x>=5 and y==1 else "-")
        box(ax,x-.8,y-.6,1.6,1.2,c,text=t)
    yield q
