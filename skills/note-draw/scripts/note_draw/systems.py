import numpy as np
from . import (Partition,Plan,Page,stages,arrow,box,label,matrix,tiles,space,path,INK,BLUE,TEAL,RED,GOLD,SOFT,MINT,SAND,SKY)

import heapq
from matplotlib.patches import Circle

def neural():
    q=Page("AI 01    /    CROSS-CORRELATION","同一窗口跨两个通道求和","输入 2 × 4 × 4   ·   卷积核全 1，3 × 3   ·   步长 2，零填充 1   ·   无偏置",cols=3)
    x=np.pad(np.arange(32).reshape(2,4,4)%5,((0,0),(1,1),(1,1)))
    s=np.lib.stride_tricks.sliding_window_view(x,(3,3),axis=(1,2))[:,::2,::2].sum((-2,-1))
    for ch in [0,1]:
        ax=q.panel(ch,f"通道 {ch}    →    ↓",f"左上窗口和 {s[ch,0,0]}")
        matrix(ax,x[ch],lambda i,j:SAND if max(i,j)<3 else SOFT if i*j==0 or max(i,j)==5 else SKY)
    matrix(q.panel(2,"输出 2 × 2",f"{s[0,0,0]} + {s[1,0,0]} = {s[:,0,0].sum()}"),s.sum(0),lambda i,j:SAND if i+j==0 else MINT)
    yield q
    q=Page("AI 02    /    MHA","两头分别计算，再按特征轴拼接","忽略 batch   ·   X 为 3 × 4   ·   三组 4 × 4 权重投影为 Q、K、V   ·   每头宽度 2",cols=3)
    ax=q.panel(0,"Q、K、V 各自切分","[3, 4] → [3, 2, 2]")
    tiles(ax,[1]*3,[1]*4,lambda i,j:MINT if j<2 else SKY,lambda i,j:f"{i},{j}")
    ax=q.panel(1,"交换序列和头轴","[2, 3, 2]   ·   K 每头再转置")
    for h in range(2):
        for i,j in np.ndindex(3,2):box(ax,j+3*h,i,1,1,[MINT,SKY][h],text=f"{i},{2*h+j}")
    space(ax,(0,5),(3,0))
    ax=q.panel(2,"每头 Softmax(Q Kᵀ / √2) V","拼接后 [3, 4]，再乘输出权重")
    tiles(ax,[1]*3,[2,2],lambda i,j:[MINT,SKY][j],lambda i,j:f"head {j}")
    yield q
    q=Page("AI 03    /    RoPE","两支向量一起旋转，内积不变","一对特征   ·   初始向量均为 (1,0)，每个位置旋转 30°   ·   位置始终相差 2",cols=3)
    for i in range(3):
        t=np.deg2rad([i*30,(i+2)*30])
        u,v=np.c_[np.cos(t),np.sin(t)]
        ax=q.panel(i,f"位置 {i} 与 {i+2}",f"相对角 60°    ·    内积 {u@v:.2f}")
        space(ax,(-1.1,1.1),(-1.1,1.1))
        ax.add_patch(Circle((0,0),1,fc=SOFT))
        for d,c in [(u,BLUE),(v,RED)]:arrow(ax,(0,0),d,c)
        z=np.linspace(*t,60)
        path(ax,.5*np.c_[np.cos(z),np.sin(z)],TEAL)
        np.testing.assert_allclose(u@v,.5)
    yield q
    q=Page("AI 05    /    PAGED ATTENTION","新增 token 通过块表写入非连续的 KV 缓存","每个物理块存 4 个 token 的 K/V   ·   灰 空闲    绿 已缓存    橙 新增    蓝 已分配未使用",cols=3)
    lookup=[3,0,2]
    for i,n in enumerate([8,9,10]):
        ax=q.panel(i,["Prefill   /   8","Decode   /   9","Decode   /   10"][i],"逻辑块 → 物理块    "+"  ".join(f"{j}→{b}" for j,b in enumerate(lookup[:(n+3)//4])))
        space(ax,(-1,4),(4,0))
        for r in range(4):
            label(ax,-.5,r+.5,f"P{r}")
            for c in range(4):
                t=4*lookup.index(r)+c if r in lookup[:(n+3)//4] else None
                box(ax,c,r,1,1,SOFT if t is None else SKY if t>=n else SAND if i and t==n-1 else MINT,text=t if t is not None and t<n else "")
    yield q



def trees():
    q=Page("DS 01    /    KD-TREE","最近邻搜索可跳过距离下界更大的子树","根按 x = 4 划分   ·   查询点 Q = (1,2)   ·   圆半径为已知最近距离   ·   虚线表示剪枝",cols=2)
    ax=q.panel(0,"二维空间","Q 到分割线距离 3 > 1")
    space(ax,(0,8),(0,6))
    box(ax,0,0,4,6,MINT)
    box(ax,4,0,4,6,SKY)
    path(ax,[(4,0),(4,6)],INK)
    pts=np.array([[4,4],[2,2],[6,1]])
    ax.add_patch(Circle((1,2),1,ec=RED,fc="none"))
    for pt,s in zip([*pts,[1,2]],"ABCQ"):
        ax.scatter(*pt,c=RED if s=="Q" else INK)
        label(ax,pt[0]+(.38 if s=="A" else 0),pt[1]+.55,s)
    np.testing.assert_equal(np.argmin(np.linalg.norm(pts-[1,2],axis=1)),1)
    ax=q.panel(1,"同一组节点","A → B 更新上界，跳过 C")
    space(ax,(0,8),(0,6))
    for x,s,c in [(2,"B (2,2)",MINT),(6,"C (6,1)",SKY)]:
        path(ax,[(4,4),(x,1.8)],TEAL if x==2 else BLUE,ls="-" if x==2 else "--")
        box(ax,x-1, .6,2,1.2,c,text=s)
    box(ax,3,4,2,1.2,SOFT,text="A (4,4)")
    yield q
    q=Page("DS 02    /    DIJKSTRA","松弛更短的路径，更新候选队列","无向正权图，从 A 出发   ·   绿 已确定    橙 本轮取出    节点内为当前距离   ·   队列省略过期项",cols=4)
    xy=np.array([[1,3],[4,5],[4,1],[7,3]])
    edges=[(0,1,5),(0,2,1),(1,2,2),(1,3,1),(2,3,6)]
    dist=[0,np.inf,np.inf,np.inf]
    pq=[(0,0)]
    done=set()
    while pq:
        d,u=heapq.heappop(pq)
        if u in done:continue
        done.add(u)
        changed=[]
        for a,b,w in edges:
            if u not in (a,b):continue
            v=a+b-u
            if dist[v]>d+w:
                dist[v]=d+w
                heapq.heappush(pq,(d+w,v))
                changed.append((a,b))
        order=sorted((z,t) for z,t in pq if z==dist[t] and t not in done)
        ax=q.panel(len(done)-1,f"取 {chr(65+u)}  ·  d = {d}","队列  "+"   ".join(f"{chr(65+t)} {z}" for z,t in order) if order else "队列已空")
        space(ax,(0,8),(0,6))
        for a,b,w in edges:
            path(ax,xy[[a,b]],RED if (a,b) in changed else BLUE,lw=2,zorder=0)
            label(ax,*xy[[a,b]].mean(0),w,size=10,bbox=dict(fc="white",ec="none",pad=1))
        for j,pt in enumerate(xy):
            ax.add_patch(Circle(pt,.87,fc=SAND if j==u else MINT if j in done else SOFT))
            label(ax,*pt,chr(65+j)+"\n"+("∞" if np.isinf(dist[j]) else str(dist[j])),size=10)
    np.testing.assert_equal(dist,[0,3,1,4])
    yield q

def distributed():
    q=Page("DC 01    /    RING ALLREDUCE","环上先分片归约，再逐轮复制完整结果","3 个 GPU，列为数据块   ·   每轮同时向下一行发送，末行回到首行   ·   橙 发送    绿 已归约",2,3)
    x=np.arange(1,10).reshape(3,3)
    total=x.sum(0)
    full=np.zeros_like(x,bool)
    for t in range(5):
        phase=t<2
        send=[(i-t)%3 for i in range(3)]
        ax=q.panel(t,["初始   /   RS 1","RS 2","AG 1","AG 2","所有设备一致"][t],"发送列  "+"  ".join(map(str,send)) if t<4 else "每行等于初始列和")
        tiles(ax,[1]*3,[1]*3,lambda i,j:SAND if j==send[i] and t<4 else MINT if full[i,j] else SOFT,lambda i,j:x[i,j])
        if t==4:break
        old=x.copy()
        for i,j in enumerate(send):
            dst=(i+1)%3
            x[dst,j]=old[i,j]+(old[dst,j] if phase else 0)
            full[dst,j]=t>=1
    np.testing.assert_equal(x,np.tile(total,(3,1)))
    ax=q.panel(5,"环形方向","RS 相加   ·   AG 覆盖")
    space(ax,(-2,2),(-2,2))
    loc=np.array([[0,1.5],[1.5,-1],[-1.5,-1]])
    for i,(a,b) in enumerate(zip(loc,np.roll(loc,-1,axis=0))):
        label(ax,*a,f"G{i}")
        arrow(ax,.8*a+.2*b,.2*a+.8*b)
    yield q
    q=Page("DC 02    /    TENSOR PARALLEL","切输出维可以拼接，切输入维需要求和","Y = X W    ·    X 为 2 × 4，W 为 4 × 4   ·   绿 GPU 0    蓝 GPU 1    橙 归约结果",2,3)
    x=np.arange(8).reshape(2,4)%3
    w=np.arange(16).reshape(4,4)%5
    for i in [0,1]:
        for j,d in enumerate([x,w,x@w]):
            ax=q.panel(3*i+j,["列并行","行并行"][i]+"   /   "+"XWY"[j],[["两卡复制 X","W 按列切开","沿列 All-Gather"],["X 按列切开","W 按行切开","部分积 All-Reduce"]][i][j])
            matrix(ax,d,lambda r,c:SOFT if i==j==0 else SAND if i and j==2 else [MINT,SKY][(r if i and j==1 else c)//2])
    np.testing.assert_equal(x@w,sum(a@b for a,b in zip(np.hsplit(x,2),np.vsplit(w,2))))
    yield q
