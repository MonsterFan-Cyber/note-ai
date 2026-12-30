from pathlib import Path
import warnings
import re
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib import font_manager, rc_context
from matplotlib.patches import Rectangle, FancyArrowPatch
from matplotlib.text import Text
from matplotlib.colors import to_rgb
from PIL import Image,ImageOps

INK="#142e46"
TEAL="#00766c"
BLUE="#2354ac"
RED="#b03720"
GOLD="#945409"
SOFT="#edf2f6"
SKY="#d8e8ff"
MINT="#c7eee4"
SAND="#ffe3b5"
FONTS=["DejaVu Sans"]+[s for s in ("Microsoft YaHei","Noto Sans CJK SC","Source Han Sans SC","PingFang SC","WenQuanYi Zen Hei","SimHei") if s in font_manager.get_font_names()]

def label(ax,x,y,t,color=INK,size=12,**kw):
    opts=dict(ha="center",va="center",zorder=8)
    opts.update(kw)
    return ax.text(x,y,str(t),color=color,fontsize=size,fontfamily=FONTS,**opts)

def box(ax,x,y,w,h,fill=SOFT,edge="white",text=None,size=12,**kw):
    patch=Rectangle((x,y),w,h,facecolor=fill,edgecolor=edge,**kw)
    ax.add_patch(patch)
    if text is not None:label(ax,x+w/2,y+h/2,text,size=size)
    return patch

def arrow(ax,a,b,color=TEAL,curve=0,**kw):
    opts=dict(arrowstyle="-|>",mutation_scale=15,lw=1.8,color=color,connectionstyle=f"arc3,rad={curve}",zorder=5)
    opts.update(kw)
    p=FancyArrowPatch(a,b,**opts)
    ax.add_patch(p)
    return p

def path(ax,points,color=BLUE,**kw):
    return ax.plot(*np.asarray(points).T,color=color,**kw)

def space(ax,x,y,equal=True):
    ax.set_xlim(*x)
    ax.set_ylim(*y)
    if equal:ax.set_aspect("equal",adjustable="box")
    return ax

def tiles(ax,rows,cols,fill=lambda i,j:SOFT,txt=None,size=12,edge="white",**kw):
    """Rows run downward. Returns centres in data units for annotation."""
    from note_draw_planning.partitions import Partition
    y,x=Partition(rows).edges,Partition(cols).edges
    centers={}
    for i,h in enumerate(rows):
        for j,w in enumerate(cols):
            box(ax,x[j],y[i],w,h,fill(i,j),edge,txt(i,j) if txt else None,size,**kw)
            centers[i,j]=(x[j]+w/2,y[i]+h/2)
    space(ax,(0,x[-1]),(y[-1],0))
    return centers

def matrix(ax,data,fill=None,fmt="g",size=13):
    a=np.asarray(data)
    if a.ndim!=2:raise ValueError("matrix must be 2D")
    m,n=a.shape
    return tiles(ax,[1]*m,[1]*n,fill or (lambda i,j:SOFT),lambda i,j:format(a[i,j],fmt),size)

def luminance(c):
    rgb=np.array(to_rgb(c))
    return np.where(rgb<.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)@[.2126,.7152,.0722]

