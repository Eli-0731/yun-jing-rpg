"""Procedural surface recipes used by the editable meshes and Cycles baking."""
import bpy


def rgb(hex_color):
    def linear(channel):
        x = int(channel, 16)/255
        return x/12.92 if x < .04045 else ((x+.055)/1.055)**2.4
    return tuple(linear(hex_color[i:i+2]) for i in (0, 2, 4))


def surface(ct, name, colors, style, review):
    m = bpy.data.materials.new("M_" + name)
    n, links, bsdf = ct.nodes(m)
    tex = n.new('ShaderNodeTexCoord').outputs['Object']
    wear = n.new('ShaderNodeAttribute')
    wear.attribute_name = 'wear'
    wear = wear.outputs['Fac']

    def noise(scale, stretch=None, detail=3):
        return ct.nz(n, links, scale, detail, .69, stretch, tex)

    def math(op, a, b=None):
        return ct.mth(n, links, op, a, b)

    def ramp(value, choices):
        return ct.ramp(n, links, value, [(p, rgb(c)) for p,c in choices])

    def mix(weight, a, b, op="MIX"):
        return ct.mix(n,links,weight,a,b,op)

    def set_socket(key, value):
        if isinstance(value, (int,float)):
            bsdf.inputs[key].default_value = value
        else:
            links.new(value,bsdf.inputs[key])

    large = noise(6 if style=="cloth" else 19, detail=4)
    scale, rough, distance, strength = {
        "cloth": (630,.84,.00125,.61), "paper": (510,.83,.00055,.55),
        "dry": (270,.76,.0022,.67), "grain": (435,.57,.00081,.48),
        "chili": (210,.51,.00105,.54), "husk": (410,.83,.00185,.70),
        "hemp": (310,.85,.00125,.64), "metal": (380,.70,.00085,.55)
    }[style]
    fine = noise(scale)
    variation = large
    if style == "cloth":
        sep = n.new('ShaderNodeSeparateXYZ')
        links.new(tex,sep.inputs[0])
        warp = math('SINE', math('MULTIPLY',sep.outputs['X'],1350 if review else 1670))
        weft = math('SINE', math('MULTIPLY',sep.outputs['Z'],1520 if review else 1800))
        grain = math('MULTIPLY', warp, weft)
        grain = math('ADD', .52, math('MULTIPLY', grain, .35))
        fine = mix(.28, grain, fine)
        variation = math('ADD',math('MULTIPLY',large,.77),math('MULTIPLY',wear,.22))
    if style == "paper":
        run = noise(43,(2.8,2.8,.30),4)
        fine = mix(.53,noise(137,(2.1,2.1,.53)),fine)
        variation = math('ADD',math('MULTIPLY',large,.60),math('MULTIPLY',run,.40))
    if style in {"husk","dry","chili"}:
        fine = mix(.62, fine, noise(scale*.35,(2.8,2.8,.40),5))
    if style=="hemp":
        fine=mix(.65,fine,noise(125,(2.6,2.6,.5),4))
    color = ramp(variation,[(.19,colors[0]),(.52,colors[1]),(.80,colors[2])])
    if style in {"cloth","paper","husk","chili","dry"}:
        grime=ct.mask(n, links, noise(28,(1,1,.77),5), .57 if review else .61,.74)
        color=mix(math('MULTIPLY',grime,.47 if review else .30),color,rgb(colors[0]),"MIX")
    if style=="paper":
        color=mix(math('MULTIPLY',wear,.59 if review else .46),color,rgb(colors[0]))
    color=mix(.58 if style=="cloth" else .32,color,
              ramp(fine,[(.10,"8d8174"),(.50,"eae2d6"),(.85,"fff8e9")]),"MULTIPLY")
    set_socket('Base Color',color)
    set_socket('Roughness',math('ADD',rough-.12,math('MULTIPLY',fine,.22)))
    set_socket('Normal',ct.bump(n,links,fine,strength,distance))
    if style == "cloth":
        set_socket('Sheen Weight',.23)
        set_socket('Sheen Roughness',.81)
        set_socket('Subsurface Weight',.045)
    elif style == "paper" or name.startswith("garlic"):
        transluc=n.new('ShaderNodeBsdfTranslucent')
        links.new(color,transluc.inputs['Color'])
        scatter=n.new('ShaderNodeMixShader')
        scatter.inputs[0].default_value= .42 if name=="paper_white" else (.34 if style=="paper" else .16)
        links.new(bsdf.outputs[0],scatter.inputs[1])
        links.new(transluc.outputs[0],scatter.inputs[2])
        output=next(x for x in n if x.type=='OUTPUT_MATERIAL')
        links.new(scatter.outputs[0],output.inputs['Surface'])
        m["export_transmission"]=.24 if name=="paper_white" else (.18 if style=="paper" else .12)
    elif style == "metal":
        set_socket('Metallic',.72)
    m.diffuse_color=(*rgb(colors[1]),1)
    return m


