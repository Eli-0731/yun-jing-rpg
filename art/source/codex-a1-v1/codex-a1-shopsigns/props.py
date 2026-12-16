def gourd():
    rect['main']=(12,12,1590,1332)
    profile=[(0,.019),(.007,.026),(.016,.027),(.022,.021),(.056,.021),(.065,.031),(.077,.056),(.092,.074),(.11,.088),(.133,.097),(.159,.101),(.181,.099),(.202,.091),(.22,.079),(.237,.065),(.25,.059),(.26,.063),(.275,.082),(.296,.111),(.32,.131),(.35,.143),(.382,.147),(.417,.143),(.444,.132),(.466,.115),(.485,.090),(.496,.062),(.499,.046),(.494,.034)]
    rings=[];N=48
    for i,(z,r) in enumerate(profile):
        ring=[]
        for j in range(N):
            a=T*j/N+pi/2;rr=r*(1+.013*cos(3*a+5*z)+.008*sin(7*a-z*6)+.004*sin(14*a+z*30))
            ring.append(vert((rr*cos(a)+.003*sin(z*19),rr*sin(a),-.148-z+.0014*cos(4*a+z*9))))
        if i:join(rings[-1],ring,'main',profile[i-1][0]*2,z*2)
        rings.append(ring)
    face(rings[0],'pole',sm=False);face(rings[-1],'pole',sm=False)
    hoop((0,0,-.139),.022,.005,'rust',1,24,8)
    pts=path(lambda t:(-.024+.024*cos((1-t)*pi*1.28),0,-.032+.024*sin((1-t)*pi*1.28)),17)+[V((0,0,-.072)),V((0,-.017,-.095))]
    pts+=path(lambda t:(.009*(1-cos(t*pi*1.46)),.020*(1-cos(t*pi*1.46))-.017,-.095-.029*sin(t*pi*1.46)),18)[1:]
    tube(pts,.0069,'rust',10)
    coil((0,0,-.191),.024,.0031,4,2,18,6)
    for i in range(3):
        tube(path(lambda t:(.067*cos(T*t),.067*sin(T*t),-.396+(i-1)*.011+.005*sin(T*t+.4*i)),32),.009,'red',8,True,False,.83)
    for i in [-1,1]:
        tube(path(lambda t:(.019*i+.054*i*sin(t*pi),-.088-.015*sin(t*T),-.402+.026*sin(t*T)+.012*sin(t*pi)),22),.011,'red',8,True,False,.48)
        L=.254 if i<0 else .206
        ribbon(path(lambda t:(.016*i+i*.087*t+.007*sin(t*6),-.091-.088*(1-exp(-7*t))+.007*sin(t*9),-.399-L*t),24),.034,'red',i*.74)
    hoop((0,-.081,-.397),.0145,.011,'red',0,14,7)
    hoop((0,0,-.647),.016,.004,'rust',1)
    coil((0,0,-.677),.012,.004,4)
    for j in range(9):
        a=j*T/9;flutter((.01*cos(a),.01*sin(a),-.674+j*.00058),.012,R.uniform(.122,.183),'red' if j%4 else 'tan',.028*cos(a),.028*sin(a),cos(a)*2,10)
def plank(seat):
    rect.update(main=(12,12,1590,678),back=(12,700,1590,1366))
    w,h,d=(.5,.2,.048) if seat else (.7,.30,.052)
    z=-2.60 if seat else -.477
    def co(x,y,c):return (x,y,z+c) if seat else (x,-c,z+y)
    # Independent perimeter samples along the grain, with bevels and small edge losses.
    border=[]
    for a in [1,-1]:
        for i in range(45):
            x=(i/44-.5)*(w-.032)
            loss=sum(k*exp(-((x-t)/s)**2) for k,t,s in [(.013,-.119,.008),(.009,.184,.013),(.006,.04,.006)]) if a==1 else .002
            border.append((a*x,-a*(h/2-loss+R.uniform(-.0012,.0012))))
        for j in range(1,5):
            q=j*pi/8;border.append((a*(w/2-.016+.016*sin(q)),a*(-h/2+.016-.016*cos(q))))
        for j in range(1,16):
            border.append((a*(w/2+R.uniform(-.0012,.0012)),a*(h-.032)*(j/16-.5)))
        for j in range(4):
            q=j*pi/8;border.append((a*(w/2-.016+.016*cos(q)),a*(h/2-.016+.016*sin(q))))
    def layer(edge,t):
        return [vert(co(x*(1-edge*2/w),y*(1-edge*2/h),t+.0016*sin(18*x)+.0011*cos(36*y))) for x,y in border]
    rings=[layer(edge,t) for edge,t in [(.008,d/2),(.002,d/2-.003),(0,d/2-.009),(0,-d/2+.009),(.002,-d/2+.003),(.008,-d/2)]]
    for i in range(5):
        for j in range(len(border)):
            a=(j+1)%len(border);x,y=border[j];xx,yy=border[a]
            uu=(x+.38)/.76 if abs(xx-x)>abs(yy-y) else (y+.155)/.31
            vv=uu+math.dist(border[j],border[a])/.76
            idx=[rings[i][j],rings[i][a],rings[i+1][a],rings[i+1][j]]
            face(idx,'back',[(uu,.31+i*.042),(vv,.31+i*.042),(vv,.352+i*.042),(uu,.352+i*.042)])
    holes=[]
    for sign in (-1,1):
        hole=[]
        for level in (1,-1):
            hole.append([vert(co(sign*(.198 if seat else .265)+.014*cos(T*j/16),.014*sin(T*j/16)+(.0 if seat else .097),level*d/2)) for j in range(16)])
        join(*hole,'pole');holes.append(hole)
    from mathutils.geometry import tessellate_polygon
    for i,ring in enumerate((rings[0],rings[-1])):
        loops=[ring]+[hole[i][::-1] for hole in holes]
        def xy(v):
            x,y,c=vs[v];return V((x,y if seat else c-z,0))
        indices=sum(loops,[])
        for tri in tessellate_polygon([[xy(v) for v in loop] for loop in loops]):
            ind=[indices[j] for j in tri]
            face(ind,['main','back'][i],[(.5+xy(v).x/w,.5-xy(v).y/h) for v in ind],False)
