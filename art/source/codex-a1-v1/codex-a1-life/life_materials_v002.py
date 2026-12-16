"""Second-review procedural material recipes and their glTF transmission values."""
import bpy

from life_materials import make_materials as base_materials, rgb


def rebuild(ct, mat, key, palette, style):
    nodes, links, bsdf = ct.nodes(mat)
    for node in list(nodes):
        if node.type not in {"BSDF_PRINCIPLED","OUTPUT_MATERIAL"}:
            nodes.remove(node)
    coords=nodes.new('ShaderNodeTexCoord').outputs['Object']
    attr=nodes.new('ShaderNodeAttribute')
    attr.attribute_name='wear'
    wear=attr.outputs['Fac']

    def n(scale, stretch=None, detail=3):
        return ct.nz(nodes,links,scale,detail,.66,stretch,coords)

    def math(op,a,b):
        return ct.mth(nodes,links,op,a,b)

    def ramp(value,stops):
        return ct.ramp(nodes,links,value,[(p,rgb(col)) for p,col in stops])

    def mix(weight,a,b):
        return ct.mix(nodes,links,weight,a,b)

    def bind(socket,value):
        if isinstance(value,(float,int)):
            bsdf.inputs[socket].default_value=value
        else:
            links.new(value,bsdf.inputs[socket])

    midway=n(17)
    fine=n(540)
    depth=.00035
    strength=.48
    rough=.70
    if style=="cotton":
        warp=n(670,(1.25,.50,.18))
        weft=n(610,(.17,.63,1.04))
        slubs=ct.mask(nodes,links,n(310,(.7,.33,1.9),4),.56,.82)
        fine=mix(.29,mix(.46,warp,weft),slubs)
        midway=mix(.69,n(15,None,4),wear)
        midway=math("SUBTRACT",midway,.065 if "indigo" in key else 0)
        depth,strength,rough=.00095,.68,.86
        bind("Specular IOR Level",.23)
        bind("Sheen Weight",.07 if key.startswith("tassel") else .19)
        bind("Sheen Roughness",.86)
        bind("Subsurface Weight",0)
    elif style=="paper":
        fibers=n(555,(1.5,1.5,.39))
        fine=mix(.34,fibers,n(185,(1.4,1.4,.54),5))
        rain=ct.mask(nodes,links,n(54,(2.9,2.9,.13),4),.45,.76)
        midway=mix(.49,n(12,None,4),rain)
        bind("Specular IOR Level",.19)
        depth,strength,rough=.00014,.26,.87
    elif style=="husk":
        veins=n(157,(3.5,3.5,.19),5)
        fine=mix(.64,veins,n(650,(2,2,.53)))
        midway=mix(.59,n(35,(3.9,3.9,.18),4),n(12))
        depth,strength,rough=.00157,.58,.84
    elif style=="garlic":
        veins=n(94,(3.5,3.5,.20),3)
        purple=ct.mask(nodes,links,veins,.47 if key.endswith("purple") else .57,.75)
        midway=mix(.38,n(32,(1,1,.34),5),wear)
        fine=mix(.69,n(670,(2.3,2.3,.51)),veins)
        depth,strength,rough=.00043,.52,.77
    elif style=="grain":
        fine=mix(.33,n(510),n(193,(1.7,1.7,.58)))
        midway=mix(.48,n(46,None,3),wear)
        depth,strength,rough=.00026,.38,.43
        bind("Subsurface Weight",.13)
        bind("Subsurface Scale",.0028)
        bind("Coat Weight",.12)
        bind("Coat Roughness",.43)
    elif style=="chili":
        wrinkles=n(126,(1.5,1.5,.56),5)
        fine=mix(.71,n(360),wrinkles)
        midway=mix(.46,n(29,None,4),wear)
        depth,strength,rough=.00185,.62,.38
        bind("Coat Weight",.23)
        bind("Coat Roughness",.41)

    lo,mid,hi=palette
    color=ramp(midway,[(.20,lo),(.52,mid),(.79,hi)])
    if style=="paper":
        rib=ct.mask(nodes,links,wear,.06,.53)
        color=mix(math('MULTIPLY',rib,.65),color,rgb(lo))
        if key=="paper_old":
            tide=ct.mask(nodes,links,wear,.57,.98)
            color=mix(math('MULTIPLY',tide,.73),color,
                      ramp(rain,[(.17,"956151"),(.57,"dbb292"),(.85,"e3bfa9")]))
        elif key!="paper_edge":
            z=ct.obj_z(nodes,links)
            dust=math('MULTIPLY',ct.mask(nodes,links,z,-.17,-.10),n(108))
            color=mix(dust,color,rgb("615146"))
    elif style=="garlic":
        color=mix(math('MULTIPLY',purple,.73),color,rgb("794b58" if key.endswith("purple") else "9e6874"))
    elif style=="cotton":
        discolor=ct.mask(nodes,links,n(135,(1,1,.71),4),.55,.84)
        color=mix(math('MULTIPLY',discolor,.35),color,rgb(lo))
    color=ct.mix(nodes,links,.26,color,ramp(fine,[(.12,"888079"),(.52,"ebe3d8"),(.91,"fffdf1")]),'MULTIPLY')
    bind("Base Color",color)
    bind("Roughness",math('ADD',rough-.13,math('MULTIPLY',fine,.25)))
    bind("Normal",ct.bump(nodes,links,fine,strength,depth))
    mat.diffuse_color=(*rgb(mid),1)

    out=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
    links.new(bsdf.outputs[0],out.inputs['Surface'])
    if style in ("paper","garlic"):
        trans=nodes.new('ShaderNodeBsdfTranslucent')
        links.new(color,trans.inputs['Color'])
        diffuse=nodes.new('ShaderNodeMixShader')
        diffuse.inputs[0].default_value=.43 if style=="paper" else .30
        links.new(bsdf.outputs[0],diffuse.inputs[1])
        links.new(trans.outputs[0],diffuse.inputs[2])
        links.new(diffuse.outputs[0],out.inputs['Surface'])
        if style=="paper":
            through=nodes.new('ShaderNodeBsdfTransparent')
            through.inputs[0].default_value=(*rgb("d7ac90" if key!="paper_white" else "efdfc4"),1)
            scatter=nodes.new('ShaderNodeMixShader')
            scatter.inputs[0].default_value=.10 if key!="paper_edge" else .06
            links.new(diffuse.outputs[0],scatter.inputs[1])
            links.new(through.outputs[0],scatter.inputs[2])
            links.new(scatter.outputs[0],out.inputs['Surface'])
        mat["export_transmission"]=.36 if key=="paper_white" else .29 if style=="paper" else .15


