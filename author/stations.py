"""Choose per-mesh turn keys by measuring projected error across all poses."""
from itertools import product
import numpy as np


def compact(angles, secondary, sample, canvas):
    """Keep silhouette crossings and bound interpolation error in art pixels.

    Test every combination of expressions / physics, not just the rest pose.
    Include a fully hidden key on each side of every reveal so the runtime
    cannot interpolate a disappearing part across the far side of the head.
    """
    controls=list(product(*(range(count) for count in secondary)))
    data=[[sample((i,)+cell) for cell in controls] for i in range(len(angles))]
    positions=np.asarray([[u for u,_,_ in row] for row in data],dtype=np.float32)
    position=positions.reshape(len(angles),-1,2)*np.asarray(canvas,dtype=np.float32)
    opacity=np.asarray([[v for _,v,_ in row] for row in data])
    orders=np.asarray([[v for _,_,v in row] for row in data])
    active=np.any(opacity>0,axis=1)
    keep={0,len(angles)-1}
    for i in np.flatnonzero((active[:-1]!=active[1:]) | np.any(np.diff(orders,axis=0)!=0,axis=1)):
        keep.update((int(i),int(i+1)))
    ticks=np.asarray(angles)
    def split(lo,hi):
        if hi-lo<=1 or not active[lo:hi+1].any():
            return
        t=((ticks[lo+1:hi]-ticks[lo])/(ticks[hi]-ticks[lo])).astype(np.float32)
        def error(values,weight):
            between=values[lo]+(values[hi]-values[lo])*weight
            return np.abs(values[lo+1:hi]-between).reshape(len(t),-1).max(axis=1)
        # 1.25 units amount to a quarter pixel at ordinary desktop size.
        score=np.maximum(error(position,t[:,None,None])/1.25,error(opacity,t[:,None])/.014)
        where=int(np.argmax(score))
        if score[where]<=1:
            return
        mid=lo+1+where
        keep.add(mid)
        split(lo,mid)
        split(mid,hi)
    stops=sorted(keep)
    for lo,hi in zip(stops,stops[1:]):
        split(lo,hi)
    selected=sorted(keep)
    frames={(j,)+cell:data[i][k] for j,i in enumerate(selected) for k,cell in enumerate(controls)}
    return tuple(angles[i] for i in selected),frames.__getitem__