def swing():
    plank(True)
    for a in [-1,1]:
        x=a*.198
        tube(path(lambda t:(x+a*.015*(1-t),.006*sin(t*6),-.212-2.465*t),154),.0129,'rope',12,False,True)
        # The bight spans a limb 13 cm across. The tail returns beside the standing part.
        tube(path(lambda t:(x+.014*a,.076*sin(T*t),-.117+.104*cos(T*t)),36),.013,'rope',10,True)
        tube([(x+.014*a,-.042,-.199),(x+.007*a,-.022,-.236),(x+.008*a,-.018,-.317),(x+.027*a,-.027,-.383)],.0105)
        coil((x+.012*a,-.008,-.265),.023,.0075,5,2,15,7)
        tube(path(lambda t:(x+.026*cos(2*T*t),.026*sin(2*T*t),-2.659+.018*sin(T*3*t)),35),.0128,'rope',8,True)
        tube([(x,0,-2.65),(x+.01*a,.004,-2.687),(x+.024*a,-.005,-2.729),(x+.021*a,-.022,-2.75)],.0115)
        for j in range(5):
            an=T*j/5;tube([(x+.021*a+.006*cos(an),-.022+.006*sin(an),-2.746),(x+.021*a+.012*cos(an),-.027+.012*sin(an),-2.762-R.random()*.012)],.003,'rope',5)
def basket(cx,z,r):
    # Alternating split bamboo courses and uprights, rolled rim and bent handle.
    cy=-.076
    for j in range(16):
        an=T*j/16
        tube(path(lambda t:(cx+cos(an)*r*(.68+.32*t),cy+sin(an)*r*(.68+.32*t),z-r*1.18*(1-t)),3),.0035,'tan',5)
    for j in range(9):
        v=(j+.45)/9
        def point(t):
            rad=r*(.68+.32*v)+.0036*cos(8*T*t+pi*j)
            return (cx+cos(t*T)*rad,cy+sin(t*T)*rad,z-r*1.18*(1-v))
        tube(path(point,32),r*.069,'pole',5,True)
    for a in (0,1):hoop((cx,cy,z-r*1.18*a),r*(1-.32*a),.0055,'tan',2,24,6)
    tube(path(lambda t:(cx+r*cos(t*pi),cy,z+r*1.24*sin(t*pi)),20),.0047,'pole',6)
    tube([(cx,cy,z-r*1.19),(cx,cy,z-r*1.11)],r*.68,'pole',16)
    tube([(cx,-.03,-.591),(cx,cy,z+r*1.21)],.0048)
def shop():
    plank(False)
    for a in [-1,1]:
        x=.265*a
        hoop((x*.81,0,-.02),.016,.0068,'rope',1,14,6)
        coil((x*.824,0,-.053),.008,.0035,3,2,9,5)
        pts=[(x*.81,0,-.029),(x*.924,.009,-.198),(x,.031,-.341),(x,.034,-.379),(x,.02,-.383),(x,-.027,-.382),(x,-.037,-.372),(x,-.035,-.322),(x*.978,-.014,-.283),(x*.946,0,-.245)]
        tube(pts,.0083,'rope',9)
        coil((x*.965,-.005,-.281),.015,.0043,5)
    for j in range(9):
        x=(j-4)*.073
        if j not in [1,7]:flutter((x,-.03,-.594),.039+R.uniform(-.005,.006),[.174,.18,.219,.166,.254,.195,.215,.18,.16][j],['blue','tan','red','tan','blue','red','tan','blue','red'][j],R.uniform(-.013,.013),-.029,R.uniform(-.92,.92),16)
        tube([(x,-.018,-.6),(x,-.035,-.60),(x,-.039,-.60)],lambda t:.006+.004*sin(t*pi),'rust',8)
    basket(-.219,-.776,.075)
    basket(.219,-.736,.056)




