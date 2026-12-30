"""Collect license notices from the actual build environment."""
import sys
from pathlib import Path
from shutil import copyfile

out=Path(sys.argv[1])/"licenses"
out.mkdir()
copyfile(Path(sys.base_prefix)/"LICENSE.txt", out/"Python.txt")
for pkg in ("react","react-dom","tailwindcss"):
    copyfile(Path("node_modules")/pkg/"LICENSE",out/(pkg+".txt"))
for pkgdir in Path(sys.prefix,"Lib","site-packages").glob("*.dist-info"):
    for src in pkgdir.rglob("*"):
        if src.is_file() and src.name.lower().startswith(("license","copying","notice")):
            dst=out/src.relative_to(pkgdir.parent)
            dst.parent.mkdir(exist_ok=True,parents=True)
            copyfile(src,dst)
