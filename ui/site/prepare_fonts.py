"""Prepare compact display fonts for a self-contained HTML page."""
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont

root = Path(__file__).resolve().parent
for source, filename in (("Ubuntu","display"),("Mono","code")):
    font=TTFont(root / (source + ".ttf"))
    family=font["name"].getDebugName(1) + " derivative Lab"
    opts = subset.Options()
    opts.name_IDs = ["*"]
    sub = subset.Subsetter(options=opts)
    sub.populate(unicodes=range(32,127))
    sub.subset(font)
    for field in font["name"].names:
        if field.nameID in (1,4,16,21):
            field.string=family.encode(field.getEncoding())
        elif field.nameID in (6,25):
            field.string=family.replace(" ","").encode(field.getEncoding())
        elif field.nameID==3:
            field.string=(family+" 1.0").encode(field.getEncoding())
    font.flavor="woff2"
    font.save(root/(filename+".woff2"))
    print(filename,family)
