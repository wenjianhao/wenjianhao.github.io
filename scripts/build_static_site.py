#!/usr/bin/env python3
import hashlib
import json
import os
import re
import shutil
from datetime import datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / 'content'
STATIC = ROOT / 'static'
ASSET_VERSION = "20261111b"
SITE_CSS_VERSION = hashlib.sha256((ROOT / 'css/site.css').read_bytes()).hexdigest()[:12]
MEDIA_PREVIEWS_VERSION = hashlib.sha256((ROOT / 'js/media-previews.js').read_bytes()).hexdigest()[:12]
HOME_MEDIA_VERSION = hashlib.sha256((ROOT / 'js/home-media.js').read_bytes()).hexdigest()[:12]

SITE = {
    'title': 'Wenjian Hao',
    'tagline': ('Ph.D. candidate', 'Purdue, AAE'),
    'url': 'https://' + (STATIC / 'CNAME').read_text().strip(),
    'intro_text': 'I am a Ph.D. candidate in the School of Aeronautics and Astronautics at Purdue University, advised by Dr. Shaoshuai Mou.',
    'bio': (
        'My research lies at the intersection of machine learning, control theory, and robotics. '
        'I develop learning-based control methods that help robots acquire new skills from limited data '
        'and adapt safely to changing conditions.'
    ),
    'portrait': '/wenjian-hao.jpg',
    'email': 'mailto:haowjz@gmail.com',
    'scholar': 'https://scholar.google.com/citations?user=SQ2BSVsAAAAJ&hl=en',
    'github': 'https://github.com/wenjianhao',
    'company': 'https://robot-mind.com/',
    'nav': [
        ('Research', '/#papers'),
        ('Projects', '/#projects'),
        ('Blog', '/#blog'),
        ('News', '/#news'),
    ],
    'clustrmaps_src': '//clustrmaps.com/map_v2.js?d=D0erRdicXADlNnq7N3E5I-snIw2dC5zoUHb403BYXuk&cl=ffffff&w=a',
    'giscus_repo': 'wenjianhao/wenjianhao.github.io',
    'giscus_repo_id': 'R_kgDORhxH1w',
    'giscus_category': 'General',
    'giscus_category_id': 'DIC_kwDORhxH184C-xzQ',
    'giscus_mapping': 'pathname',
    'giscus_lang': 'en',
    'giscus_theme_light': 'noborder_light',
    'giscus_theme_dark': 'noborder_dark',
}

PAPER_GROUPS = [
    'Learning-Based Control for Robotics',
    'Dynamics Learning for Complex Systems',
    'Distributed Learning and Multi-Agent Systems',
]
PROJECT_GROUPS = [
    'Personal Projects',
    'Funded Projects',
]

MATHJAX = """
<script>
window.MathJax = {
  tex: {
    inlineMath: [['$', '$'], ['\\(', '\\)']],
    displayMath: [['$$', '$$'], ['\\[', '\\]']],
    tags: 'all'
  },
  svg: { fontCache: 'global' }
};
</script>
<script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg.js"></script>
""".strip()

THEME_SCRIPT = """
<script>
(function() {
  const saved = localStorage.getItem('theme');
  const media = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
  const prefersDark = media && media.matches;
  const theme = saved || (prefersDark ? 'dark' : 'light');
  document.documentElement.setAttribute('data-theme', theme);
})();
</script>
<script>
document.addEventListener('DOMContentLoaded', function() {
  const button = document.querySelector('[data-theme-toggle]');
  const media = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
  const syncGiscusTheme = () => {
    const frame = document.querySelector('iframe.giscus-frame');
    if (!frame) return;
    const dark = document.documentElement.getAttribute('data-theme') === 'dark';
    frame.contentWindow.postMessage(
      { giscus: { setConfig: { theme: dark ? 'noborder_dark' : 'noborder_light' } } },
      'https://giscus.app'
    );
  };
  const syncWithSystem = () => {
    if (!media || localStorage.getItem('theme')) return;
    document.documentElement.setAttribute('data-theme', media.matches ? 'dark' : 'light');
    if (button) applyLabel();
    syncGiscusTheme();
  };
  const applyLabel = () => {
    if (!button) return;
    const dark = document.documentElement.getAttribute('data-theme') === 'dark';
    button.setAttribute('aria-label', dark ? 'Switch to light mode' : 'Switch to dark mode');
    button.innerHTML = dark
      ? '<i class="bi bi-sun" aria-hidden="true"></i>'
      : '<i class="bi bi-moon" aria-hidden="true"></i>';
  };
  syncWithSystem();
  applyLabel();
  if (button) {
    button.addEventListener('click', function() {
      const dark = document.documentElement.getAttribute('data-theme') === 'dark';
      const next = dark ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      localStorage.setItem('theme', next);
      applyLabel();
      syncGiscusTheme();
    });
  }
  if (media) {
    if (typeof media.addEventListener === 'function') {
      media.addEventListener('change', syncWithSystem);
    } else if (typeof media.addListener === 'function') {
      media.addListener(syncWithSystem);
    }
  }
  setTimeout(syncGiscusTheme, 250);
});
</script>
""".strip()

