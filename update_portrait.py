"""Redraws the left panel of dark.svg and light.svg from the GitHub profile photo.
No photo, or GitHub's default block pattern: the SA letters are shown."""
import io, os, random, re, sys
from xml.sax.saxutils import escape
from urllib.request import Request, urlopen
from PIL import Image, ImageOps, ImageFilter

USER = os.environ.get("GH_USER", "shobankn")
SA_ROWS = ['·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   · ', '                                                              ', '                                                              ', '·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   · ', '                                                              ', '                                                              ', '·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   · ', '           +##@@@%@@@#*+                 ###+*#+#             ', '         #@#@@@@%#@@%@@@%#              +@@@##%##+            ', '·   ·   *@@@@%#%#%@@#@%@##: ·   ·   ·   @%%%##@@%*  ·   ·   · ', '       +@@%#%#%@#%@@#@@%@@+            +#@@##%@#%#            ', '      +#@@@@@@:     :++@%%:            ##%%@@######           ', '·   · *#@@@@#   ·   ·   :@+ ·   ·   ·  @@@@@*@@@#@% ·   ·   · ', '      %%#@@#*                         +#%@@@++#@@@%:          ', '      @%@%%@*                         #%@@@# :@#%@@*          ', '·   · #%@%#%%:  ·   ·   ·   ·   ·   · @@@#@%· @#@#%@·   ·   · ', '      +@#@#@#%@++                    +#@@@@#  ##@#%@:         ', '       @@@@#@@@%@%+:                 +%%#@@+  +#@@@##         ', '·   ·  :@@@#@@%#@@@@%#: ·   ·   ·   ·#@@#%@ ·  %##@%@   ·   · ', '         *@#@##%@@#@@%@@+           #%@#@@*    *@@@##+        ', '           *@%%@%@%##@#%%+          @@@@@%+    :@%@#%*        ', '·   ·   ·   ·:++#%@%@@#@%@+ ·   ·  :%@@@%@  ·   #@%#%@  ·   · ', '                 :+@@@%@@@%+       +@%#@%%#*###+@#@#@#+       ', '                    +#%@@%@@       #%@@@@%#@@@#%@%@#@@%       ', '·   ·   ·   ·   ·   ·#@%%%%@·   · :%@%@@%#@#%@@@@%@@#@#:·   · ', '                     *%@@@#%+     #%@@#@@@@@@@%@##@@@#%#      ', '      +              #@@#%@%      @@@####++::::+++%@@#@#      ', '·   · %@+:  ·   ·   +%%###@@·   ·+@#@%#@·   ·   ·+%#@@@@:   · ', '      %%@%@++:    +*#@@@###*     +@#%#%#          %@%%#@#     ', '      @%%%@##@%#%@%@@%@@%#%      @%#@#@:          ###@%#@     ', '·   · @@##%%%%%#@%##@@@@@#: ·   +%##@@@ ·   ·   · :@%@%@%+  · ', '      :@###@#%%@#%%@@@%@*       ###%@@@            ###@@#+    ', '         +*#@@@@@#@@@#:         +#++*#+            ++###*+    ', '·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   · ', '                                                              ', '                                                              ', '·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   · ', '                                                              ', '                                                              ', '·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   ·   · ']

def is_default(img):
    # GitHub's default avatar: two flat colours on a light grey background
    small = img.convert("RGB").resize((84, 84), Image.NEAREST)
    colours = sorted(small.getcolors(84 * 84), reverse=True)
    main = [c for n, c in colours[:2]]
    share = sum(n for n, c in colours[:2]) / (84 * 84)
    return share > 0.97 and any(all(abs(v - 240) < 4 for v in c) for c in main)

def cut_out(img):
    """Remove the photo's background, if the remover is installed."""
    try:
        from rembg import remove, new_session
        return remove(img, session=new_session("u2net_human_seg"))
    except Exception as err:
        print("Background kept:", err)
        return img

def photo_rows(img, dark, cols=92, rows=55):
    img = ImageOps.fit(img, (460, 436), centering=(0.5, 0.35))
    alpha = img.getchannel("A")
    grey = ImageOps.autocontrast(img.convert("L"), cutoff=1, mask=alpha.point(lambda a: 255 if a > 128 else 0))
    grey = grey.filter(ImageFilter.UnsharpMask(radius=3, percent=140))
    grey = grey.resize((cols, rows), Image.LANCZOS)
    alpha = alpha.resize((cols, rows), Image.LANCZOS)
    ramp = ".:-=+*#%@"
    out = []
    for y in range(rows):
        line = ""
        for x in range(cols):
            if alpha.getpixel((x, y)) < 110:
                line += "\u00b7" if x % 6 == 0 and y % 5 == 0 else " "
                continue
            v = grey.getpixel((x, y)) / 255
            if not dark:
                v = 1 - v  # on white, dark areas need the dense characters
            line += ramp[min(int(v * len(ramp)), len(ramp) - 1)]
        out.append(line)
    return out

def block(rows, size, step):
    out = ['<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 0" dur="7s" repeatCount="indefinite"/>']
    for i, row in enumerate(rows):
        if not row.strip():
            continue
        delay = 0.2 + i * 1.4 / len(rows)
        total = delay + 0.25
        out.append(
            f'<text xml:space="preserve" x="60" y="{116 + i * step:.1f}" font-size="{size}" font-weight="700" fill="url(#acc)" '
            f'textLength="372" lengthAdjust="spacingAndGlyphs" style="white-space:pre">{escape(row)}'
            f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;{delay / total:.3f};1" dur="{total:.2f}s" fill="freeze"/></text>')
    out.append("</g>")
    return "\n".join(out)

def main():
    if len(sys.argv) > 1:
        img = Image.open(sys.argv[1])
    else:
        req = Request(f"https://github.com/{USER}.png?size=460", headers={"User-Agent": "portrait"})
        img = Image.open(io.BytesIO(urlopen(req, timeout=30).read()))  # a failed download stops the run
    img = img.convert("RGBA")
    default = is_default(img)
    if not default:
        img = cut_out(img)
    for name, dark in (("dark.svg", True), ("light.svg", False)):
        random.seed(7)
        art = block(SA_ROWS, 9, 8.8) if default else block(photo_rows(img, dark), 6.6, 6.4)
        with open(name, encoding="utf-8") as f:
            svg = f.read()
        svg, found = re.subn(r"<!--ART-->.*?<!--/ART-->", lambda m: "<!--ART-->" + art + "<!--/ART-->", svg, flags=re.S)
        if not found:
            sys.exit(f"ART markers missing in {name}")
        svg = re.sub(r">(sa|me)\.ascii<", ">sa.ascii<" if default else ">me.ascii<", svg)
        with open(name, "w", encoding="utf-8") as f:
            f.write(svg)
    print("SA letters" if default else "Photo portrait", "written")

if __name__ == "__main__":
    main()
