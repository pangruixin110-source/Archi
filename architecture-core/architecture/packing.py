"""Ordered bays. A failed suffix restores all space in the parent branch."""
from dataclasses import dataclass
from shapely.geometry import box

@dataclass(frozen=True)
class Room:
    uid: str
    # Only explicitly permitted (width, depth) pairs, in preference order.
    sizes: tuple
    low: float = 0
    high: float = float('inf')
    ratio: float = float('inf')
    fill_width: bool = False

def pack(region, rooms, stats, *, ordered=False, budget=50000, max_rest=None):
    """Finite search. Ordered rows start at local origin. Free layouts try edge anchors."""
    if not region.is_valid or region.is_empty or len({r.uid for r in rooms})!=len(rooms):
        raise ValueError('无效区域或重复编号')
    left=budget
    def visit(i, free, start):
        nonlocal left
        if i==len(rooms):
            if max_rest is not None and free.area>max_rest: return None
            return {},free
        if free.is_empty:
            return None
        room=rooms[i]
        sizes=room.sizes
        if ordered and room.fill_width and i==len(rooms)-1:
            # Row length is fixed. Use the residual after the chosen upstream widths.
            sizes=((round(region.bounds[2]-start,6),sizes[0][1]),)
        for w,h in sizes:
            if min(w,h)<=0 or not room.low-1e-4<=w*h<=room.high+1e-4 or max(w/h,h/w)>room.ratio+1e-6:
                continue
            if ordered:
                anchors=[(start,region.bounds[1])]
            else:
                from shapely import get_coordinates
                xs,ys=get_coordinates(free).T
                anchors=((x,y) for y in sorted(set(ys)|set(ys-h))
                         for x in sorted(set(xs)|set(xs-w)))
            for x,y in anchors:
                left-=1
                if left<0: raise RuntimeError(('搜索预算耗尽，未判定可行性',room.uid))
                stats['候选']+=1
                g=box(x,y,x+w,y+h)
                if not free.covers(g): continue
                result=visit(i+1,free.difference(g),x+w)
                if result is not None:
                    placed,rest=result
                    placed[room.uid]=g
                    return placed,rest
                stats['回溯']+=1
        return None
    result=visit(0,region,region.bounds[0])
    if result is None: raise ValueError(('当前允许规格与候选位置无解',[r.uid for r in rooms]))
    return result
