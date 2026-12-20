"""Check every whole degree on each side of the profile. No desktop screenshots."""
import json
from pathlib import Path

import numpy as np
from PySide6.QtWidgets import QApplication
from dragon_companion.cubism import LiveModel


def sweep(model, depleted, width=384):
    previous = None
    changes = []
    silhouette = []
    margins = []
    deltas = []
    areas = []
    for angle in range(181):
        im = model.render(dict(ParamTurn=angle, ParamDepleted=float(depleted)), width)
        pixels = np.frombuffer(im.constBits(), np.uint8).reshape(im.height(), width, 4).astype(np.int16)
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
    results = dict(frames=len(areas), width=width, margins_px=np.min(margins,axis=0).tolist(),
                   mean_abs_delta=round(float(np.mean(changes)),4), max_abs_delta_by_end_degree=peaks(changes),
                   silhouette_changed_percent=peaks(silhouette), area_change_percent=peaks(deltas))
    assert min(results["margins_px"]) > 0
    assert max(silhouette) < 10 and max(deltas) < 5, results
    return results


if __name__ == "__main__":
    app = QApplication([])
    m = LiveModel()
    report = {name:sweep(m,dry) for name,dry in (("normal",False), ("depleted", True))}
    dest = Path(__file__).resolve().parents[1]/"build"
    dest.mkdir(exist_ok=True)
    (dest/"sweep.json").write_text(json.dumps(report,indent=2), encoding="utf8")
    print(report)
