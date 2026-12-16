"""Localized v003 changes to the v002 procedural materials."""
import bpy

from life_materials import rgb
from life_materials_v002 import make_materials as previous_materials, rebuild


def attribute(nodes, name):
    node=nodes.new('ShaderNodeAttribute')
    node.attribute_name=name
    return node.outputs['Fac']


def indigo(ct,mat):
    nodes,links,bsdf=ct.nodes(mat)
    dye=ct.ramp(nodes,links,attribute(nodes,'wear'),
                [(0,rgb("1F2A40")),(.50,rgb("33445F")),(1,rgb("5D6F8C"))])
    links.new(dye,bsdf.inputs['Base Color'])
    bsdf.inputs['Sheen Weight'].default_value=.055
    bsdf.inputs['Specular IOR Level'].default_value=.12
    mat.diffuse_color=(*rgb("33445F"),1)


def red_paper(ct,mat):
    nodes,links,bsdf=ct.nodes(mat)
    red=rgb("8E1F17")
    ribs=ct.mth(nodes,links,'MULTIPLY',attribute(nodes,'wear'),.38)
    color=ct.mix(nodes,links,ribs,red,rgb("641814"))
    dust=ct.mth(nodes,links,'MULTIPLY',attribute(nodes,'paper_dust'),.64)
    color=ct.mix(nodes,links,dust,color,rgb("807267"))
    streaks=ct.nz(nodes,links,52,2,.48,(2.3,2.3,.026))
    mask=ct.mask(nodes,links,streaks,.60,.78)
    color=ct.mix(nodes,links,ct.mth(nodes,links,'MULTIPLY',mask,.18),color,rgb("B45A47"))
    links.new(color,bsdf.inputs['Base Color'])
    translucent=next(n for n in nodes if n.type=='BSDF_TRANSLUCENT')
    links.new(color,translucent.inputs['Color'])
    mat.diffuse_color=(*red,1)


def corn_kernel(ct,mat,palette):
    rebuild(ct,mat,"grain",palette,"grain")
    nodes,links,bsdf=ct.nodes(mat)
    wear=attribute(nodes,'wear')
    color=ct.ramp(nodes,links,wear,[(.18,rgb(palette[0])),(.57,rgb(palette[1])),
                                    (.79,rgb(palette[2]))])
    links.new(color,bsdf.inputs['Base Color'])
    rough=ct.mth(nodes,links,'ADD',.69,ct.mth(nodes,links,'MULTIPLY',wear,.17))
    links.new(rough,bsdf.inputs['Roughness'])
    bsdf.inputs['Specular IOR Level'].default_value=0
    bsdf.inputs['Coat Weight'].default_value=0
    bsdf.inputs['Subsurface Weight'].default_value=.025
    mat["export_specular"]=0.0


def make_materials(ct,revision):
    mats=previous_materials(ct,revision)
    for key in ("indigo","indigo_dark","indigo_fade"):
        indigo(ct,mats[key])
    for key,palette in {
        "blue_edge":("253049","394D6D","647690"),
        "hem_thread":("2D3951","586C88","75879F"),
        "patch":("263D58","42657E","69809A"),
        "patch_ochre":("655139","8F724A","AA8D61"),
    }.items():
        if key not in mats:
            mats[key]=bpy.data.materials.new("M_"+key)
        rebuild(ct,mats[key],key,palette,"cotton")
        nodes,links,bsdf=ct.nodes(mats[key])
        bsdf.inputs['Sheen Weight'].default_value=.075
    red_paper(ct,mats["paper_red"])
    for key,palette in {
        "grain":("AD7425","D9A33A","E1B552"),
        "grain_light":("C28D2D","DCAC45","E8BB60"),
        "grain_amber":("A76A25","C7822A","D3963D"),
        "grain_brown":("79522A","A87737","BA8A42"),
    }.items():
        corn_kernel(ct,mats[key],palette)
    return mats

