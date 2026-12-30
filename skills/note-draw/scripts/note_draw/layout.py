"""Half-open logical tiles, separate from physical storage and execution order."""
from dataclasses import dataclass
from itertools import accumulate,product
from numbers import Integral

@dataclass(frozen=True)
class Partition:
    sizes: tuple[int,...]

    def __post_init__(self):
        if not self.sizes or any(not isinstance(n,Integral) or isinstance(n,bool) or n<=0 for n in self.sizes):
            raise ValueError("Each partition needs positive integer lengths")
        object.__setattr__(self,"sizes",tuple(map(int,self.sizes)))

    @property
    def edges(self):
        return tuple(accumulate(self.sizes,initial=0))

    def span(self,i):
        if not 0<=i<len(self.sizes): raise IndexError(i)
        return slice(*self.edges[i:i+2])

    @classmethod
    def uniform(cls,length,block):
        cls((length,block))
        return cls(tuple(min(block,length-i) for i in range(0,length,block)))

@dataclass(frozen=True)
class Plan:
    m: Partition
    n: Partition
    k: Partition

    @classmethod
    def make(cls,m=(64,32),n=(64,48),k=(32,16,32)):
        return cls(*map(Partition,(m,n,k)))

    def traverse(self,order="ijk"):
        """Logical loop nest only. A parallel grid has no implied launch order."""
        if sorted(order)!=list("ijk"):raise ValueError("expected permutation of ijk")
        axes=dict(zip("ijk",(self.m,self.n,self.k)))
        for indices in product(*(range(len(axes[a].sizes)) for a in order)):
            yield tuple(indices[order.index(a)] for a in "ijk")

    def blocks(self,i,j,p):
        r,c,s=self.m.span(i),self.n.span(j),self.k.span(p)
        return (r,s),(s,c),(r,c)

def stages(count):
    """Two-buffer schedule (load, execute), including fill and drain."""
    if count<1: raise ValueError("empty pipeline")
    for t in range(count+1):
        yield (t if t<count else None, t-1 if t else None)
