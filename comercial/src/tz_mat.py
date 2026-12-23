"""Materiales, texturas y utilidades de nodos para TURBAZO."""
import bpy, os, math
S=os.environ.get('TZ_WORK','/tmp/tz'); TEX=S+'/tex/'
LIME=(0.50,0.95,0.02); VIOLET=(0.16,0.02,0.62); MAGENTA=(0.86,0.015,0.27); CYAN=(0.02,0.62,0.85)
_c={}
FOG={'col':(0,0,0),'den':0.0,'start':0.0}      # niebla por distancia, igual para todos los materiales de una escena
def img(path,srgb=True):
    k=(path,srgb)
    if k in _c: return _c[k]
    i=bpy.data.images.load(path,check_existing=False)
    i.colorspace_settings.name='sRGB' if srgb else 'Non-Color'; _c[k]=i; return i
def clear(): _c.clear()
class NT:
    def __init__(s,mat):
        mat.use_nodes=True; s.m=mat; s.t=mat.node_tree; s.t.nodes.clear()
    def n(s,typ,**k):
        nd=s.t.nodes.new(typ)
        for a,v in k.items():
            if a=='inp':
                for i,val in v.items():
                    so=nd.inputs[i]
                    if isinstance(val,bpy.types.NodeSocket): s.t.links.new(val,so)
                    else:
                        if so.type=='RGBA' and len(val)==3: val=(*val,1)
                        so.default_value=val
            else: setattr(nd,a,v)
        return nd
    def math(s,op,a,b=0.0,clamp=False):
        return s.n('ShaderNodeMath',operation=op,use_clamp=clamp,inp={0:a,1:b}).outputs[0]
    def mix(s,f,a,b):
        nd=s.n('ShaderNodeMix',data_type='RGBA'); 
        for i,v in ((0,f),(6,a),(7,b)):
            so=nd.inputs[i]
            if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,so)
            else: so.default_value=(*v,1) if (so.type=='RGBA' and len(v)==3) else v
        return nd.outputs[2]
    def ramp(s,f,stops,interp='LINEAR'):
        nd=s.n('ShaderNodeValToRGB',inp={0:f}); r=nd.color_ramp; r.interpolation=interp
        while len(r.elements)<len(stops): r.elements.new(0.5)
        for e,(p,c) in zip(r.elements,stops): e.position=p; e.color=(*c,1) if len(c)==3 else c
        return nd.outputs[0]
    def out(s,sh,fog=True):
        o=s.n('ShaderNodeOutputMaterial')
        if fog and FOG['den']>0:
            cd=s.n('ShaderNodeCameraData').outputs['View Distance']
            d=s.math('MAXIMUM',s.math('SUBTRACT',cd,FOG['start']),0.0)
            f=s.math('SUBTRACT',1.0,s.math('EXPONENT',s.math('MULTIPLY',d,-FOG['den'])))
            f=s.math('MULTIPLY',f,s.n('ShaderNodeLightPath').outputs['Is Camera Ray'])
            em=s.n('ShaderNodeEmission',inp={0:FOG['col'],1:1.0})
            sh=s.n('ShaderNodeMixShader',inp={0:f,1:sh,2:em.outputs[0]}).outputs[0]
        s.t.links.new(sh,o.inputs[0]); s.m.cycles.emission_sampling='NONE'; return s.m
def pbr(name,col=(.5,.5,.5),rough=.5,metal=0,coat=0,emit=None,es=0,fog=True,crough=.03,sample=False,aniso=0):
    m=bpy.data.materials.new(name); t=NT(m)
    i={'Base Color':col,'Roughness':rough,'Metallic':metal,'Coat Weight':coat,'Coat Roughness':crough}
    if emit: i.update({'Emission Color':emit,'Emission Strength':es})
    p=t.n('ShaderNodeBsdfPrincipled',inp=i); t.out(p.outputs[0],fog)
    if sample: m.cycles.emission_sampling='FRONT_BACK'
    return m
def glow(name,col,s,sample=False,fog=True):
    m=bpy.data.materials.new(name); t=NT(m)
    t.out(t.n('ShaderNodeEmission',inp={0:col,1:s}).outputs[0],fog)
    if sample: m.cycles.emission_sampling='FRONT_BACK'
    return m
def texmat(name,pre,scale=.1,tint=None,bump=1.0,coords='Object',rough_mul=1.0,blend=.3,metal=0):
    """PBR fotográfico (Poly Haven, CC0) con proyección de caja."""
    m=bpy.data.materials.new(name); t=NT(m)
    co=t.n('ShaderNodeTexCoord').outputs[coords] if coords!='World' else t.n('ShaderNodeNewGeometry').outputs['Position']
    mp=t.n('ShaderNodeMapping',inp={0:co,3:(scale,)*3}).outputs[0]
    def tx(suf,s): return t.n('ShaderNodeTexImage',image=img(f'{TEX}{pre}_{suf}.jpg',s),projection='BOX',projection_blend=blend,inp={0:mp}).outputs[0]
    c=tx('d',True)
    if tint: c=t.n('ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY',inp={0:1.0,6:c,7:tint}).outputs[2]
    b=t.n('ShaderNodeBump',inp={'Strength':.8,'Distance':bump,'Height':tx('h',False)})
    p=t.n('ShaderNodeBsdfPrincipled',inp={'Base Color':c,'Roughness':t.math('MULTIPLY',tx('r',False),rough_mul),'Normal':b.outputs[0],'Metallic':metal})
    t.out(p.outputs[0]); return m
