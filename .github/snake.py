"""Render the public profile calendar. Only the two images are updated."""
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen
from PIL import Image, ImageDraw
from itertools import pairwise

class Calendar(HTMLParser):
    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == 'td' and 'data-date' in data and 'data-level' in data:
            days[date.fromisoformat(data['data-date'])] = int(data['data-level'])

days = {}
with urlopen('https://github.com/users/ABUBAK3R-K/contributions', timeout=30) as response:
    Calendar().feed(response.read().decode())
if not 365 <= len(days) <= 371 or (max(days)-min(days)).days != len(days)-1:
    raise ValueError('Unexpected contribution calendar. Keeping the previous images.')
start = min(days) - timedelta(days=(min(days).weekday()+1)%7)
cells = {divmod((day-start).days,7): level for day,level in days.items()}
cols = max(cells)[0]+1
width = cols*9+14
active = {p for p,v in cells.items() if v}
# Visit each column from the nearer end. Cross empty columns in small steps.
path = [(cols,3)]
for x in reversed(range(cols)):
    ys = sorted(y for a,y in active if x==a)
    y = path[-1][1]
    if ys:
        if abs(ys[-1]-y) < abs(ys[0]-y):
            ys.reverse()
        path.append((x,y))
        for dest in ys:
            while y!=dest:
                y += 1 if dest>y else -1
                path.append((x,y))
    else:
        path.append((x,y))
path += [(x,path[-1][1]) for x in range(-1,-10,-1)]
assert active.issubset(path)
assert all(abs(a-c)+abs(b-d)==1 for (a,b),(c,d) in pairwise(path))
ice = ['#244465','#457baf','#57ace0','#85ddfa','#e9fcff']
navy = '#102541'
def tile(p):
    return (p[0]*9+11,p[1]*9+11)

base = Image.new('RGB',(width,77),navy)
draw = ImageDraw.Draw(base)
for x in range(2,width,7):
    draw.point((x,2+(x%4)),ice[1])
    draw.point((x,72+(x%3)),ice[2])
for p,v in cells.items():
    a,b = tile(p)
    draw.rounded_rectangle((a-3,b-3,a+3,b+3),1,ice[v])

def finish(im):
    return im.resize((width*2,154),Image.Resampling.NEAREST)

def render():
    board = base.copy()
    trail = []
    pops = []
    eaten = set()
    for i,p in enumerate(path):
        x,y = tile(p)
        if p in active:
            eaten.add(p)
            pops.append((x,y,0))
            ImageDraw.Draw(board).rounded_rectangle((x-3,y-3,x+3,y+3),1,ice[0])
        for half in (0,1):
            nx,ny = tile(path[min(i+1,len(path)-1)])
            trail.insert(0,(x+(nx-x)*half//2,y+(ny-y)*half//2))
            del trail[15:]
            im = board.copy()
            pen = ImageDraw.Draw(im)
            for a,b,t in pops:
                for dx,dy in [(1,1),(-1,1),(-1,-1),(1,-1)]:
                    pen.point((a+dx*(3+t),b+dy*(3+t)),ice[4-t//2])
            pops = [(a,b,t+1) for a,b,t in pops if t<5]
            for j in reversed(range(len(trail))):
                a,b = trail[j]
                r = 4 if j==0 else 3 if j<9 else 2 if j<13 else 1
                color = '#ff553f' if j<4 else '#ff9b48' if j<10 else '#ffca71'
                pen.rounded_rectangle((a-r,b-r,a+r,b+r),1,color)
                pen.line((a-r+1,b-r,a+r-1,b-r),'#ffdd97')
            a,b = trail[0]
            for t in [-2,2]:
                ex,ey = (a-2,b+t) if ny==y else (a+t,b+(2 if ny>y else -2))
                pen.rectangle((ex-1,ey-1,ex+1,ey+1),'white')
                pen.point((ex,ey),navy)
            yield finish(im)
    assert eaten == active

assets = Path('assets')
frames = list(render())
still = finish(base)
still.save(assets/'calendar.png')
durations = [700]+[60]*len(frames)
durations[-1] = 600
still.save(assets/'snake.gif', save_all=True, append_images=frames,
           loop=0, duration=durations, disposal=1, optimize=True)
print(len(days), 'days,',len(active),'active cells covered,',len(frames),'animation steps')

