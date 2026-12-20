"""Compile all articulated pieces to one Cubism model. Both faces share the body."""
from PySide6.QtWidgets import QApplication
from studio import Studio
from portrait import portrait
from hair import hair
from regalia import regalia
from costume import costume
from clips import add_clips


def make(*_):
    s=Studio()
    for build in (portrait,hair,regalia,costume):
        build(s)
    s.clips=add_clips
    s.build()


if __name__=="__main__":
    app=QApplication([])
    make()
