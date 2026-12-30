"""Positive axis partitions and half-open intervals, independent of drawing."""
from dataclasses import dataclass
from itertools import accumulate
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
