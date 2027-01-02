"""QN05b: the salt jar, the oil jar and the big jar under its cloth. Reference: art/references/QN05b/smallgoods-three-view-cand-3.png and the room picture."""
from math import sin, cos, pi
import random
from mathutils import Matrix, noise
import qn5_kit as K
from qn5_kit import V, P, G
import qn5_mats as MM
import qn5_small as Q
import gd30

ID = 'QN05b'
REF = 'art/references/QN05b/smallgoods-three-view-cand-3.png'
ROOM = 'art/references/QN05a/shop-inside-r5-cand-2.png'
BAM = dict(base=(.255, .175, .092))


def salt_jar():
    M = dict(pot=Q.glaze('SaltGlaze', foot=.052, H=.285, runs=.8), wood=MM.wood('SaltLid', base=(.185, .128, .082), foot=None, weather=.3, grime=.7, along=.8, across=.4), spoon=MM.wood('SaltSpoon', base=(.225, .145, .080), foot=None, weather=.05, grime=.4, along=.5, across=.25),
             salt=MM.skin('SaltCrust', (.520, .490, .440), (.330, .285, .225), .45, 90., 0, .88, .0060, .25, blot=.5))
    b = K.buf()
    Q.jar(b, [(.112, 0), (.122, .006), (.146, .040), (.172, .095), (.180, .140), (.170, .190), (.146, .226), (.131, .242), (.128, .254), (.137, .266), (.143, .275), (.140, .283), (.130, .284), (.120, .276), (.114, .255), (.116, .225)], 56, 40, 3, rim=.268)
    pot = [b.obj('Pot', M['pot'], 0)]
    lid, R = Q.roundlid(M['wood'], .157, .3105, .022, (.8, 1.1, .95), 4, turn=.18, tilt=(.9, .030))
    hb = [K.timber('LidGrip', M['wood'], [(-.050, 0, .0240), (.050, 0, .0240)], .036, .048, ch=.008, seg=.03, seed=6, tv=.6, rough=.0014, corner=3, wear=lambda p: .7)]
    hb[0].data.transform(R)
    s = K.buf()                                                                              # crust that has crept over the lip
    for a0, a1, k, sd in ((-1.9, -.35, 1.0, 1), (1.9, 2.5, .7, 2), (-2.75, -2.45, .6, 3)):
        n = max(8, int((a1 - a0) / .028))
        def q(i, j):
            t = i / n
            a = a0 + (a1 - a0) * t
            e = sin(pi * t) ** .45 * k * (.45 + .95 * max(0, .5 + noise.noise(V((a * 5, sd, 0))) * 1.3))
            f = -.75 + 2.5 * j / 7
            r = .136 + .0165 * e * cos(f) + .0065 * noise.noise(V((a * 30, f * 3, sd)))
            z = .2790 + .0105 * e * sin(f) - (.016 * e * max(0, noise.noise(V((a * 9, 4, sd))) + .25) if j < 2 else 0)
            return V((r * cos(a), r * sin(a), min(z, .2885)))
        K.grid(s, q, n, 7, lambda i, j: (i * .007, j * .005), lambda i, j: (i * .0075, j * .006 + sd * .05), .5, flip=True, small=1.4)
    sp = Q.ladle(M['spoon'], 'Spoon', .300, .034, .020, 8)
    T = Matrix.Translation(V((.226, -.055, .0375))) @ Matrix.Rotation(-.245, 4, 'Y') @ Matrix.Rotation(.05, 4, 'X')
    for o in sp:
        o.data.transform(T)
    obs = pot + lid + hb + [P.outward(s.obj('Salt', M['salt'], 0))] + sp
    lo = min(v.co.z for o in obs for v in o.data.vertices)
    for o in obs:
        o.data.transform(Matrix.Translation(V((0, 0, -lo))))
    return dict(name_zh='鹽甕', note='矮胖的醬釉甕，釉流下來、底下露胎；三片木板拼的蓋子，鹽從口邊結出一圈白殼；木勺靠在旁邊。', origin='底部中心，z=0', reference=REF, groups={'Goods': obs}, atlas={'Goods': 1024}, sharpen={'Goods': .5}, sharpen_normal={'Goods': .3}, ao_floor={'Goods': .2},
                boxes=[((-.18, -.18, 0), (.18, .18, .36))], info=dict(origin_x_centre_m=.035), close=[((.28, -.62, .55), (.02, 0, .22))])


