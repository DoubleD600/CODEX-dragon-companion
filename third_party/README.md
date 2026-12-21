# Third-party components

- Sign-in uses [PyJWT](https://pypi.org/project/PyJWT/) (MIT), [cryptography](https://pypi.org/project/cryptography/) (Apache 2.0 or BSD 3-Clause), [cffi](https://pypi.org/project/cffi/) (MIT) and [pycparser](https://pypi.org/project/pycparser/) (BSD 3-Clause). Builds include notices and source links for the versions packaged. The ChatGPT logo belongs to OpenAI and appears on its sign-in button.

- macOS builds include the unmodified [certifi public CA bundle](https://github.com/certifi/python-certifi) under [MPL 2.0](https://www.mozilla.org/MPL/2.0/). The matching source archives are available on [PyPI](https://pypi.org/project/certifi/#files). See the [upstream notice](https://github.com/certifi/python-certifi/blob/master/LICENSE).

- PySide6 Essentials / shiboken6 / Qt 6.11.2: LGPL-3.0 / GPL alternatives; source https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v6.11.2 and https://code.qt.io/cgit/qt/qtbase.git/tag/?h=v6.11.2. Additional Qt components/plugins retain their upstream notices. Shared libraries can be replaced in `_internal/PySide6`; the application imposes no restriction on modification or reverse engineering for debugging those libraries.
- psutil 7.2.2: BSD-3-Clause, source https://github.com/giampaolo/psutil/tree/release-7.2.2.
- PyInstaller 6.22.3 bootloader: GPL with distribution exception, source https://github.com/pyinstaller/pyinstaller/tree/v6.22.3.
- Noto Sans SC: SIL OFL 1.1, source https://github.com/google/fonts/tree/main/ofl/notosanssc.
- Python 3 runtime: PSF license, https://www.python.org/psf/license/; runtime license included in distribution.

The Live2D pipeline additionally uses two MIT-licensed components.

- [Purism Core](https://github.com/SakuraMotion/PurismCore/tree/1069334965522df5d0b791e97f01e26b19c45456), Sakura Motion Project, supplies the runtime evaluation of the included model. See `vendor/purism/LICENSE` in source and `PurismCore-LICENSE.txt` in the Windows notices.
- [moc3 builder](https://github.com/realwandering/live2d-autorig-claude/tree/9c21423559cd4dafebf4c4304f1b2dacdd9f7d31), henceketh, supplies the basis of the offline authoring code. This version adapts the builder for the model's deformers, mesh keys, opacity and draw order. See `author/moc3/LICENSE` in source and `Moc3Builder-LICENSE.txt` in the Windows notices.

No proprietary Cubism SDK or reference model is bundled. Character artwork has separate terms in ASSETS.md.
