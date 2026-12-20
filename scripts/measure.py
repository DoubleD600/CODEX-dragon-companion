"""Measure a real offscreen pet using empty snapshots. No session access or audio."""
import argparse
import json
import os
from pathlib import Path
import statistics
import time
os.environ["QT_QPA_PLATFORM"]="offscreen"

import psutil
from PySide6.QtCore import QTimer, QEventLoop, QThreadPool
from PySide6.QtWidgets import QApplication

from dragon_companion.config import Settings
from dragon_companion.models import Snapshot
from dragon_companion.ui import PetWindow
from dragon_companion import __version__


class Empty:
    count=0

    def snapshot(self):
        self.count+=1
        return Snapshot()


class Meter(PetWindow):
    def __init__(self, settings):
        self.frames=[]
        super().__init__(settings, Empty(), object())
        self.mind.had_greeting=True
        self.mind.next_idle=float("inf")
        self.mind.level="quiet"
        self.dock=False

    def paintEvent(self, event):
        before=time.perf_counter()
        super().paintEvent(event)
        self.frames.append(1000*(time.perf_counter()-before))


def run(app, window, mode, duration):
    loop=QEventLoop()
    if mode=="hidden":
        window.hide()
    else:
        window.reduced = mode=="reduced"
        window.show_pet()
        window.mind.asleep = window.mind.manual_nap = mode=="sleep"
        window.mind.play("idle" if mode=="reduced" else mode,window.clock(),priority=4,seconds=duration+2,text="")
    app.processEvents()
    def measure():
        count=window.provider.count
        proc=psutil.Process()
        window.frames.clear()
        start=time.perf_counter()
        QTimer.singleShot(round(duration*1000),loop.quit)
        loop.exec()
        elapsed=time.perf_counter()-start
        memory=proc.memory_info()
        frames=window.frames
        return dict(duration=round(elapsed,2),fps=round(len(frames)/elapsed,2),frames=len(frames),
                    paint_ms_median=round(statistics.median(frames),3) if frames else 0,
                    paint_ms_p95=round(sorted(frames)[int(.95*len(frames))],3) if frames else 0,
                    # Windows tick accounting can miss short UI-thread bursts.
                    paint_ms_per_second=round(sum(frames)/elapsed,2),
                    working_set_mib=round(memory.rss/1048576,2),
                    private_mib=round(memory.private/1048576,2) if hasattr(memory,"private") else None,
                    snapshots=window.provider.count-count)
    # Discard startup, first decode, the first paint, and any pending snapshot.
    QTimer.singleShot(440,loop.quit)
    loop.exec()
    return measure()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--scale",type=float,default=1.)
    parser.add_argument("--seconds",type=float,default=6.)
    parser.add_argument("--skin",choices=["live2d","longlong"],default="live2d")
    parser.add_argument("--output",type=Path,default=Path("build/measure.json"))
    args=parser.parse_args()
    app=QApplication([])
    app.setQuitOnLastWindowClosed(False)
    pet=Meter(Settings(provider="json",scale=args.scale,skin=args.skin))
    if pet.rig.fallback:
        raise RuntimeError("Compile the renderer first")
    report=dict(version=__version__,skin=pet.rig.skin,scale=pet.zoom,dpr=pet.devicePixelRatioF(),
                logical_cpus=psutil.cpu_count(),qt="offscreen",source="empty snapshots",modes={})
    for mode in ("idle","turn","read","sleep","reduced","hidden"):
        result=run(app,pet,mode,5.0 if mode=="turn" else args.seconds)
        report["modes"][mode]=result
        print(mode,result,flush=True)
    assert not report["modes"]["hidden"]["frames"] and not report["modes"]["hidden"]["snapshots"]
    pet.quitting=True
    pet.close()
    QThreadPool.globalInstance().waitForDone()
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(report,indent=2),encoding="utf8")


if __name__=="__main__":
    main()
