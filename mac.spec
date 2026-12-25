# Ship the application bundle directly, with the interpreter and SDL libraries inside.
game = Analysis(["run.py"], datas=[("echo/assets", "echo/assets")], excludes=["PIL", "numpy"])
launcher = EXE(PYZ(game.pure), game.scripts, exclude_binaries=True,
               name="Starfighter Echo", console=False)
app = BUNDLE(launcher, game.binaries, game.datas,
             name="Starfighter Echo.app", icon="echo/assets/icon.icns",
             bundle_identifier="com.starfighterecho.game", version="1.0.0",
             info_plist={"LSApplicationCategoryType": "public.app-category.arcade-games"})
