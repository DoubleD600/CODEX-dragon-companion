"""Closed-loop checks of both profiles, masks and shoulder joints. No live data."""
import json
from pathlib import Path

import numpy as np
from PySide6.QtWidgets import QApplication
from dragon_companion.cubism import LiveModel


def sweep(model, depleted, width=384, stress=False):
    previous = None
    changes = []
    silhouette = []
    margins = []
    deltas = []
    areas = []
    pose = dict(ParamDepleted=float(depleted))
    if stress:
        pose.update(ParamAngleZ=7,ParamBodyAngleZ=-3,ParamAngleX=13,ParamAngleY=-11,
                    ParamHairL=-.87,ParamHairR=.74,ParamHairBack=.69,ParamHairTip=.92,
                    ParamWingL=.77,ParamWingR=-.6,ParamTailRoot=-.68,ParamTailTip=.3,
                    ParamArmL=.89,ParamArmR=-.7,ParamElbowL=.7,ParamElbowR=.9,
                    ParamStep=.56,ParamSkirtR=.64,ParamSkirtL=-.52,ParamTassel=.84)
    joint_error = 0.
    for angle in range(361):
        im = model.render(dict(pose,ParamTurn=angle), width)
        for side in "LR":
            arm = model.sample(*model.pins["Arm"+side])
            socket = model.sample(*model.pins["Socket"+side])
            joint_error = max(joint_error, float(np.hypot(arm[0]-socket[0],arm[1]-socket[1]))*640)
        pixels = np.frombuffer(im.constBits(), np.uint8).reshape(im.height(), width, 4).astype(np.int16)
        if angle==0:
            front=pixels.copy()
        elif angle==360:
            assert np.array_equal(front,pixels), "the loop does not close"
        mask = pixels[:, :, 3] >= 128
        y,x = np.where(mask)
        margins.append([x.min(), y.min(), width-1-x.max(), im.height()-1-y.max()])
        areas.append(int(mask.sum()))
        if previous is not None:
            diff = np.abs(pixels-previous)
            changes.append(float(diff.mean()))
            silhouette.append(float(100*np.sum(mask != prev_mask)/mask.sum()))
            deltas.append(float(100*abs(areas[-1]-areas[-2])/areas[-2]))
        previous = pixels
        prev_mask = mask
    def peaks(data):
        return {int(i+1):round(data[i],4) for i in np.argsort(data)[::-1][:6]}
    results = dict(shoulder_error_px=round(joint_error,6), seam_identical=True, frames=len(areas), width=width, margins_px=np.min(margins,axis=0).tolist(),
                   mean_abs_delta=round(float(np.mean(changes)),4), max_abs_delta_by_end_degree=peaks(changes),
                   silhouette_changed_percent=peaks(silhouette), area_change_percent=peaks(deltas))
    assert joint_error < .001, results
    assert min(results["margins_px"]) > 0, results
    assert max(silhouette) < 10 and max(deltas) < 5, results
    return results


if __name__ == "__main__":
    app = QApplication([])
    m = LiveModel()
    report = {name:sweep(m,dry) for name,dry in (("normal",False), ("depleted", True))}
    report["gesture"]=sweep(m,False,stress=True)
    dest = Path(__file__).resolve().parents[1]/"build"
    dest.mkdir(exist_ok=True)
    (dest/"sweep.json").write_text(json.dumps(report,indent=2), encoding="utf8")
    print(report)
