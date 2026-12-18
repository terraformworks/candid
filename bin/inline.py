#!/usr/bin/env python3
"""inline.py <site/index.html> <out.html>: fold a variant's local CSS, JS and fonts into one HTML file.

Used to show a live variant as a Conductor artifact (one file, nothing local) or to hand a reviewer a single file.
Remote URLs (CDN libraries, Google Fonts) are left as they are. Local images and fonts become data: URLs.
With --artifact, it also turns Conductor's theme off and implies --fetch-fonts.
With --fetch-fonts, font stylesheets from other hosts (Fontshare and the like) are downloaded and inlined too,
because a Conductor artifact may load fonts only from Google Fonts.
"""
import base64, mimetypes, os, re, sys, time, urllib.request

src, out = sys.argv[1], sys.argv[2]
FETCH = "--fetch-fonts" in sys.argv or "--artifact" in sys.argv
ARTIFACT = "--artifact" in sys.argv  # Conductor artifact: page keeps its own look (theme off), shown at 16:9
root = os.path.dirname(os.path.abspath(src))
page = open(src, encoding="utf-8").read()
local = lambda u: not re.match(r"^(https?:|data:|//|mailto:|#)", u)
MIME = {".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf", ".otf": "font/otf", ".svg": "image/svg+xml"}

def data_url(path):
    ext = os.path.splitext(path)[1].lower()
    mime = MIME.get(ext) or mimetypes.guess_type(path)[0] or "application/octet-stream"
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()

def fold_urls(css, base):
    def rep(m):
        u = m.group(2)
        p = os.path.normpath(os.path.join(base, u.split("?")[0].split("#")[0]))
        return f"url({data_url(p)})" if local(u) and os.path.exists(p) else m.group(0)
    return re.sub(r"url\((['\"]?)([^'\")]+)\1\)", rep, css)

def css(m):
    href = m.group(1)
    p = os.path.join(root, href)
    if not local(href) or not os.path.exists(p):
        return m.group(0)
    return "<style>\n" + fold_urls(open(p, encoding="utf-8").read(), os.path.dirname(p)) + "\n</style>"

def js(m):
    attrs, srcv = m.group(1) + m.group(3), m.group(2)
    p = os.path.join(root, srcv)
    if not local(srcv) or not os.path.exists(p):
        return m.group(0)
    code = open(p, encoding="utf-8").read().replace("</script", "<\\/script")
    return f"<script{attrs}>\n{code}\n</script>"

def get(u, tries=4):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 Chrome/131"}), timeout=30).read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))

def remote_font_css(m):
    href = m.group(1).replace("&amp;", "&")
    if not FETCH or "fonts.googleapis.com" in href or not re.match(r"^https?:", href) or ".js" in href:
        return m.group(0)
    try:
        css_text = get(href).decode()
    except Exception as ex:
        print("WARN: could not fetch", href, "-", ex, "- left as a link", file=sys.stderr)
        return m.group(0)
    def rep(mm):
        u = mm.group(2)
        u = u if u.startswith("http") else ("https:" + u if u.startswith("//") else u)
        ext = os.path.splitext(u.split("?")[0])[1].lower()
        return f"url(data:{MIME.get(ext, 'font/woff2')};base64,{base64.b64encode(get(u)).decode()})"
    return "<style>/* inlined from " + href + " */\n" + re.sub(r"url\((['\"]?)([^'\")]+)\1\)", rep, css_text) + "</style>"

page = re.sub(r"<link[^>]*href=[\"'](https?://[^\"']+)[\"'][^>]*rel=[\"']stylesheet[\"'][^>]*>", remote_font_css, page)
page = re.sub(r"<link[^>]*rel=[\"']stylesheet[^>]*href=[\"'](https?://[^\"']+)[\"'][^>]*>", remote_font_css, page)
page = re.sub(r"<link[^>]*rel=[\"']stylesheet[\"'][^>]*href=[\"']([^\"']+)[\"'][^>]*>", css, page)
page = re.sub(r"<link[^>]*href=[\"']([^\"']+\.css)[\"'][^>]*rel=[\"']stylesheet[\"'][^>]*>", css, page)
page = re.sub(r"<script([^>]*?)\ssrc=[\"']([^\"']+)[\"']([^>]*)>\s*</script>", js, page)
page = re.sub(r"<style>(.*?)</style>", lambda m: "<style>" + fold_urls(m.group(1), root) + "</style>", page, flags=re.S)
page = re.sub(r"(src=)[\"']([^\"']+\.(?:png|jpe?g|webp|gif|svg))[\"']",
              lambda m: f'{m.group(1)}"{data_url(os.path.join(root, m.group(2)))}"' if local(m.group(2)) and os.path.exists(os.path.join(root, m.group(2))) else m.group(0), page)
if ARTIFACT and "conductor-theme" not in page:
    page = re.sub(r"(<head[^>]*>)", r'\1<meta name="conductor-theme" content="none"><meta name="conductor-embed-aspect" content="16:9">', page, count=1)
left = [u for u in re.findall(r"(?:src|href)=[\"']([^\"']+)[\"']", page) if local(u) and not u.startswith("#")]
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
open(out, "w", encoding="utf-8").write(page)
print(out, round(len(page) / 1e6, 2), "MB", "local refs left:", left[:6])