class Page:
    """Fixed margins preserve alignment across snapshots. Use native axes as needed."""
    def __init__(self,key,title,subtitle,rows=1,cols=1,height=None):
        self.fig=Figure(figsize=(12,height or (2.1+3.45*rows)),dpi=110,facecolor="white")
        FigureCanvasAgg(self.fig)
        self.rows,self.cols=rows,cols
        self.H=self.fig.get_figheight()
        self.key=key
        self.text(.04,.31,key,TEAL,11,"bold")
        self.text(.04,.72,title,INK,20,"bold")
        self.text(.04,1.14,subtitle,INK,12)
        self.fig.add_artist(Rectangle((.04,1-1.42/self.H),.92,.012/self.H,color=TEAL,transform=self.fig.transFigure))

    def text(self,x,top,t,color=INK,size=12,weight="normal",ha="left"):
        return self.fig.text(x,1-top/self.H,t,color=color,fontsize=size,weight=weight,ha=ha,va="center",fontfamily=FONTS)

    def panel(self,index=0,title="",foot="",three=False,span=1):
        i,j=divmod(index,self.cols)
        if i>=self.rows or j+span>self.cols:raise IndexError(index)
        step=(self.H-1.55)/self.rows
        top=1.54+i*step
        cx=.03+.94*(j+span/2)/self.cols
        width=.94*span/self.cols-.032
        self.text(cx,top+.21,title,BLUE,13,"bold","center")
        self.text(cx,top+step-.29,foot,INK,11.5,"normal","center")
        ax=self.fig.add_axes([cx-width/2,1-(top+step-.62)/self.H,width,(step-1.12)/self.H],projection="3d" if three else None)
        ax.set_axis_off()
        if three:ax.set_proj_type("ortho")
        return ax

    def audit(self):
        """Detect label collisions, clipping and low contrast on solid backgrounds."""
        for t in self.fig.findobj(Text):
            s=t.get_text()
            if t.get_parse_math() and len(re.findall(r"(?<!\\)\$",s))%2:
                raise ValueError("Unpaired MathText delimiter: "+s)
            if t.get_parse_math() and s.count("$")>=2 and re.search(r"[\u3400-\u9fff]",s):
                raise ValueError("Put MathText and Chinese in separate labels: "+s)
        self.fig.canvas.draw()
        renderer=self.fig.canvas.get_renderer()
        labels=[]
        issues=[]
        for t in self.fig.findobj(Text):
            if not t.get_visible() or not t.get_text().strip():continue
            if t.axes and not t.axes.axison and t not in t.axes.texts:continue
            b=t.get_window_extent(renderer)
            name=t.get_text()
            if not self.fig.bbox.contains(b.x0,b.y0) or not self.fig.bbox.contains(b.x1,b.y1):issues.append("outside: "+name)
            for other,bb in labels:
                if bb.overlaps(b.shrunk(.98,.88)):issues.append(f"overlap: {other} / {name}")
            labels.append((name,b))
            bg="white"
            if t.axes and t.axes.name!="3d":
                for patch in t.axes.patches:
                    if isinstance(patch,Rectangle) and patch.get_facecolor()[-1]==1 and patch.contains_point(b.get_points().mean(axis=0)):bg=patch.get_facecolor()
            lo,hi=sorted([luminance(t.get_color()),luminance(bg)])
            if (hi+.05)/(lo+.05)<3:issues.append("contrast: "+name)
        return issues

    def save(self,stem,formats=("svg","png"),proof=None):
        stem=Path(stem)
        with rc_context({"svg.hashsalt":"note-draw","svg.fonttype":"path","pdf.fonttype":42,"font.family":FONTS}),warnings.catch_warnings():
            warnings.filterwarnings("error",message="Glyph .* missing from font.*")
            issues=self.audit()
            if issues:raise ValueError(f"{self.key}: {issues}")
            stem.parent.mkdir(parents=True,exist_ok=True)
            for ext in formats:
                meta={"svg":{"Date":None},"png":{},"pdf":{"CreationDate":None}}[ext]
                self.fig.savefig(stem.parent/(stem.name+"."+ext),dpi=160,metadata=meta)
            if proof:
                dest=Path(proof)
                dest.mkdir(parents=True,exist_ok=True)
                self.fig.canvas.draw()
                full=Image.fromarray(np.asarray(self.fig.canvas.buffer_rgba())).convert("RGB")
                small=full.resize((420,round(full.height*420/full.width)),Image.Resampling.LANCZOS)
                sheet=Image.new("RGB",(1260,small.height),"white")
                for i,im in enumerate((small,ImageOps.grayscale(small),small.convert("RGB",(.625,.375,0,0,.7,.3,0,0,0,.3,.7,0)))):
                    sheet.paste(im,(420*i,0))
                sheet.save(dest/(stem.name+".proof.png"))
