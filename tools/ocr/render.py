# يرسم سطرًا عربيًّا مطبوعًا بخط حقيقي وتشويهات ماسح ضوئي، بارتفاع ثابت، ثم يقلبه أفقيًّا فتصير القراءة من اليسار إلى اليمين = الترتيب المنطقي للنص (فلا حاجة لإعادة بناء BiDi لنص عربي صرف).
import os, subprocess, random, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
H = 64
def discover_fonts():
    env = os.environ.get('OCR_FONTS')
    if env: return [p for p in env.split(os.pathsep) if os.path.exists(p)]
    try: out = subprocess.run(['fc-list', ':lang=ar', 'file'], capture_output=True, text=True).stdout
    except Exception: out = ''
    fs = sorted({l.split(':')[0].strip() for l in out.splitlines() if l.strip().lower().endswith(('.ttf:', '.otf:')) or l.split(':')[0].strip().lower().endswith(('.ttf', '.otf'))})
    return [f for f in fs if 'mono' not in f.lower() and 'unifont' not in f.lower() and 'bold' not in f.lower() and 'italic' not in f.lower()]
_cache = {}
def _font(path, size):
    k = (path, size)
    if k not in _cache: _cache[k] = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
    return _cache[k]
def render(text, font_path, rng, aug=True):
    size = rng.randint(30, 60) if aug else 44
    f = _font(font_path, size)
    l, t, r, b = f.getbbox(text, direction='rtl', language='ar')
    pad = rng.randint(4, 14) if aug else 8
    w, h = max(8, int(r) + 2 * pad), max(8, int(b - t) + 2 * pad)
    bg = rng.randint(205, 255) if aug else 255; ink = rng.randint(0, 70) if aug else 0
    im = Image.new('L', (w, h), bg); ImageDraw.Draw(im).text((pad, pad - t), text, font=f, fill=ink, direction='rtl', language='ar')
    if aug:
        if rng.random() < 0.5: im = im.rotate(rng.uniform(-1.2, 1.2), resample=Image.BILINEAR, fillcolor=bg, expand=True)
        if rng.random() < 0.3:   # دقة منخفضة كما في المسح الرديء
            s = rng.uniform(0.35, 0.8); im = im.resize((max(8, int(im.width * s)), max(8, int(im.height * s))), Image.BILINEAR)
        if rng.random() < 0.15: im = im.filter(ImageFilter.MinFilter(3))
        elif rng.random() < 0.15: im = im.filter(ImageFilter.MaxFilter(3))
        if rng.random() < 0.5: im = im.filter(ImageFilter.GaussianBlur(rng.uniform(0.3, 1.3)))
    nw = max(16, int(im.width * H / im.height)); im = im.resize((nw, H), Image.BILINEAR)
    a = np.asarray(im, dtype=np.float32)
    if aug and rng.random() < 0.6: a = a + np.random.default_rng(rng.randint(0, 2 ** 31)).normal(0, rng.uniform(2, 12), a.shape)
    a = np.clip(a, 0, 255).astype(np.uint8)
    nw4 = (a.shape[1] // 4) * 4
    return np.ascontiguousarray(np.fliplr(a[:, :nw4]))
