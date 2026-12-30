"""Independent gates for coordination, route continuity and linear beam response."""
import math

def search(west,east,overhead,route,margin,clearance,inset=40,half_profile=40,*,widths=range(1200,1361,10),separation=60):
    """Discrete two-run seat search. Preserve flight separation and approach overlap."""
    if not west<overhead<east or min(margin,clearance)<=0:raise ValueError('geometry')
    options=[]
    for width in widths:
        free=width-2*(inset+half_profile)
        if free<clearance:continue
        for x in range(math.ceil(overhead+margin+width/2),math.floor(east-margin-width/2)+1):
            for y in range(math.ceil(west+margin+width/2),math.floor(x-width-max(separation,margin))+1,5):
                gaps=[x-width/2-overhead,east-x-width/2,y-west-width/2,x-y-width]
                if abs(x-route)+clearance/2>width/2-margin:continue
                options.append(dict(upper=x,lower=y,width=width,clear=free,gaps=gaps,
                                    score=min(*gaps,free-clearance)))
    return sorted(options,key=lambda q:(-q['score'],abs(q['upper']-route),-q['clear']))

def walk(graph,start,exits,minimum):
    if minimum<=0:raise ValueError('minimum')
    queue=[[start]];seen={start}
    for path in queue:
        if path[-1] in exits:return path
        for edge in graph:
            if edge['from']==path[-1] and edge['to'] not in seen and edge.get('verified') is True and edge['width']>=minimum:
                queue.append(path+[edge['to']]);seen.add(edge['to'])
    return None

def swing(hinge,radius,sign_x,sign_y,zone):
    from shapely import Point,box
    if radius<=0 or abs(sign_x)!=1 or abs(sign_y)!=1:raise ValueError('door')
    x,y=hinge
    region=Point(x,y).buffer(radius,quad_segs=128).intersection(box(x,y,x+radius*sign_x,y+radius*sign_y))
    return region.intersection(zone).area

def flow(people,width_mm,rate_per_m_s):
    if people is None or rate_per_m_s is None:return None
    if min(people,width_mm,rate_per_m_s)<=0:raise ValueError('flow inputs')
    return people/(width_mm/1000*rate_per_m_s)

def beam_response(length,loads,EI=1.0):
    """Simply supported Euler-Bernoulli FE. m, kN, kN*m². Loads are nodal forces."""
    import numpy as np
    n=len(loads)-1
    if n<2 or not all(math.isfinite(x) and x>0 for x in (length,EI)) or not all(math.isfinite(x) and x>=0 for x in loads):raise ValueError('beam inputs')
    h=length/n
    k=EI/h**3*np.array([[12,6*h,-12,6*h],[6*h,4*h*h,-6*h,2*h*h],[-12,-6*h,12,-6*h],[6*h,2*h*h,-6*h,4*h*h]])
    K=np.zeros((2*n+2,2*n+2));f=np.zeros(len(K));f[::2]=-np.array(loads)
    for i in range(n):K[2*i:2*i+4,2*i:2*i+4]+=k
    free=[j for j in range(len(K)) if j not in [0,2*n]]
    u=np.zeros(len(K));u[free]=np.linalg.solve(K[np.ix_(free,free)],f[free])
    R=K@u-f
    peak=max(abs((k@u[2*i:2*i+4])[1]) for i in range(n))
    return dict(left=float(R[0]),right=float(R[2*n]),M=float(peak),max_deflection=float(-min(u[::2])),
                equilibrium=float(max(abs(sum(loads)-R[0]-R[2*n]),abs(R[2*n]-sum(x*i/n for i,x in enumerate(loads))))))

def gate(outcomes):
    required=['tolerance','walk_width','swing','egress','occupancy','clearance','joints','structure','identity']
    return {k:outcomes.get(k) if type(outcomes.get(k))==bool else None for k in required}