def wood(ct,mats,key,axis,palette,crack):
    mat=ct.old_wood("M_"+key+"_v002",axis,tuple(map(rgb,palette)),crack)
    mats[key]=mat
    mat.diffuse_color=(*rgb(palette[1]),1)
    nodes,links,bsdf=ct.nodes(mat)
    old=bsdf.inputs['Base Color'].links[0].from_socket
    w=nodes.new('ShaderNodeAttribute')
    w.attribute_name='wear'
    if key=="bamboo":
        stem=ct.nz(nodes,links,81,4,.72,(.3,2.2,2.2))
        spots=ct.mask(nodes,links,ct.nz(nodes,links,43,4,.68),.53,.76)
        fingerprints=ct.mask(nodes,links,ct.nz(nodes,links,17,5,.70,(.8,2,1.3)),.54,.69)
        rings=ct.mask(nodes,links,w.outputs['Fac'],.45,.77)
        grain=ct.mix(nodes,links,stem,old,rgb("a59b78"))
        grain=ct.mix(nodes,links,spots,grain,rgb("554c39"))
        grain=ct.mix(nodes,links,fingerprints,grain,rgb("56483b"))
        color=ct.mix(nodes,links,rings,grain,rgb("383229"))
        links.new(ct.bump(nodes,links,stem,.41,.00085),bsdf.inputs["Normal"])
        bsdf.inputs['Roughness'].default_value=.84
    elif key=="bark":
        peeling=ct.nz(nodes,links,31,4,.69,(3,3,.32))
        expose=ct.mth(nodes,links,'ADD',w.outputs['Fac'],ct.mth(nodes,links,'MULTIPLY',peeling,.20))
        exposed=ct.mix(nodes,links,peeling,rgb("6b6558"),rgb("a09885"))
        color=ct.mix(nodes,links,ct.mask(nodes,links,expose,.52,.74),old,exposed)
        ground=ct.mth(nodes,links,'SUBTRACT',1,ct.mask(nodes,links,ct.obj_z(nodes,links),.025,.27))
        dirt=ct.mth(nodes,links,'MULTIPLY',ground,ct.nz(nodes,links,24,5,.70))
        color=ct.mix(nodes,links,ct.mask(nodes,links,dirt,.09,.62),color,rgb("392d22"))
    else:
        color=old
    links.new(color,bsdf.inputs['Base Color'])


