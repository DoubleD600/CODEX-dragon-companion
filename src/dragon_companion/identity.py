"""Display names stay local. Separate UI nicknames from model and session IDs."""
import unicodedata

DEFAULT_NAME = "龙龙"
MAX_NAME = 12


def nickname(value):
    if not isinstance(value, str):
        raise ValueError("请输入名字")
    value = unicodedata.normalize("NFC", value.strip())
    if not value:
        raise ValueError("名字还空着呢")
    if len(value) > MAX_NAME:
        raise ValueError(f"最多 {MAX_NAME} 个字符")
    categories = [unicodedata.category(c) for c in value]
    if any(c in {"Cc", "Cs", "Zl", "Zp", "Cf"} and ch != "\u200d"
           for ch,c in zip(value,categories)):
        raise ValueError("名字需要写在一行，不能含有控制字符")
    if not any(c[0] in "LNPS" for c in categories):
        raise ValueError("请输入看得见的名字")
    return value


def menu_text(value):
    # Ampersands have special meaning in Qt menus.
    return value.replace("&", "&&")


def ask_name(w):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout)
    if getattr(w,"name_dialog",None) is not None:
        w.name_dialog.raise_()
        w.name_dialog.activateWindow()
        return
    d=QDialog(w)
    d.setWindowTitle("给桌宠取个名字")
    d.setModal(False)
    d.setAttribute(Qt.WA_DeleteOnClose)
    d.setWindowFlag(Qt.WindowStaysOnTopHint)
    d.setFont(w.font(14))
    d.setStyleSheet("""
        QDialog {background:#fcfaff; color:#443954;}
        QLabel {color:#514461;}
        QLineEdit {border:1px solid #d7cbed; border-radius:10px; padding:9px 11px; color:#35274a; background:white;}
        QLineEdit:focus {border-color:#916dc4;}
        QPushButton {border:0; padding:8px 15px; border-radius:11px; color:#64517d; background:#f0eaf9;}
        QPushButton:hover {background:#e7def7;}
        QPushButton#save {background:#7356a8; color:white;}
        QPushButton#save:hover {background:#634892;}
        QPushButton#save:disabled {background:#b3a3ca;}
        QPushButton#reset {background:transparent; color:#72548e; padding-left:0;}
    """)
    layout=QVBoxLayout(d)
    layout.setContentsMargins(22,20,22,18)
    layout.setSpacing(10)
    title=QLabel("以后，你想怎么叫我？")
    title.setFont(w.font(17,True))
    layout.addWidget(title)
    edit=QLineEdit(w.pet_name)
    edit.setObjectName("nickname")
    edit.setClearButtonEnabled(True)
    edit.setMinimumWidth(310)
    layout.addWidget(edit)
    note=QLabel()
    note.setTextFormat(Qt.PlainText)
    note.setFont(w.font(12))
    layout.addWidget(note)
    bar=QHBoxLayout()
    reset=QPushButton("恢复「龙龙」")
    reset.setObjectName("reset")
    reset.setAutoDefault(False)
    cancel=QPushButton("取消")
    cancel.setAutoDefault(False)
    ok=QPushButton("就叫这个")
    ok.setObjectName("save")
    ok.setDefault(True)
    bar.addWidget(reset)
    bar.addStretch()
    bar.addWidget(cancel)
    bar.addWidget(ok)
    layout.addLayout(bar)
    def update(text):
        try:
            name=nickname(text)
        except ValueError as problem:
            note.setText(str(problem))
            ok.setEnabled(False)
            return
        note.setText(f"「{name}」只在这台电脑的桌宠里生效")
        ok.setEnabled(True)
    def submit():
        if ok.isEnabled():
            w.set_pet_name(edit.text())
            d.accept()
    edit.textChanged.connect(update)
    reset.clicked.connect(lambda:edit.setText(DEFAULT_NAME))
    ok.clicked.connect(submit)
    cancel.clicked.connect(d.reject)
    d.finished.connect(lambda *_:setattr(w,"name_dialog",None))
    w.name_dialog=d
    update(edit.text())
    d.adjustSize()
    # The owner is often docked next to the edge of a display.
    rect=d.frameGeometry()
    rect.moveCenter(w.frameGeometry().center())
    screen=w.screen().availableGeometry()
    d.move(max(screen.left(), min(rect.left(),screen.right()-rect.width()-8)),
           max(screen.top(), min(rect.top(),screen.bottom()-rect.height()-36)))
    d.show()
    edit.selectAll()
    edit.setFocus()
    d.activateWindow()