def oil_pot():
    H = .565
    M = dict(pot=Q.glaze('OilGlaze', base=(.040, .018, .011), amber=(.150, .066, .024), foot=.085, H=H, runs=.65, rough=.17, oil=(-.015, .030, .565, .17)), bam=G.culm('DipperBamboo', base=(.300, .195, .092), blotch=.25), cord=G.cord('DipperCord', base=(.300, .222, .125), r=.0026, pitch=.018))
    b = K.buf()
    Q.jar(b, [(.108, 0), (.116, .006), (.136, .070), (.166, .190), (.185, .310), (.184, .380), (.160, .448), (.118, .494), (.093, .513), (.088, .528), (.094, .541), (.103, .551), (.103, .560), (.094, .565), (.083, .560), (.079, .540), (.088, .500), (.12, .46)], 60, 52, 5, rim=.545)
    obs = [b.obj('Pot', M['pot'], 0)]
    h, t = K.buf(), K.buf()
    z = H + .0125
    K.culm(h, (-.205, -.010, z + .012), (.290, .012, z - .002), .0085, .0072, 4, 10, .145, .6)
    c = V((-.222, -.011, z - .012))                                                          # the cup: a joint of thick bamboo, on its side a little
    u = K.buf()
    pr = [(.0005, -.036), (.030, -.036), (.0335, -.033), (.0340, .0), (.0345, .034), (.0300, .0345), (.0295, .0), (.0290, -.029), (.0005, -.030)]
    K.turned(u, pr, 26, 16, raw=True, tv=.5)
    cup = u.obj('Cup', M['bam'], 35)
    cup.data.transform(Matrix.Translation(c) @ Matrix.Rotation(.42, 4, 'X') @ Matrix.Rotation(-.10, 4, 'Y'))
    for x in (-.058, .060):                                                                  # cord wound on it where it lies on the lip
        for k in range(5):
            n = 10
            K.rope(t, [V((x + .0046 * (k - 2), -.0005 + x * .045 + .0108 * cos(2 * pi * i / n), z + .0065 - (x + .2) * .0285 + .0108 * sin(2 * pi * i / n))) for i in range(n)], .0024, 5, .5, close=True)
    obs += [P.outward(h.obj('Handle', M['bam'], 40)), cup, P.outward(t.obj('Cord', M['cord'], 0))]
    return dict(name_zh='油罈', note='高身小口的醬釉罈，口沿到肚子掛著一道黑亮的油漬；竹筒提子橫擱在口上。', origin='底部中心，z=0', reference=REF, groups={'Goods': obs}, atlas={'Goods': 1024}, sharpen={'Goods': .5}, sharpen_normal={'Goods': .3}, ao_floor={'Goods': .2},
                boxes=[((-.17, -.17, 0), (.17, .17, .56))], info=dict(origin_x_centre_m=.016), close=[((.10, -.70, .80), (-.03, 0, .47))])


def big_jar():
    H = .70
    M = dict(pot=Q.glaze('BigGlaze', base=(.034, .017, .011), amber=(.130, .062, .026), foot=.10, H=H, runs=.5, mottle=.55, rough=.24, dust=.6), cloth=MM.sackcloth('JarCloth', base=(.285, .205, .168), dirt=.8, floor=0, yarn=.0022), cord=G.cord('JarCord', base=(.300, .222, .125), r=.0045, pitch=.028))
    b, t = K.buf(), K.buf()
    pr = [(.150, 0), (.160, .008), (.190, .090), (.232, .230), (.262, .380), (.262, .460), (.232, .545), (.185, .602), (.158, .625), (.152, .643), (.160, .660), (.170, .672), (.166, .684), (.150, .684), (.142, .66)]
    Q.jar(b, pr, 64, 50, 7)
    obs = [b.obj('Pot', M['pot'], 0), Q.cap('Cloth', M['cloth'], .1715, .690, .1565, .646, .285, 4, 13, .62, dome=.010, thick=.0018, body=pr)]
    Q.neck_cord(t, .1575, .646, 3, .0045, 2, ln=.085)
    return dict(name_zh='大酒甕', note='半人高的醬釉大甕，口上蒙一塊粗布、用麻繩紮緊，布角垂下來。', origin='底部中心，z=0', reference=ROOM, groups={'Goods': obs + [P.outward(t.obj('Cord', M['cord'], 0))]}, atlas={'Goods': 1024}, sharpen={'Goods': .5}, sharpen_normal={'Goods': .3}, ao_floor={'Goods': .2},
                boxes=[((-.23, -.23, 0), (.23, .23, .70))], info={}, close=[((.25, -1.0, 1.15), (0, 0, .60))])


ITEMS = dict(SaltJar=salt_jar, OilPot=oil_pot, WineJar=big_jar)