def make_materials(ct,revision):
    mats=base_materials(ct,1)
    wood(ct,mats,"bark","Z",("33312d","5e5951","8a8174"),1.34)
    wood(ct,mats,"sapwood","Z",("53483c","8d8070","b9aa94"),1.10)
    wood(ct,mats,"bamboo","X",("535044","837c60","aaa17f"),.36)
    wood(ct,mats,"rib","Z",("3a2d20","685238","a38155"),.55)
    recipes={
        "indigo": ("26324a","3a4c6b","6f82a0","cotton"),
        "indigo_dark": ("202a3f","303d57","586d8d","cotton"),
        "indigo_fade": ("2c3851","485d7e","6f82a0","cotton"),
        "blue_edge": ("374256","657385","9c9e9a","cotton"),
        "linen": ("766042","a3906f","ccbc98","cotton"),
        "linen_edge": ("685539","9e916f","b8aa88","cotton"),
        "patch": ("202c40","334764","51617d","cotton"),
        "patch_ochre": ("635033","957648","b3945b","cotton"),
        "tassel": ("4c1414","7a1e1a","92342b","cotton"),
        "tassel_dark": ("361314","591917","702520","cotton"),
        "paper_red": ("642419","ab3b28","c76348","paper"),
        "paper_old": ("a9624d","dc9b81","edbba0","paper"),
        "paper_white": ("a6957a","e1d3b1","f1e2c3","paper"),
        "paper_edge": ("a77d66","c8a58e","e3bfa2","paper"),
        "husk": ("78623d","b19a68","d0b884","husk"),
        "husk_dark": ("635437","978257","b9a16d","husk"),
        "grain": ("ab6913","cf8c22","e5aa3d","grain"),
        "grain_light": ("bd8425","e4b24a","f5cb68","grain"),
        "grain_amber": ("a35b14","c67e20","dc9a2e","grain"),
        "grain_brown": ("65431f","905924","be8336","grain"),
        "garlic_skin": ("a6977d","c9bc9f","ddd0b5","garlic"),
        "garlic_purple": ("7e5a5c","b29a8d","d6c2a5","garlic"),
        "root": ("47301f","745638","9e7f56","husk"),
        "chili_red": ("4e1916","8f2920","be4830","chili"),
        "chili_deep": ("3d1419","68221d","91382c","chili"),
        "chili_russet": ("62241a","9d3923","c45939","chili"),
    }
    for key,(*palette,style) in recipes.items():
        if key not in mats:
            mats[key]=bpy.data.materials.new("M_"+key)
        rebuild(ct,mats[key],key,palette,style)
    return mats