def make_materials(ct,revision):
    wood_specs={
        "bark": ('Z', ('392d26','625446','8a7962'),1),
        "sapwood": ('Z', ('67543c','9a805f','bfa27c'),.83),
        "bamboo": ('X', ('61492d','a0834e','c2ad75'),.75),
        "rib": ('Z', ('665034','a4854e','d1ac71'),.68),
        "cap": ('Z', ('30201b','594037','83654c'),.91),
        "cap_edge": ('Z', ('493023','74533b','a17b58'),.88),
    }
    mats={}
    for key,(axis,palette,crack) in wood_specs.items():
        mats[key]=ct.old_wood("M_"+key,axis,tuple(map(rgb,palette)),crack)
        mats[key].diffuse_color=(*rgb(palette[1]),1)
        if key=="bamboo":
            n,l,p=ct.nodes(mats[key])
            old=p.inputs['Base Color'].links[0].from_socket
            w=n.new('ShaderNodeAttribute')
            w.attribute_name='wear'
            rings=ct.mask(n,l,w.outputs['Fac'],.48,.76)
            l.new(ct.mix(n,l,rings,old,rgb("6e5335")),p.inputs['Base Color'])
    n,l,p=ct.nodes(mats["bark"])
    old=p.inputs['Base Color'].links[0].from_socket
    w=n.new('ShaderNodeAttribute')
    w.attribute_name='wear'
    strand=ct.nz(n,l,11,4,.67,(2.8,2.8,.48))
    fade=ct.mth(n,l,'ADD',ct.mth(n,l,'MULTIPLY',w.outputs['Fac'],.88),
                 ct.mth(n,l,'MULTIPLY',strand,.24))
    peeled=ct.mask(n,l,fade,.48,.68)
    exposed=ct.mix(n,l,strand,rgb("75654e"),rgb("ad9270"))
    l.new(ct.mix(n,l,peeled,old,exposed),p.inputs['Base Color'])
    colors={
        "indigo": ("263b51","476883","78909b","cloth"),
        "indigo_dark": ("29323c","425772","677887","cloth"),
        "indigo_fade": ("34414b","6c8796","a7abb1","cloth"),
        "blue_edge": ("4f5260","81909c","aaa9aa","cloth"),
        "linen": ("8c7657","b6a485","ded0aa","cloth"),
        "linen_edge": ("786747","a19176","c7b999","cloth"),
        "patch": ("303745","536171","75868a","cloth"),
        "stitch": ("766457","b4a494","ccc1a0","hemp"),
        "hemp": ("675035","9a8055","c0a982","hemp"),
        "iron": ("2c2321","443c38","746459","metal"),
        "paper_red": ("7c291f","b13d2c","cb6149","paper"),
        "paper_old": ("966052","cd846d","e2a185","paper"),
        "paper_white": ("a99474","d4c6a5","e3d9bb","paper"),
        "paper_edge": ("ab7860","d6a889","e5c4a5","paper"),
        "tassel": ("6d2924","9b3431","ba4b40","cloth"),
        "tassel_dark": ("572627","7c352b","9f4433","cloth"),
        "husk": ("8d794f","b6a077","d0bd87","husk"),
        "husk_dark": ("6d5e38","99834e","b7a474","husk"),
        "grain": ("aa6d24","d8a743","e8c562","grain"),
        "grain_light": ("b08d43","e7bd63","ead08d","grain"),
        "grain_amber": ("9a5d24","c88e32","e4ab4d","grain"),
        "grain_brown": ("6d471e","a17137","b9802f","grain"),
        "corn_core": ("82623f","b19258","d3b475","dry"),
        "chili_red": ("552018","9a3724","c35b42","chili"),
        "chili_deep": ("471f20","732c25","9a4436","chili"),
        "chili_russet": ("783321","a94b31","bc6243","chili"),
        "stem": ("49432c","746d3e","a09a60","husk"),
        "garlic_skin": ("a69c83","d9ccb3","e5d9c0","husk"),
        "garlic_purple": ("8d7771","c5ac9e","e3d5bc","husk"),
        "root": ("715941","a68d6b","c2a783","hemp"),
        "leaf_brown": ("443827","6d5741","9c865b","dry"),
        "leaf_green": ("34402b","5d6540","91865b","dry"),
        "root_slice": ("756349","a08e62","c5ac78","dry"),
    }
    for key,(a,b,c,style) in colors.items():
        mats[key]=surface(ct,key,(a,b,c),style,revision)
    return mats
