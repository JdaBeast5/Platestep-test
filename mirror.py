#!/usr/bin/env python3
"""Build the Platestep test site from a checkout of Training-Log's release-next.

    python3 mirror.py <training-log checkout> <output dir>

Copies the shipped files only, then applies the test labels. Every label edit
must match exactly once; any miss or double match stops the build (exit 1), so
a changed source never publishes a half-labelled site.
"""
import json, re, shutil, sys
from pathlib import Path

TEST_NAME = 'Platestep Test'
BANNER = ('<div id="testSiteBanner" aria-hidden="true" style="position:fixed;top:calc(env(safe-area-inset-top) + 2px);'
          'left:50%;transform:translateX(-50%);z-index:2147483647;background:#d7263d;color:#fff;'
          'font:700 10px/1.7 system-ui,-apple-system,sans-serif;letter-spacing:.14em;padding:0 8px;'
          'border-radius:6px;pointer-events:none">TEST</div>')


# The test copy must never run on the real app's origin (jdabeast5.github.io): until the
# custom domain is set, Pages serves it at jdabeast5.github.io/platestep-test/, where its
# storage would mix with the real app's. This runs before anything else on the page and,
# on any github.io host, stops the page and points to test.platestep.app instead.
ORIGIN_GUARD = ('<script>if(/(^|\\.)github\\.io$/i.test(location.hostname)){'
                'document.write(\'<p style="font:16px/1.5 system-ui,sans-serif;margin:40px 24px">'
                'This test copy of Platestep only runs at <a href="https://test.platestep.app/">test.platestep.app</a>.</p>\');window.stop();'
                'throw new Error("Platestep Test: wrong address");}</script>')


class LabelError(Exception):
    pass


def once(text, old, new, what):
    n = text.count(old)
    if n != 1:
        raise LabelError(f'{what}: expected exactly 1 match of {old!r}, found {n}')
    return text.replace(old, new)


def once_re(text, pattern, repl, what):
    rx = re.compile(pattern, re.M)
    n = len(rx.findall(text))
    if n != 1:
        raise LabelError(f'{what}: expected exactly 1 match of /{pattern}/, found {n}')
    return rx.sub(repl, text, count=1)


def label_index(html):
    html = once(html, "const APP_NAME = 'Platestep';", f"const APP_NAME = '{TEST_NAME}';", 'APP_NAME')
    html = once(html, '<title>Platestep</title>', f'<title>{TEST_NAME}</title>', '<title>')
    html = once(html, '<meta name="apple-mobile-web-app-title" content="Platestep">',
                f'<meta name="apple-mobile-web-app-title" content="{TEST_NAME}">', 'iOS title')
    html = once_re(html, r'^<body>$', '<body>\n' + BANNER, 'TEST banner after <body>')
    html = once_re(html, r'^<head>$', '<head>\n' + ORIGIN_GUARD, 'origin guard after <head>')
    return html


def label_manifest(text):
    m = json.loads(text)
    for key in ('name', 'short_name'):
        if m.get(key) != 'Platestep':
            raise LabelError(f'manifest {key}: expected "Platestep", found {m.get(key)!r}')
        m[key] = TEST_NAME
    return json.dumps(m, indent=2, ensure_ascii=False) + '\n'


def label_svg(svg):
    vb = re.search(r'viewBox="\s*([\d.\-]+)\s+([\d.\-]+)\s+([\d.]+)\s+([\d.]+)\s*"', svg)
    if not vb:
        raise LabelError('icon.svg: no viewBox')
    x, y, w, h = (float(v) for v in vb.groups())
    band_h = h * 0.26
    band = (f'<rect x="{x}" y="{y + h - band_h}" width="{w}" height="{band_h}" fill="#d7263d"/>'
            f'<text x="{x + w / 2}" y="{y + h - band_h * 0.28}" text-anchor="middle" fill="#fff" '
            f'font-family="system-ui,sans-serif" font-weight="800" font-size="{band_h * 0.62}">TEST</text>')
    return once(svg, '</svg>', band + '</svg>', 'icon.svg </svg>')


def label_png(path):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.open(path).convert('RGBA')
    w, h = img.size
    band_h = round(h * 0.26)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, h - band_h, w, h], fill=(215, 38, 61, 255))
    try:
        font = ImageFont.load_default(size=max(8, round(band_h * 0.6)))
    except TypeError:  # Pillow < 10.1
        font = ImageFont.load_default()
    box = draw.textbbox((0, 0), 'TEST', font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    draw.text(((w - tw) / 2 - box[0], h - band_h + (band_h - th) / 2 - box[1]), 'TEST', font=font, fill=(255, 255, 255, 255))
    img.save(path)


def shipped(src):
    files = ['index.html', 'sw.js', 'manifest.json', 'icon.svg']
    files += sorted(p.name for p in src.glob('content-*.js'))
    files += sorted(p.name for p in src.glob('*.png'))
    files += [n for n in ('about.html', 'privacy.html', 'compare.html') if (src / n).exists()]
    return files


def build(src, out):
    src, out = Path(src), Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for name in shipped(src):
        shutil.copy2(src / name, out / name)
    if (src / 'fonts').is_dir():
        shutil.copytree(src / 'fonts', out / 'fonts')
    (out / 'index.html').write_text(label_index((out / 'index.html').read_text(encoding='utf-8')), encoding='utf-8')
    (out / 'manifest.json').write_text(label_manifest((out / 'manifest.json').read_text(encoding='utf-8')), encoding='utf-8')
    (out / 'icon.svg').write_text(label_svg((out / 'icon.svg').read_text(encoding='utf-8')), encoding='utf-8')
    for png in sorted(out.glob('*.png')):
        label_png(png)
    version = re.search(r"const VERSION = '([^']+)'", (out / 'sw.js').read_text(encoding='utf-8'))
    (out / '.nojekyll').write_text('')
    return version.group(1) if version else None


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    try:
        v = build(sys.argv[1], sys.argv[2])
    except LabelError as e:
        print(f'::error::Test labels did not apply, nothing published: {e}')
        sys.exit(1)
    print(f'Built the test site from release-next, VERSION {v}')
