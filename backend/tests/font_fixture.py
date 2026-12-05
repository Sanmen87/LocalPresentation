"""An original minimal outline font for tests; no proprietary font redistribution."""
from io import BytesIO
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen


def font_bytes(fs_type=0, flavor=None):
    builder = FontBuilder(1000, isTTF=True)
    codes = list(range(32, 127)) + list(range(1024, 1104))
    names = [".notdef"] + [f"uni{code:04X}" for code in codes]
    builder.setupGlyphOrder(names)
    builder.setupCharacterMap({code: f"uni{code:04X}" for code in codes})
    glyphs = {}
    for name in names:
        pen = TTGlyphPen(None)
        if name != "uni0020":
            pen.moveTo((80, 0)); pen.lineTo((520, 0)); pen.lineTo((300, 700)); pen.closePath()
        glyphs[name] = pen.glyph()
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics({name: (600, 0) for name in names})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({"familyName": "Studio Fixture", "styleName": "Regular", "uniqueFontIdentifier": "StudioFixture-Regular", "fullName": "Studio Fixture Regular", "psName": "StudioFixture-Regular", "version": "Version 1.0"})
    builder.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200, fsType=fs_type)
    builder.setupPost()
    builder.setupMaxp()
    builder.font.flavor = flavor
    output = BytesIO(); builder.font.save(output)
    return output.getvalue()
