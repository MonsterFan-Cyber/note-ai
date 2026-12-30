import numpy as np
from . import (Partition,Plan,Page,stages,arrow,box,label,matrix,tiles,space,path,INK,BLUE,TEAL,RED,GOLD,SOFT,MINT,SAND,SKY)

def lu(a,pivot=True):
    u=np.array(a,dtype=float)
    n=len(u)
    l,p=np.eye(n),np.eye(n)
    trace=[]
    for i in range(n):
        j=i+np.argmax(abs(u[i:,i])) if pivot else i
        if not u[j,i]:raise ValueError("zero pivot")
        u[[i,j]]=u[[j,i]]
        p[[i,j]]=p[[j,i]]
        l[[i,j],:i]=l[[j,i],:i]
        before=u.copy()
        l[i+1:,i]=u[i+1:,i]/u[i,i]
        u[i+1:]-=l[i+1:,i,None]*u[i]
        trace.append((j,before,u.copy()))
    np.testing.assert_allclose(p@a,l@u,atol=1e-10)
    return p,l,u,trace

def algebra():
    a=np.array([[1,2,3],[2,0,1]])
    b=np.array([[1,4],[2,3],[3,2]])
    c=a@b
    q=Page("LA 01    /    DOT PRODUCT","第 1 行与第 2 列相乘，得到一个标量","A  2 × 3     ·     B  3 × 2     ·     C  2 × 2     |     此图从 1 编号",cols=3)
    for i,(d,s,f) in enumerate([(a,"A   /   取行","[1, 2, 3]"),(b,"B   /   取列","[4, 3, 2]ᵀ"),(c,"C   /   写入","1 × 4 + 2 × 3 + 3 × 2 = 16")]):
        matrix(q.panel(i,s,f),d,lambda r,k:SAND if (r==0,k==1,r==0 and k==1)[i] else SOFT)
    yield q
    a=np.arange(16).reshape(4,4)%5
    b=np.flip(a,0)
    x,y=[a[:2,k:k+2]@b[k:k+2,2:] for k in (0,2)]
    np.testing.assert_equal(x+y,(a@b)[:2,2:])
    q=Page("LA 02    /    TILED PRODUCT","两个局部乘积汇入右上角输出块","4 × 4 矩阵分成四块   ·   每块 2 × 2   ·   先按颜色配对，再逐元素相加",2,3)
    for i,(d,s,f) in enumerate([(a,"A","第一块行"),(b,"B","第二块列"),(a@b,"C","右上角 = 下方两项之和"),(x,"A₀₀ B₀₁","K ∈ [0,2)"),(y,"A₀₁ B₁₁","K ∈ [2,4)"),(x+y,"C₀₁","K ∈ [0,4)")]):
        def color(r,c):
            if i>=3:return [MINT,SKY,SAND][i-3]
            return ([MINT,SKY][c//2] if r<2 else SOFT,[MINT,SKY][r//2] if c>=2 else SOFT,SAND if r<2 and c>=2 else SOFT)[i]
        matrix(q.panel(i,s,f),d,color)
    yield q
    q=Page("LA 02    /    LOOP ORDER","内层索引决定哪一个块可以驻留","逻辑串行遍历，外 → 内   ·   橙 固定    绿 沿箭头推进    灰 本轮无关   ·   不表示 GPU 启动顺序",3,3)
    for r,order in enumerate(["ijk","ikj","jki"]):
        for c,axes in enumerate(["ik","kj","ij"]):
            dim=axes.find(order[-1])
            tag="ABC"[c]
            ax=q.panel(r*3+c," → ".join(order)+f"    /    {tag}","固定 "+tag if dim<0 else "内层 "+order[-1]+" 递增")
            centers=tiles(ax,[1]*3,[1]*3,lambda y,x:SAND if dim<0 and (x,y)==(1,1) else MINT if dim==0 and x==1 or dim==1 and y==1 else SOFT)
            if dim>=0:arrow(ax,centers[(0,1) if dim==0 else (1,0)],centers[(2,1) if dim==0 else (1,2)])
    yield q
    a=np.array([[2,1,1],[4,4,0],[0,2,3]])
    perm,l,u,tr=lu(a)
    q=Page("LA 03    /    PARTIAL PIVOTING","部分选主元   ·   交换行时同步移动已有的 L 系数","每列选择剩余行中绝对值最大的元素   ·   橙 主元列    绿 消元后    蓝 置换",2,3)
    for i,(d,t,f) in enumerate([(a,"A","第 1 列最大值为 4"),(tr[0][1],"R₁ ↔ R₂","R₂ 减去 0.5 R₁"),(tr[0][2],"消去第 1 列","第 2 列换行，再用系数 −0.5"),(perm,"P","原行顺序 2, 3, 1"),(l,"L","已计算乘子随行交换"),(u,"U","核对 PA = LU")]):
        matrix(q.panel(i,t,f),d,lambda r,c: [SAND if c==0 else SOFT,MINT if r==0 else SOFT,SAND if c==1 else SOFT,SKY if d[r,c] else SOFT,MINT if r>=c else SOFT,SAND if c>=r else SOFT][i])
    yield q
    a=np.array([[4.,2.,2.,0.],[2.,5.,1.,2.],[2.,1.,5.,1.],[0.,2.,1.,6.]])
    _,l,u,_=lu(a,False)
    s=a[2:,2:]-l[2:,:2]@u[:2,2:]
    np.testing.assert_allclose(s,l[2:,2:]@u[2:,2:])
    q=Page("LA 03    /    SCHUR COMPLEMENT","无换行分块 LU   ·   先解三角系统，再更新右下块","示例的每个主元非零   ·   A₁₁ = L₁₁ U₁₁，L₂₁ U₁₁ = A₂₁，L₁₁ U₁₂ = A₁₂",cols=3)
    for i,(d,s1,f) in enumerate([(a,"A","橙色区域待更新"),(l[2:,:2]@u[:2,2:],"L₂₁ U₁₂","用左下块与右上块生成修正项"),(s,"S = A₂₂ − L₂₁ U₁₂","继续分解 S，得到 L₂₂ U₂₂")]):
        matrix(q.panel(i,s1,f),d,lambda r,c:SAND if i==2 or min(r,c)>=2 else MINT if i==1 or max(r,c)>=2 else SKY)
    yield q
    a=np.array([[3.,1.],[1.,3.]])
    v=a[:,0]-np.array([np.sqrt(10),0])
    h=np.eye(2)-2*np.outer(v,v)/(v@v)
    np.testing.assert_allclose(h.T@h,np.eye(2),atol=1e-10)
    p=Page("LA 04    /    QR","同一个反射把首列对齐到横轴","Householder   ·   v = a₁ − ‖a₁‖ e₁   ·   H = I − 2 vvᵀ / (vᵀv)   ·   虚线为反射轴",cols=3)
    for i,d in enumerate([a,h@a]):
        ax=p.panel(i,["A","R = HA"][i],["蓝 第一列   橙 第二列","左下角消为零"][i])
        space(ax,(-1,4),(-3.5,3.5))
        path(ax,[(-1,0),(4,0)],INK,lw=.8)
        path(ax,[(-1,v[0]),(4,-4*v[0])],TEAL,ls="--")
        for z,col in zip(d.T,[BLUE,RED]):arrow(ax,(0,0),z,col)
    matrix(p.panel(2,"上三角 R","Q = Hᵀ     ·     QR = A"),np.triu(h@a),fmt=".2f")
    yield p
    a=np.array([[1.7,-.2],[1.3,1.]])
    u,s,vt=np.linalg.svd(a)
    if np.linalg.det(u)<0:u[:,0]*=-1;vt[0]*=-1
    angle=np.linspace(0,2*np.pi,201)
    circle=np.array([np.cos(angle),np.sin(angle)])
    p=Page("LA 05    /    SVD","单位圆如何变成椭圆","同一尺度   ·   追踪两条有向半径，分别代表单位基向量   ·   本例两个正交因子均为旋转",cols=4)
    for i,t in enumerate([np.eye(2),vt,np.diag(s)@vt,u@np.diag(s)@vt]):
        ax=p.panel(i,["I","Vᵀ","Σ Vᵀ","U Σ Vᵀ"][i],["单位圆","旋转","伸缩 %.2f / %.2f"%tuple(s),"再旋转"][i])
        space(ax,(-2.5,2.5),(-2.5,2.5))
        ax.fill(*(t@circle),color=SKY)
        path(ax,(t@circle).T,BLUE)
        for z,col in zip(t.T,[TEAL,RED]):arrow(ax,(0,0),z,col)
    np.testing.assert_allclose(t,a)
    yield p

def methods():
    q=Page("NM 01    /    NEWTON","切线与横轴的交点给出下一次估计","求 x² − 2 = 0   ·   从 x = 2 开始   ·   各轮按局部范围放大",cols=3)
    x=2.
    for i in range(3):
        y=x*x-2
        nxt=x-y/(2*x)
        ax=q.panel(i,f"x{i} = {x:.7f}",f"x{i+1} = {nxt:.7f}")
        a,b=np.sqrt(2)-(x-np.sqrt(2))*.4,x+(x-np.sqrt(2))*.3
        t=np.linspace(a,b,120)
        path(ax,np.c_[t,t*t-2])
        path(ax,[(a,0),(b,0)],INK)
        path(ax,np.c_[t,2*x*(t-x)+y],RED,ls="--")
        arrow(ax,(x,0),(x,y))
        ax.scatter([nxt],[0],color=RED)
        x=nxt
    np.testing.assert_allclose(x,np.sqrt(2),rtol=2e-6)
    yield q
    q=Page("NM 02    /    QUADRATIC","沿最陡方向反复折返，共轭方向两步到达极小点","f = (x² + 6y²) / 2   ·   相同起点 (3, 0.5) 和精确线搜索   ·   等高线间距按函数值选取",cols=2)
    a=np.diag([1.,6.])
    for cg in (0,1):
        x=np.array([3.,.5])
        r=-a@x
        d=r.copy()
        pts=[x]
        for _ in range(2 if cg else 8):
            x=x+(r@r)/(d@a@d)*d
            s=-a@x
            d=s+cg*(s@s)/(r@r)*d
            r=s
            pts.append(x)
        ax=q.panel(cg,["梯度下降","共轭梯度"][cg],f"{len(pts)-1} 步后残差范数 {np.linalg.norm(r):.4f}")
        xx,yy=np.mgrid[-3.4:3.4:150j,-1.7:1.7:120j]
        ax.contour(xx,yy,xx**2+6*yy**2,levels=[.1,.5,1.5,3,6,10.5],colors="#9cb1c7")
        path(ax,pts,RED,marker="o",ms=4)
        ax.scatter(0,0,c=INK)
        space(ax,(-3.4,3.4),(-1.7,1.7))
    np.testing.assert_allclose(x,0,atol=1e-12)
    yield q
    q=Page("NM 03    /    QUADRATURE","用分段直线与抛物线近似同一片面积","∫₀¹ x⁴ dx = 0.2   ·   4 个等宽区间   ·   深蓝为真实函数，橙线为插值",cols=2)
    x=np.linspace(0,1,5)
    for j in [1,2]:
        area=0
        ax=q.panel(j-1,["复合梯形","复合 Simpson"][j-1])
        for a in range(0,4,j):
            t=x[a:a+j+1]
            f=np.polynomial.Polynomial.fit(t,t**4,j)
            u=np.linspace(t[0],t[-1],100)
            area+=np.diff(f.integ()(u[[0,-1]]))[0]
            ax.fill_between(u,f(u),color=SAND)
            ax.plot(u,f(u),color=RED,lw=2)
            ax.plot(u,u**4,color=BLUE)
        ax.scatter(x,x**4,c=INK,zorder=5)
        q.text(.265+.47*(j-1),q.H-.29,f"面积 {area:.6f}    ·    误差 {area-.2:+.6f}",ha="center")
    yield q
    q=Page("NM 04    /    POISSON","五点差分把网格邻接变成矩阵非零元","−Δu = f   ·   h = 1   ·   齐次 Dirichlet 边界   ·   行优先编号，绿色为中心 5 的四邻居",cols=3)
    t=np.diag([2]*3)-np.eye(3,k=1)-np.eye(3,k=-1)
    a=np.kron(t,np.eye(3))+np.kron(np.eye(3),t)
    np.testing.assert_equal(np.flatnonzero(a[4]),[1,3,4,5,7])
    tiles(q.panel(0,"网格   /   灰色为边界","内部 3 × 3，共 9 个未知数"),[1]*5,[1]*5,lambda i,j:SOFT if i*j==0 or max(i,j)==4 else SAND if i==j==2 else MINT if abs(i-2)+abs(j-2)==1 else SKY,lambda i,j:3*i+j-3 if 0<i<4 and 0<j<4 else "·")
    matrix(q.panel(1,"中心模板","4u₅ − u₂ − u₄ − u₆ − u₈ = f₅"),a[4].astype(int).reshape(3,3),lambda i,j:SAND if i==j==1 else MINT if a[4,3*i+j] else SOFT)
    tiles(q.panel(2,"系数矩阵 A","第 5 行对应中心模板"),[1]*9,[1]*9,lambda i,j:SOFT if not a[i,j] else SKY if i!=4 else SAND if j==4 else MINT,lambda i,j:f"{a[i,j]:g}" if a[i,j] else "",9)
    yield q
