import html
import os
import re
import tempfile

from config import get_app_dir


# === YANDEX MUSIC (HTML IFRAME) ===
def to_yandex_iframe_url(raw):
    """Extract src from <iframe> or convert music.yandex.* link to an iframe URL."""
    if not raw:
        return None
    text = raw.strip()
    m_src = re.search(r'src\s*=\s*["\']([^"\']+)["\']', text, flags=re.IGNORECASE)
    if m_src:
        text = html.unescape(m_src.group(1)).strip()

    if re.match(r"^https?://music\.yandex\.(ru|by|kz|com)/iframe/", text, re.IGNORECASE):
        return text

    m = re.search(
        r"music\.yandex\.(ru|by|kz|com)/users/([^/?#]+)/playlists/(\d+)", text, re.IGNORECASE
    )
    if m:
        return f"https://music.yandex.{m.group(1)}/iframe/#playlist/{m.group(2)}/{m.group(3)}"

    m = re.search(
        r"music\.yandex\.(ru|by|kz|com)/album/(\d+)/track/(\d+)", text, re.IGNORECASE
    )
    if m:
        return f"https://music.yandex.{m.group(1)}/iframe/#track/{m.group(3)}/{m.group(2)}"

    m = re.search(r"music\.yandex\.(ru|by|kz|com)/album/(\d+)", text, re.IGNORECASE)
    if m:
        return f"https://music.yandex.{m.group(1)}/iframe/#album/{m.group(2)}"

    return None


def load_saved_ym_url():
    cfg = os.path.join(get_app_dir(), "yandex_music_url.txt")
    if os.path.exists(cfg):
        try:
            with open(cfg, "r", encoding="utf-8") as f:
                parsed = to_yandex_iframe_url(f.read())
            if parsed:
                return parsed
        except OSError:
            pass
    return ""


def save_ym_url(url):
    cfg = os.path.join(get_app_dir(), "yandex_music_url.txt")
    try:
        with open(cfg, "w", encoding="utf-8") as f:
            f.write(url)
    except OSError:
        pass


def write_yandex_iframe_html(embed_url):
    safe_src = html.escape(embed_url, quote=True) if embed_url else ""
    iframe_block = (
        f'<iframe id="ym-frame" src="{safe_src}" allow="autoplay; encrypted-media"></iframe>'
        if safe_src
        else '<iframe id="ym-frame" src="about:blank" allow="autoplay; encrypted-media"></iframe>'
    )
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Yandex Music iframe — New Year Parkour</title>
<style>
  body {{
    margin: 0; min-height: 100vh;
    background: radial-gradient(circle at top, #1b2848, #070d1d 70%);
    color: #f8fafc; font-family: Arial, sans-serif;
    display: flex; align-items: center; justify-content: center;
    padding: 20px; box-sizing: border-box;
  }}
  .card {{
    width: 100%; max-width: 700px; background: #0d1b36;
    border: 2px solid #ffd166; border-radius: 16px; padding: 22px;
    box-shadow: 0 18px 45px rgba(0, 0, 0, 0.55);
  }}
  h1 {{ margin: 0 0 8px; font-size: 21px; color: #ffd166; text-align: center; }}
  .hint {{ margin: 0 0 14px; font-size: 13px; color: #cbd5e1; line-height: 1.45; text-align: center; }}
  .row {{ display: flex; gap: 8px; margin-bottom: 10px; flex-wrap: wrap; }}
  input {{
    flex: 1; min-width: 240px; padding: 10px 12px; border-radius: 8px;
    border: 1px solid #475569; background: #091326; color: #fff; font-size: 13px;
  }}
  button {{
    padding: 10px 16px; border: none; border-radius: 8px; cursor: pointer;
    font-weight: bold; font-size: 13px; background: #ffd166; color: #1e1b0a;
  }}
  .err {{ color: #fca5a5; font-size: 12px; min-height: 16px; margin-bottom: 8px; text-align: center; }}
  iframe {{ width: 100%; height: 420px; border: 0; border-radius: 12px; background: #091326; }}
</style>
</head>
<body>
  <div class="card">
    <h1>Yandex Music (iframe) — New Year Parkour</h1>
    <p class="hint">
      In Yandex Music, click <b>Share → HTML code</b> and paste the
      <b>&lt;iframe ...&gt;</b> tag or a link like <code>music.yandex.ru/users/.../playlists/...</code>
      or <code>/album/.../track/...</code>. Press Play and return to the game (F11).
    </p>
    <div class="row">
      <input id="ym-in" type="text" placeholder="Paste <iframe> code or music.yandex.ru link..." />
      <button onclick="loadYm()">Load</button>
    </div>
    <div id="err" class="err"></div>
    {iframe_block}
  </div>
<script>
  function parseYm(raw) {{
    if (!raw) return null;
    let t = raw.trim();
    const ms = t.match(/src\\s*=\\s*["']([^"']+)["']/i);
    if (ms) t = ms[1].trim();
    if (/^https?:\\/\\/music\\.yandex\\.(ru|by|kz|com)\\/iframe\\//i.test(t)) return t;
    let m = t.match(/music\\.yandex\\.(ru|by|kz|com)\\/users\\/([^/?#]+)\\/playlists\\/(\\d+)/i);
    if (m) return "https://music.yandex." + m[1] + "/iframe/#playlist/" + m[2] + "/" + m[3];
    m = t.match(/music\\.yandex\\.(ru|by|kz|com)\\/album\\/(\\d+)\\/track\\/(\\d+)/i);
    if (m) return "https://music.yandex." + m[1] + "/iframe/#track/" + m[3] + "/" + m[2];
    m = t.match(/music\\.yandex\\.(ru|by|kz|com)\\/album\\/(\\d+)/i);
    if (m) return "https://music.yandex." + m[1] + "/iframe/#album/" + m[2];
    return null;
  }}
  function loadYm() {{
    const url = parseYm(document.getElementById("ym-in").value);
    const err = document.getElementById("err");
    if (!url) {{
      err.textContent = "Could not recognize link. Paste the <iframe> HTML code from the Share menu.";
      return;
    }}
    err.textContent = "";
    document.getElementById("ym-frame").src = url;
  }}
</script>
</body>
</html>
"""
    for folder in (get_app_dir(), tempfile.gettempdir()):
        try:
            path = os.path.join(folder, "yandex_music_player.html")
            with open(path, "w", encoding="utf-8") as f:
                f.write(page)
            return path
        except OSError:
            continue
    return None