def read_file(path):
    return path.read_text(encoding='utf-8')


def write_file(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def slugify(value):
    value = value.strip().lower()
    value = re.sub(r'[^a-z0-9]+', '-', value)
    return value.strip('-')


def parse_date(value):
    value = value.strip().strip('"')
    for fmt in ('%Y-%m-%d', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%dT%H:%M:%S'):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            pass
    return datetime(1970, 1, 1)


def format_date(dt):
    return dt.strftime('%B %Y')


def format_year(dt):
    return dt.strftime('%Y')


def parse_front_matter(raw):
    if not raw.startswith('---\n'):
        return {}, raw
    parts = raw.split('\n---\n', 1)
    if len(parts) != 2:
        return {}, raw
    fm_raw = parts[0].split('\n', 1)[1]
    body = parts[1]
    data = {}
    for line in fm_raw.splitlines():
        if not line.strip() or line.strip().startswith('#'):
            continue
        if ':' not in line:
            continue
        key, val = line.split(':', 1)
        key = key.strip()
        val = val.strip()
        if val.startswith('"') and val.endswith('"'):
            val = val[1:-1]
        elif val.startswith("'") and val.endswith("'"):
            val = val[1:-1]
        elif val in ('true', 'false'):
            val = val == 'true'
        data[key] = val
    return data, body.lstrip('\n')


def inline_markdown(text):
    math_spans = []

    def stash_math(match):
        math_spans.append(match.group(0))
        return f"__MATH_{len(math_spans) - 1}__"

    text = re.sub(r'\$[^$]+\$', stash_math, text)
    text = escape(text)
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\*([^*]+)\*', r'<em>\1</em>', text)
    for idx, span in enumerate(math_spans):
        text = text.replace(f"__MATH_{idx}__", span)
    return text


def display_title(title):
    title = title.strip()
    if not title:
        return title
    text = title[0].upper() + title[1:].lower()
    text = re.sub(r'\bkoopman\b', 'Koopman', text, flags=re.IGNORECASE)
    return text


def emphasize_author_names(author_text):
    text = escape(author_text)
    patterns = [
        r'\bW Hao\b',
        r'\bWenjian Hao\b',
        r'\bHao,\s*Wenjian\b',
    ]
    for pattern in patterns:
        text = re.sub(pattern, lambda m: f'<strong>{m.group(0)}</strong>', text)
    return text


def youtube_embed(video_id):
    return (
        '<div class="video-wrap">'
        f'<iframe src="https://www.youtube.com/embed/{video_id}" title="YouTube video" '
        'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" '
        'allowfullscreen loading="lazy"></iframe></div>'
    )


def render_markdown(body):
    body = body.replace('<!--more-->', '')
    lines = body.splitlines()
    out = []
    paragraph = []
    in_ul = False
    in_ol = False
    in_code = False
    code_lang = ''
    code_lines = []
    in_math_block = False
    math_end = ''
    math_lines = []

    def flush_paragraph():
        nonlocal paragraph
        if paragraph:
            text = ' '.join(x.strip() for x in paragraph).strip()
            if text:
                out.append(f'<p>{inline_markdown(text)}</p>')
            paragraph = []

    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            out.append('</ul>')
            in_ul = False
        if in_ol:
            out.append('</ol>')
            in_ol = False

    def flush_math_block():
        nonlocal in_math_block, math_end, math_lines
        if math_lines:
            out.append('\n'.join(math_lines))
        in_math_block = False
        math_end = ''
        math_lines = []

    for raw in lines:
        line = raw.rstrip('\n')
        stripped = line.strip()

        if in_code:
            if stripped.startswith('```'):
                code = escape('\n'.join(code_lines))
                klass = f' class="language-{code_lang}"' if code_lang else ''
                out.append(f'<pre><code{klass}>{code}</code></pre>')
                in_code = False
                code_lang = ''
                code_lines = []
            else:
                code_lines.append(line)
            continue

        if in_math_block:
            math_lines.append(line)
            if stripped == math_end or stripped.startswith(math_end):
                flush_math_block()
            continue

        if stripped.startswith('```'):
            flush_paragraph()
            close_lists()
            in_code = True
            code_lang = stripped[3:].strip()
            code_lines = []
            continue

        if stripped == '$$':
            flush_paragraph()
            close_lists()
            in_math_block = True
            math_end = '$$'
            math_lines = [line]
            continue

        if stripped.startswith(r'\begin{equation'):
            flush_paragraph()
            close_lists()
            in_math_block = True
            math_end = r'\end{equation}'
            math_lines = [line]
            continue

        if stripped.startswith(r'\begin{align'):
            flush_paragraph()
            close_lists()
            in_math_block = True
            math_end = r'\end{align}'
            math_lines = [line]
            continue

        if not stripped:
            flush_paragraph()
            close_lists()
            continue

        if stripped == '---':
            flush_paragraph()
            close_lists()
            out.append('<hr>')
            continue

        yt = re.match(r'\{\{<\s*youtube\s+([A-Za-z0-9_-]+)\s*>\}\}', stripped)
        if yt:
            flush_paragraph()
            close_lists()
            out.append(youtube_embed(yt.group(1)))
            continue

        if stripped.startswith('<'):
            flush_paragraph()
            close_lists()
            out.append(line)
            continue

        m = re.match(r'^(#{1,6})\s+(.*)$', stripped)
        if m:
            flush_paragraph()
            close_lists()
            level = len(m.group(1))
            text = inline_markdown(m.group(2).strip())
            anchor = slugify(re.sub(r'<[^>]+>', '', m.group(2)))
            out.append(f'<h{level} id="{anchor}">{text}</h{level}>')
            continue

        m = re.match(r'^\d+\.\s+(.*)$', stripped)
        if m:
            flush_paragraph()
            if in_ul:
                out.append('</ul>')
                in_ul = False
            if not in_ol:
                out.append('<ol>')
                in_ol = True
            out.append(f'<li>{inline_markdown(m.group(1).strip())}</li>')
            continue

        if stripped.startswith('- '):
            flush_paragraph()
            if in_ol:
                out.append('</ol>')
                in_ol = False
            if not in_ul:
                out.append('<ul>')
                in_ul = True
            out.append(f'<li>{inline_markdown(stripped[2:].strip())}</li>')
            continue

        paragraph.append(line)

    flush_paragraph()
    close_lists()
    return '\n'.join(out)


def excerpt_from_body(body):
    body = re.sub(r'---', ' ', body)
    body = re.sub(r'<[^>]+>', ' ', body)
    body = re.sub(r'\{\{<[^>]+>\}\}', ' ', body)
    body = re.sub(r'`[^`]+`', ' ', body)
    body = re.sub(r'\$[^$]+\$', ' ', body)
    text = ' '.join(body.split())
    return text[:220].rsplit(' ', 1)[0] + '...' if len(text) > 220 else text


def tighten_summary(text, max_chars=112):
    text = ' '.join(str(text).split())
    if len(text) <= max_chars:
        return text
    trimmed = text[:max_chars].rsplit(' ', 1)[0].rstrip(' ,;:')
    return trimmed + '...'


def extract_resource_links(body):
    pdf_url = ''
    code_url = ''
    for label, url in re.findall(r'-\s+\[([^\]]+)\]\(([^)]+)\)', body):
        norm = label.strip().lower()
        if not pdf_url and norm == 'paper':
            pdf_url = url
        if not code_url and ('code' in norm):
            code_url = url
    return pdf_url, code_url


def load_entries(section):
    entries = []
    for path in sorted((CONTENT / section).glob('*.md')):
        if path.name == '_index.md' or path.name.startswith('.'):
            continue
        raw = read_file(path)
        front, body = parse_front_matter(raw)
        rendered = render_markdown(body)
        pdf_url, code_url = extract_resource_links(body)
        dt = parse_date(str(front.get('date', '1970-01-01')))
        slug = slugify(path.stem)
        if section == 'blog' and path.stem:
            slug = slugify(path.stem)
        use_abstract = front.get('summary_from_abstract', False)
        if use_abstract:
            abstract = re.search(r'^##### Abstract\s*\n(.+?)(?=\n---|\n#|\Z)', body, re.M | re.S)
            if not abstract:
                raise ValueError(f'Missing Abstract section: {path}')
            summary = ' '.join(abstract[1].split())
        else:
            summary = front.get('summary') or excerpt_from_body(body)
        entries.append({
            'title': front.get('title', path.stem),
            'date': dt,
            'date_label': format_date(dt),
            'year': format_year(dt),
            'author': front.get('author', ''),
            'summary': summary,
            'home_summary': front.get('home_summary') or (summary if use_abstract else tighten_summary(summary)),
            'full_summary': use_abstract,
            'body_html': rendered,
            'slug': slug,
            'section': section,
            'group': front.get('paper_group') or front.get('project_group') or '',
            'venue': front.get('venue', ''),
            'math': bool(front.get('math')),
            'pdf_url': pdf_url,
            'additional_demo_url': front.get('additional_demo_url', ''),
            'code_url': front.get('code_url', code_url),
            'media': front.get('media', ''),
            'share_image': front.get('share_image'),
            'media_natural': front.get('media_natural', False),
            'home_media': front.get('home_media', ''),
            'home_media_alt': front.get('home_media_alt', ''),
            'home_media_poster': front.get('home_media_poster', ''),
            'media_poster': front.get('media_poster', ''),
            'media_hlg': front.get('media_hlg', ''),
            'media_alt': front.get('media_alt', front.get('title', path.stem)),
            'media_fit': front.get('media_fit', 'contain'),
            'media_box_width': front.get('media_box_width', '220'),
            'media_width': front.get('media_width', '220'),
            'media_height': front.get('media_height', '132'),
            'homepage': front.get('homepage', True),
            'order': int(front.get('paper_order', 9999)) if section == 'papers' else 9999,
        })
    entries.sort(key=lambda x: (x['order'], -x['date'].timestamp()))
    return entries


def page_metadata(title, description, path, article=False, image=None):
    name = escape(SITE['title'])
    label = escape(title) if path == '/' else f'{escape(title)} | {name}'
    description = escape(tighten_summary(description or title, 160))
    image = escape(SITE['url'] + (image or SITE['portrait']))
    url = escape(SITE['url'] + path)
    return f'''<title>{label}</title>
  <meta name="description" content="{description}">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="{'article' if article else 'website'}">
  <meta property="og:site_name" content="{name}">
  <meta property="og:title" content="{label}">
  <meta property="og:description" content="{description}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{image}">
  <meta name="twitter:card" content="{'summary_large_image' if article and not image.endswith(SITE['portrait']) else 'summary'}">'''


def page_shell(title, content, description='', include_math=False, blog_post=False, *, path, image=None):
    nav = ''.join(f'<a href="{href}">{label}</a>' for label, href in SITE['nav'])
    math = MATHJAX if include_math else ''
    if include_math and blog_post:
        # Preserve TeX delimiters through JavaScript string parsing in blog posts.
        for delimiter in ('(', ')', '[', ']'):
            math = math.replace("'\\" + delimiter + "'", "'\\\\" + delimiter + "'")
    blog_style = ''
    if blog_post:
        version = hashlib.sha256((ROOT / 'css/blog.css').read_bytes()).hexdigest()[:12]
        blog_style = f'<link href="/css/blog.css?v={version}" rel="stylesheet">'
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no">
  {page_metadata(title, description, path, blog_post, image)}
  <link rel="icon" href="/favicon.ico">
  <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">
  <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">
  <link href="/css/bootstrap.min.css?v={ASSET_VERSION}" rel="stylesheet">
  <link href="/css/site.css?v={SITE_CSS_VERSION}" rel="stylesheet">
{blog_style}
  <script defer src="/js/media-previews.js"></script>
  {math}
  {THEME_SCRIPT}
</head>
<body{' class="blog-post"' if blog_post else ''}>
  <div class="site-nav-wrap">
    <div class="container">
      <div class="site-nav">
        <div class="site-title"><a href="/">{escape(SITE['title'])}</a></div>
        <div class="site-menu">{nav}<button class="theme-toggle" type="button" data-theme-toggle aria-label="Toggle color theme"></button></div>
      </div>
    </div>
  </div>
  {content}
</body>
</html>
'''


def prepare_home_media(content):
    manifest = json.loads((STATIC / 'home-media/manifest.json').read_text())
    stills = json.loads((STATIC / 'home-media/images.json').read_text())

    def replace(match):
        image = re.search(r'<img\b[^>]*>', match[0])
        if not image:
            return match[0]
        source = re.search(r'''\bsrc=(['"])(.*?)\1''', image[0])
        item = manifest.get(source[2].partition('?')[0]) if source else None
        if not item:
            still = stills.get(source[2].partition('?')[0]) if source else None
            if still:
                stem = Path(source[2].partition('?')[0]).stem
                variants = []
                for width in (360, 660):
                    path = f'home-media/{stem}-{width}.webp'
                    version = hashlib.sha256((STATIC / path).read_bytes()).hexdigest()[:12]
                    variants.append(f'/{path}?v={version} {width}w')
                attrs = (f"src='{escape(still['src'])}' srcset='{', '.join(variants)}' "
                         "sizes='(max-width: 640px) 220px, 168px'")
                return match[0].replace(source[0], attrs)
            return match[0]
        alt = re.search(r'''\balt=(['"])(.*?)\1''', image[0])
        return (
            "<picture><source data-home-poster media='(scripting: enabled)' "
            f"srcset='{escape(item['poster'])}'>"
            "<img class='entry-media-asset' data-home-gif loading='lazy' "
            "decoding='async' fetchpriority='low' "
            f"src='{escape(item['src'])}' width='{item['width']}' height='{item['height']}' "
            f"alt='{alt[2] if alt else ''}'></picture>"
        )

    return re.sub(r'<picture>.*?</picture>|<img\b[^>]*>', replace, content, flags=re.S)


def home_shell(title, content, description=''):
    content = prepare_home_media(content)
    nav = ''.join(f'<a href="{href}">{label}</a>' for label, href in SITE['nav'])
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no">
  {page_metadata(title, description, '/')}
  <link rel="icon" href="/favicon.ico">
  <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">
  <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">
  <link href="/css/bootstrap.min.css?v={ASSET_VERSION}" rel="stylesheet">
  <link href="/css/site.css?v={SITE_CSS_VERSION}" rel="stylesheet">
  <script defer src="/js/home-media.js?v={HOME_MEDIA_VERSION}"></script>
  {THEME_SCRIPT}
</head>
<body>
  <div class="home-layout">
    <aside class="profile" aria-label="Profile">
      <h1 class="home-name">{escape(SITE['title'])}</h1>
      <img src="{escape(SITE['portrait'])}" id="portrait" alt="Wenjian Hao portrait" width="160" height="160">
      <p class="home-role">{'<br>'.join(escape(line) for line in SITE['tagline'])}</p>
      <nav class="profile-nav" aria-label="Site sections">{nav}</nav>
      <hr class="profile-divider">
      <div class="profile-links">
        <a href="{escape(SITE['company'])}"><i class="bi bi-building" aria-hidden="true"></i>Robot Mind</a>
        <a href="{escape(SITE['scholar'])}"><i class="bi bi-mortarboard" aria-hidden="true"></i>Scholar</a>
        <a href="{escape(SITE['email'])}"><i class="bi bi-envelope" aria-hidden="true"></i>Email</a>
        <a href="{escape(SITE['github'])}"><i class="bi bi-github" aria-hidden="true"></i>GitHub</a>
        <button class="theme-toggle" type="button" data-theme-toggle aria-label="Toggle color theme"></button>
      </div>
    </aside>
    <main class="home-content">
      <section aria-label="Introduction">
        <p class="hero-text">{escape(SITE['intro_text'])}</p>
        <p class="hero-text">{escape(SITE['bio'])}</p>
      </section>
      {content}
    </main>
  </div>
</body>
</html>
'''


def entry_media_html(item):
    if not item.get('media'):
        return ''
    media_path = str(item['media'])
    if media_path.partition('?')[0].lower().endswith(('.mp4', '.webm', '.mov')):
        frame = 'entry-media-frame entry-media-frame-video' if item.get('media_natural') else 'entry-media-frame'
        poster = f" poster='{escape(item['media_poster'])}'" if item.get('media_poster') else ''
        hlg = (f"""<source src="{escape(item['media_hlg'])}" type='video/mp4; codecs="hvc1"'>"""
               if item.get('media_hlg') else '')
        return (
            "<div class='entry-media'>"
            f"<div class='{frame}'>"
            f"<video class='entry-media-asset' data-preview loop muted playsinline preload='none'{poster} aria-label='{escape(item.get('media_alt', item['title']))}'>"
            f"{hlg}<source src='{escape(media_path)}'>"
            f"</video>"
            "</div>"
            f"</div>"
        )
    is_gif = media_path.lower().endswith('.gif')
    loading = " loading='lazy' decoding='async' fetchpriority='low'" if is_gif or item.get('lazy_image') else ''
    eager = is_gif and item.get('eager_media', False)
    if eager:
        loading = " loading='eager' decoding='async' fetchpriority='high'"
    frame = 'entry-media-frame entry-media-frame-natural' if item.get('media_natural') else 'entry-media-frame'
    still = ''
    if is_gif:
        card = Path(media_path).parent / 'cards' / Path(media_path).name
        if (STATIC / str(card).lstrip('/')).is_file():
            media_path = str(card)
        poster = card.with_suffix('.webp')
        if not eager and (STATIC / str(poster).lstrip('/')).is_file():
            still = f"<source data-still media='(scripting: enabled)' srcset='{escape(str(poster))}'>"
    image = f"<img class='entry-media-asset'{loading} src='{escape(media_path)}' alt='{escape(item.get('media_alt', item['title']))}'>"
    if still:
        image = f"<picture>{still}{image}</picture>"
    return (
        "<div class='entry-media'>"
        f"<div class='{frame}'>"
        f"{image}"
        "</div>"
        f"</div>"
    )


def content_entry_html(item, kind, meta='', title=None):
    media = entry_media_html(item)
    entry_class = "content-entry content-entry-featured" if media else "content-entry"
    if item.get('entry_class'):
        entry_class += ' ' + item['entry_class']
    if item.get('full_summary'):
        entry_class += " full-summary"
    entry_style = " style='display:flex;align-items:flex-start;gap:18px;'" if media else ""
    main_style = " style='min-width:0;flex:1 1 auto;'" if media else ""
    entry_title = title if title is not None else (display_title(item['title']) if kind in ('papers', 'blog') else item['title'])
    # Keep the title styling and line clamp, but temporarily disable paper links.
    title_href = '' if kind == 'papers' else f" href='/{kind}/{item['slug']}/'"
    return (
        f"<div class='{entry_class}'{entry_style}>"
        f"{media}"
        f"<div class='content-entry-main'{main_style}>"
        f"<div class='entry-title'><a{title_href}>{escape(entry_title)}</a></div>"
        f"<div class='entry-summary'>{escape(item['summary'])}</div>{meta}</div></div>"
    )




def render_visitor_section():
    src = SITE.get('clustrmaps_src', '').strip()
    if not src:
        return ''
    return f"""<section id='visitors' class='content-section visitor-section'><div id='clustrmaps-widget' class='clustrmaps-widget'><script async fetchpriority='low' id='clustrmaps' src='{escape(src)}'></script></div></section>"""

def rm1_grasp_highlight_html():
    title = 'Vision-based grasping with robot mind 1 (RM1)'
    return content_entry_html({
        'title': title,
        'summary': (
            'RM1 uses vision to grasp moving or irregularly shaped objects. '
            'In this restaurant simulation, it autonomously selects its left hand for the mug and bowl, '
            'its right for the apple, and both hands to carry the tray.'
        ),
        'media': '/home-media/rm1-restaurant-grasp.gif',
        'media_alt': 'RM1 clears a restaurant table and carries the loaded tray to a cart in simulation',
        'media_natural': True,
        'entry_class': 'robot-mind-highlight',
        'full_summary': True,
    }, 'papers', title=title)


def robot_mind_highlight_html():
    return content_entry_html({
        'title': 'Robot Mind 1',
        'summary': 'A wheeled humanoid robot designed to help with everyday tasks.',
        'media': '/papers/media/robot-mind-1-cropped.gif?v=20261205',
        'eager_media': True,
        'media_alt': 'Robot Mind 1 wheeled humanoid robot demo',
        'media_natural': True,
        'entry_class': 'robot-mind-highlight',
    }, 'papers', meta="<div class='entry-year'>For more details, visit <a href='https://robot-mind.com/'>robot-mind.com</a>.</div>", title='Robot Mind 1')


def robot_arm_project_html():
    return content_entry_html({
        'title': 'Robotic arm for wood-stove refilling',
        'summary': 'We developed a robotic arm to refill wood stoves and simplify everyday heating. The prototype successfully opens the door, loads logs, and closes it, coordinating the full task.',
        'media': '/projects/media/robot-arm-wood-stove.gif',
        'media_alt': 'Robotic arm opening a prototype stove, loading logs, and closing the door',
        'media_natural': True,
        'entry_class': 'robot-mind-highlight',
        'full_summary': True,
    }, 'papers')


def flying_car_highlight_html():
    item = next(item for item in load_entries('demos') if item['slug'] == 'flying-car-control')
    return content_entry_html({**item, 'entry_class': 'robot-mind-highlight'}, 'demos')


def render_demo_detail(entry):
    body = f'''
<div class="container subpage article-page">
  <div class="row">
    <div class="col-12">
      <div class="article-meta"><a href="/">Home</a> / <a href="/#papers">Highlighted Work</a></div>
      <h1 class="section-page-title">{escape(entry['title'])}</h1>
      <div class="article-submeta">{escape(entry['date_label'])}</div>
      <div class="article-content">{entry['body_html']}</div>
    </div>
  </div>
</div>
'''
    return page_shell(entry['title'], body, entry['summary'], blog_post=True,
                      path=f"/demos/{entry['slug']}/", image=entry.get('share_image'))


def render_home_section(section_id, title, items, kind):
    cards = []
    for item in items:
        if item.get('home_media'):
            item = {**item, 'media': item['home_media'], 'media_alt': item['home_media_alt'] or item['title'],
                    'media_poster': item['home_media_poster'], 'media_hlg': '', 'media_natural': True}
        if kind == 'papers' and not cards:
            item = {**item, 'eager_media': True}
        meta = ''
        if kind == 'papers':
            summary_text = item['home_summary']
        else:
            summary_text = item['summary']
        if kind == 'papers':
            authors = emphasize_author_names(item['author'])
            venue_parts = []
            if item['venue']:
                venue_parts.append(escape(item['venue']))
            if not item['venue'] or not re.search(r'\b(19|20)\d{2}\b', item['venue']):
                venue_parts.append(item['year'])
            resources = []
            if item.get('pdf_url'):
                resources.append(f"<a href='{escape(item['pdf_url'])}'>[PDF]</a>")
            if item.get('additional_demo_url'):
                resources.append(f"<a href='{escape(item['additional_demo_url'])}'>[Robotic arm and humanoid demos]</a>")
            if item.get('code_url') and item['slug'] == '2024-01-deep-koopman-time-varying-systems':
                resources.append(f"<a href='{escape(item['code_url'])}'>[Code]</a>")
            venue_line = ' · '.join(venue_parts)
            if resources:
                venue_line = f"{venue_line} · {' / '.join(resources)}" if venue_line else ' / '.join(resources)
            venue_html = f"<div class='entry-venue'>{venue_line}</div>" if venue_line else ''
            meta = f"<div class='entry-authors'>{authors}</div>{venue_html}"
        elif kind == 'projects':
            meta = project_meta_html(item)
        else:
            meta = f"<div class='entry-year'>{item['date_label']}</div>"
        cards.append(content_entry_html({**item, 'summary': summary_text, 'full_summary': kind == 'projects', 'lazy_image': True}, kind, meta))
        if section_id == 'papers' and kind == 'papers' and item['slug'] == '2026-11-koopman-model-based-reinforcement-learning':
            cards.append(robot_arm_project_html())
    if section_id == 'papers' and kind == 'papers':
        cards[:0] = [rm1_grasp_highlight_html(), robot_mind_highlight_html(), flying_car_highlight_html()]
    return f"<section id='{section_id}' class='content-section'><h2>{escape(title)}</h2>{''.join(cards)}</section>"


def render_grouped_list(title, grouped_html):
    return f"<div class='container subpage'><div class='row'><div class='col-12'><h1 class='section-page-title'>{escape(title)}</h1>{grouped_html}</div></div></div>"


def paper_list_entry(item):
    venue_parts = []
    if item['venue']:
        venue_parts.append(escape(item['venue']))
    if not item['venue'] or not re.search(r'\b(19|20)\d{2}\b', item['venue']):
        venue_parts.append(item['year'])
    resources = []
    if item.get('pdf_url'):
        resources.append(f"<a href='{escape(item['pdf_url'])}'>[PDF]</a>")
    if item.get('additional_demo_url'):
        resources.append(f"<a href='{escape(item['additional_demo_url'])}'>[Robotic arm and humanoid demos]</a>")
    if item.get('code_url') and item['slug'] == '2024-01-deep-koopman-time-varying-systems':
        resources.append(f"<a href='{escape(item['code_url'])}'>[Code]</a>")
    venue_line = ' · '.join(venue_parts)
    if resources:
        venue_line = f"{venue_line} · {' / '.join(resources)}" if venue_line else ' / '.join(resources)
    venue_html = f"<div class='entry-venue'>{venue_line}</div>" if venue_line else ''
    meta = f"<div class='entry-authors'>{emphasize_author_names(item['author'])}</div>{venue_html}"
    return content_entry_html(item, 'papers', meta)


def project_meta_html(item):
    parts = [escape(item['date_label'])]
    if item.get('code_url'):
        parts.append(f"<a href='{escape(item['code_url'])}'>[Code]</a>")
    return f"<div class='entry-year'>{' · '.join(parts)}</div>"


def render_detail(entry):
    title = display_title(entry['title']) if entry['section'] in ('papers', 'blog') else entry['title']
    section_label = 'News' if entry['section'] == 'miscellaneous' else entry['section'].title()
    meta_parts = [entry['date_label']]
    if entry['author']:
        meta_parts.append(entry['author'])
    if entry['venue']:
        meta_parts.append(entry['venue'])
    meta = ' · '.join(escape(x) for x in meta_parts if x)
    comments_html = render_comments(entry) if entry['section'] == 'blog' else ''
    body = f'''
<div class="container subpage article-page">
  <div class="row">
    <div class="col-12">
      <div class="article-meta"><a href="/">Home</a> / <a href="/{entry['section']}/">{section_label}</a></div>
      <h1 class="section-page-title">{escape(title)}</h1>
      <div class="article-submeta">{meta}</div>
      <div class="article-content">{entry['body_html']}</div>
      {comments_html}
    </div>
  </div>
</div>
'''
    return page_shell(title, body, entry['summary'], include_math=entry['math'], blog_post=True,
                      path=f"/{entry['section']}/{entry['slug']}/",
                      image=entry['media'] if entry['section'] == 'projects' else None)


def render_comments(entry):
    repo = SITE.get('giscus_repo', '').strip()
    repo_id = SITE.get('giscus_repo_id', '').strip()
    category = SITE.get('giscus_category', '').strip()
    category_id = SITE.get('giscus_category_id', '').strip()
    if not (repo and repo_id and category and category_id):
        return ''

    return f"""
      <section class="article-comments">
        <h2>Comments</h2>
        <script
          src="https://giscus.app/client.js"
          data-repo="{escape(repo)}"
          data-repo-id="{escape(repo_id)}"
          data-category="{escape(category)}"
          data-category-id="{escape(category_id)}"
          data-mapping="{escape(SITE.get('giscus_mapping', 'pathname'))}"
          data-strict="0"
          data-reactions-enabled="1"
          data-emit-metadata="0"
          data-input-position="bottom"
          data-theme="{escape(SITE.get('giscus_theme_light', 'noborder_light'))}"
          data-lang="{escape(SITE.get('giscus_lang', 'en'))}"
          crossorigin="anonymous"
          async>
        </script>
      </section>
    """


def render_home(papers, projects, blogs, misc):
    homepage_papers = [item for item in papers if item.get('homepage', True)]
    news = next(item for item in misc if item['slug'] == 'news')
    content = f'''
      {render_home_section('papers', 'Highlighted Work', homepage_papers, 'papers')}
      {render_home_section('projects', 'Projects', projects, 'projects')}
      {render_home_section('blog', 'Blog', blogs, 'blog')}
      <section id="miscellaneous" class="content-section news-section">
        <h2 id="news">News</h2>
        {news['body_html']}
      </section>
      {render_visitor_section()}
'''
    return home_shell('Wenjian Hao | Robotics and Control',
                      content, 'Wenjian Hao, Ph.D. candidate at Purdue University. Research on robot learning, Koopman models, reinforcement learning and control.')


def build_list_pages(papers, projects, blogs, misc):
    paper_groups = []
    for group in PAPER_GROUPS:
        items = [p for p in papers if p['group'] == group]
        if not items:
            continue
        entries = ''.join(paper_list_entry(i) for i in items)
        paper_groups.append(f"<section class='content-section grouped-section'><h2>{escape(group)}</h2>{entries}</section>")
    write_file(ROOT / 'papers' / 'index.html', page_shell('Papers', render_grouped_list('Papers', ''.join(paper_groups)), 'Papers and publications', path='/papers/'))

    grouped_projects = []
    for group in PROJECT_GROUPS:
        source_group = group if group != 'Funded Projects' else 'Funded Research Projects'
        items = [p for p in projects if p['group'] in (group, source_group)]
        if not items:
            continue
        entries = ''.join(content_entry_html({**i, 'full_summary': True}, 'projects', project_meta_html(i)) for i in items)
        grouped_projects.append(f"<section class='content-section grouped-section'><h2>{escape(group)}</h2>{entries}</section>")
    write_file(ROOT / 'projects' / 'index.html', page_shell('Projects', render_grouped_list('Projects', ''.join(grouped_projects)), 'Projects', path='/projects/'))

    blog_entries = ''.join(
        f"<div class='content-entry'><div class='content-entry-main'><div class='entry-title'><a href='/blog/{i['slug']}/'>{escape(display_title(i['title']))}</a></div><div class='entry-summary'>{escape(i['summary'])}</div><div class='entry-year'>{i['date_label']}</div></div></div>"
        for i in blogs
    )
    write_file(ROOT / 'blog' / 'index.html', page_shell('Blog', render_grouped_list('Blog', blog_entries), 'Blog posts', path='/blog/'))

    misc_entries = ''.join(
        f"<div class='content-entry'><div class='content-entry-main'><div class='entry-title'><a href='/miscellaneous/{i['slug']}/'>{escape(i['title'])}</a></div><div class='entry-summary'>{escape(i['summary'])}</div><div class='entry-year'>{i['date_label']}</div></div></div>"
        for i in misc
    )
    write_file(ROOT / 'miscellaneous' / 'index.html', page_shell('News', render_grouped_list('News', misc_entries), 'Research and robotics updates', path='/miscellaneous/'))


def copy_static_assets():
    if STATIC.exists():
        for path in STATIC.rglob('*'):
            if path.is_dir():
                continue
            rel = path.relative_to(STATIC)
            dest = ROOT / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                dest.chmod(0o644)
            shutil.copy2(path, dest)


def clean_old_outputs():
    for path in [ROOT / 'index.html', ROOT / '404.html']:
        if path.exists():
            path.unlink()
    for directory in ['papers', 'projects', 'blog', 'miscellaneous']:
        target = ROOT / directory
        if target.exists():
            for item in target.iterdir():
                if item.name == 'index.html':
                    item.unlink()
                elif item.is_dir():
                    shutil.rmtree(item)


def build_pages():
    papers = load_entries('papers')
    projects = load_entries('projects')
    blogs = load_entries('blog')
    misc = load_entries('miscellaneous')

    write_file(ROOT / 'index.html', render_home(papers, projects, blogs, misc))
    build_list_pages(papers, projects, blogs, misc)

    for entry in papers + projects + blogs + misc:
        write_file(ROOT / entry['section'] / entry['slug'] / 'index.html', render_detail(entry))

    for entry in load_entries('demos'):
        write_file(ROOT / 'demos' / entry['slug'] / 'index.html', render_demo_detail(entry))

    write_file(ROOT / '404.html', page_shell('404', '<div class="container subpage"><div class="row"><div class="col-12"><h1 class="section-page-title">404</h1><p>Page not found.</p></div></div></div>', 'Page not found', path='/404.html'))


if __name__ == '__main__':
    clean_old_outputs()
    copy_static_assets()
    build_pages()
