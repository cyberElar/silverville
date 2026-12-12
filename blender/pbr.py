import bpy

def apply_surfaces(root,materials,objects):
    for obj in objects:
        data=obj.data
        if not any(m.name.split(' ')[0] in ('Meadow','Sandstone','Macadam') for m in data.materials):continue
        layer=data.uv_layers.new(name='SurfaceUV')
        coords=[]
        for p in data.polygons:
            nx,ny,nz=map(abs,p.normal)
            axes=(0,1) if nz>=max(nx,ny) else (1,2) if nx>ny else (0,2)
            for vid in p.vertices:
                v=data.vertices[vid].co
                coords.extend((v[axes[0]],v[axes[1]]))
        layer.uv.foreach_set('vector',coords)
    art={'Meadow':('leafy_grass',4.6,.56),'Sandstone':('concrete_pavement',4.1,.8),'Macadam':('clean_asphalt',4.3,.81)}
    for mat in materials.values():
        name=mat.name.split(' ')[0]
        if name not in art:continue
        stem,scale,strength=art[name]
        tree=mat.node_tree;link=tree.links.new
        shader=tree.nodes.get('Principled BSDF')
        def node(t,x,y):
            block=tree.nodes.new(t);block.location=(x,y);return block
        uv=node('ShaderNodeTexCoord',-1150,-420)
        mapping=node('ShaderNodeVectorMath',-907,-420)
        mapping.operation='SCALE';mapping.inputs['Scale'].default_value=1/scale
        link(uv.outputs['UV'],mapping.inputs[0])
        def image(channel,y):
            tex=node('ShaderNodeTexImage',-672,y)
            path=root/'assets'/'pbr'/(stem+'_'+channel+'_1k.jpg')
            tex.image=bpy.data.images.load(str(path),check_existing=True)
            if not tex.image.packed_file:tex.image.pack()
            if channel!='diff':tex.image.colorspace_settings.name='Non-Color'
            link(mapping.outputs[0],tex.inputs[0])
            return tex.outputs[0]
        diff=image('diff',-328);normal=image('nor_gl',-977)
        gloss=image('rough',-647)
        blend=node('ShaderNodeMixRGB',-261,-355)
        blend.inputs[0].default_value=strength
        link(shader.inputs['Base Color'].links[0].from_socket,blend.inputs[1])
        link(diff,blend.inputs[2]);link(blend.outputs[0],shader.inputs['Base Color'])
        link(gloss,shader.inputs['Roughness'])
        norm=node('ShaderNodeNormalMap',-260,-795)
        norm.inputs[0].default_value=.56
        link(normal,norm.inputs[1]);link(norm.outputs[0],shader.inputs['Normal'])

