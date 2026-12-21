"""Optional SDK cross-check. Requires a private live2d-py installation, Qt, OpenGL and NumPy.
No SDK, OpenGL library or binding is redistributed with the desktop build.
"""

def main():
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QOffscreenSurface, QOpenGLContext
    from PySide6.QtOpenGL import QOpenGLFramebufferObject
    app=QApplication([])
    surf=QOffscreenSurface()
    surf.create()
    ctx=QOpenGLContext()
    assert ctx.create() and ctx.makeCurrent(surf)
    from OpenGL.GL import glViewport,glClear,glClearColor,GL_COLOR_BUFFER_BIT
    import live2d as ld
    ld.setLogEnable(False) if hasattr(ld,"setLogEnable") else None
    ld.init()
    ld.glInit()
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    main=root/"src/dragon_companion/assets/models/Longlong/Longlong.model3.json"
    w,h=640,680
    fbo=QOpenGLFramebufferObject(w,h)
    assert fbo.bind()
    glViewport(0,0,w,h)
    glClearColor(0,0,0,0)
    m=ld.Model()
    m.LoadModelJson(str(main.resolve().as_posix()),True)
    m.Resize(w,h)
    m.SetAutoBlink(False)
    m.SetAutoBreath(False)
    print("loaded",m.HasMocConsistencyFromFile("Longlong.moc3"),m.GetParamCount(),m.GetPartCount(),len(m.GetDrawableIds()),m.GetCanvasSizePixel(),flush=True)
    def draw(params):
        for k,v in params.items():m.SetParamById(k,v)
        m.SaveParameters()
        m.Update(1/60)
        fbo.bind()
        glViewport(0,0,w,h)
        glClear(GL_COLOR_BUFFER_BIT)
        m.Draw()
    import numpy as np
    import json
    from dragon_companion.cubism import LiveModel
    native=LiveModel()
    assert m.HasMocConsistencyFromFile("Longlong.moc3")
    ids=m.GetDrawableIds()
    assert set(ids)==set(native.ids)
    assert set(native.parameters).issubset(m.GetParamIds())
    print(len(ids),m.GetMotionGroups(),m.GetExpressions(),flush=True)
    error=0
    vertex_count=0
    n=0
    from studio import TURN
    angles=sorted(set(TURN) | {(a+b)/2 for a,b in zip(TURN,TURN[1:])})
    for a in angles:
        draw(dict(ParamTurn=a,ParamDepleted=float(a%2),ParamAngleX=12*np.sin(a*.07),ParamAngleY=10*np.cos(a*.05),
                  ParamAngleZ=6*np.cos(a*.08),ParamBodyAngleZ=3*np.sin(.05*a),
                  ParamEyeLOpen=.25+.75*abs(np.sin(a*.1)),ParamMouthOpenY=abs(np.cos(a*.09))))
        values={k:m.GetParamValueById(k) for k in native.parameters}
        native.update(values)
        local=0
        for i,key in enumerate(ids):
            verts=m.GetDrawableVertices(i)
            count=native.sample(key)[3]
            local+=count
            assert count*2==len(verts)
            for idx in range(count):
                u,v,alpha,_=native.sample(key,idx)
                error=max(error,abs(u-verts[idx*2])*640,abs(v-verts[idx*2+1])*640)
                n+=1
        vertex_count=local
    print('max deviation (px)',error,'positions',n, 'count',vertex_count,flush=True)
    assert error < .003
    motions={}
    spec=json.loads(main.read_text(encoding="utf8"))["FileReferences"]
    assert set(m.GetMotionGroups())==set(spec["Motions"])
    assert set(m.GetExpressions())=={item["Name"] for item in spec["Expressions"]}
    for name,record in spec["Motions"].items():
        m.StopAllMotions()
        m.ResetAllParameters()
        m.SaveParameters()
        duration=json.loads((main.parent/record[0]["File"]).read_text())["Meta"]["Duration"]
        m.StartMotion(name,0,3)
        keys=["ParamTurn","ParamDepleted","ParamAngleZ","ParamWingL","ParamArmL","ParamEyeLOpen","ParamBreath"]
        track={key:[] for key in keys}
        for i in range(round(duration*30)+3):
            m.Update(1/30)
            fbo.bind()
            glViewport(0,0,w,h)
            glClear(GL_COLOR_BUFFER_BIT)
            m.Draw()
            for key in keys:
                track[key].append(round(m.GetParamValueById(key),4))
        motions[name]={k[5:]:[min(v),max(v),v[-1]] for k,v in track.items() if max(v)-min(v)>.01}
        print(name,motions[name],flush=True)
        assert motions[name]
        if name in ("Turn","Quota","Reverse"):
            heading=np.unwrap(track["ParamTurn"],period=360.)
            direction=-1 if name=="Reverse" else 1
            assert (max(track["ParamTurn"])>359.7 and min(track["ParamTurn"])<.3)
            assert direction*(heading[-1]-heading[0])>359
            assert np.max(np.abs(np.diff(heading)))<7
        if name=="Quota":
            assert max(track["ParamDepleted"])>.98
    m.StopAllMotions()
    expressions={}
    for expr in spec["Expressions"]:
        m.ResetExpressions()
        m.ResetAllParameters()
        m.SaveParameters()
        m.SetExpression(expr["Name"])
        for _ in range(20):
            m.Update(1/30)
            fbo.bind()
            glClear(GL_COLOR_BUFFER_BIT)
            m.Draw()
        p=json.loads((main.parent/expr["File"]).read_text())["Parameters"]
        expressions[expr["Name"]]={v["Id"]:round(m.GetParamValueById(v["Id"]),3) for v in p}
        print(expr["Name"],expressions[expr["Name"]],flush=True)
        assert max(abs(m.GetParamValueById(v["Id"])-v["Value"]) for v in p)<.03
    report=dict(consistency=True,parameters=len(native.parameters),art_meshes=len(ids),
                vertices=vertex_count,positions_checked=n,max_deviation_px=round(error,6),
                angles=len(angles),motions=motions,expressions=expressions,
                version="Cubism SDK 5-r.5 via live2d-py 1.1.1")
    (root/"build").mkdir(exist_ok=True)
    (root/"build/cubism-check.json").write_text(json.dumps(report,indent=2))
    del m
    ld.dispose()
    fbo.release()
    del fbo
    ctx.doneCurrent()


if __name__ == "__main__":
    main()
