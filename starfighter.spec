import os
import sys

from echo.version import VERSION

name = "Starfighter Echo"
game = Analysis(["run.py"], datas=[("echo/assets", "echo/assets")], excludes=["PIL", "numpy"])
launcher = EXE(
    PYZ(game.pure),
    game.scripts,
    exclude_binaries=True,
    name=name,
    console=sys.platform.startswith("linux"),
    codesign_identity=os.environ.get("ECHO_MAC_IDENTITY"),
    # PyInstaller converts the PNG to a multi-size ICO using Pillow at build time.
    icon="echo/assets/icon.png" if sys.platform == "win32" else None,
)

if sys.platform == "darwin":
    app = BUNDLE(
        launcher,
        game.binaries,
        game.datas,
        name=name + ".app",
        icon="echo/assets/icon.icns",
        bundle_identifier="com.starfighterecho.game",
        version=VERSION.split("-")[0],
        info_plist={
            "LSApplicationCategoryType": "public.app-category.arcade-games",
            "CFBundleGetInfoString": f"{name} {VERSION}",
        },
    )
else:
    app = COLLECT(launcher, game.binaries, game.datas, name=name)
