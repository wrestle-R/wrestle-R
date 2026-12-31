"""Code-native SVG cards, with explicit phone and light/dark variants."""
from html import escape
from pathlib import Path
import textwrap
from datetime import date
import math

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets' / 'generated'
PALETTES = {
    'dark': ('#0d1117', '#30363d', '#e6edf3', '#8b949e', '#4493f8'),
    'light': ('#ffffff', '#d1d9e0', '#1f2328', '#59636e', '#0969da'),
}


def text(x, y, value, size, color, weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(str(value))}</text>'


def frame(width, height, theme, label, parts):
    bg, border, _, _, _ = PALETTES[theme]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label, quote=True)}">'
            f'<title>{escape(label)}</title><rect x="1" y="1" width="{width-2}" height="{height-2}" rx="6" fill="{bg}" stroke="{border}"/>'
            '<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Arial,sans-serif">'+''.join(parts)+'</g></svg>\n')


def wrapped(value, columns, maximum):
    return textwrap.wrap(' '.join(value.split()), width=columns,
                         max_lines=maximum, placeholder='…')


def blog_layout(title, mobile):
    titles = wrapped(title, 23 if mobile else 44, 3 if mobile else 2)
    return titles, 68 + (len(titles) - 1) * 29


def blog_svg(post, theme, mobile=False):
    width = 360 if mobile else 780
    _, _, ink, _, _ = PALETTES[theme]
    titles, height = blog_layout(post['title'], mobile)
    parts = [text(20, 44+i*29, line, 23 if mobile else 27, ink, 650)
             for i, line in enumerate(titles)]
    return frame(width, height, theme, post['title'], parts)


STATS_HEIGHTS = (348, 470)  # desktop, mobile


def stats_svg(stats, theme, mobile=False):
    width = 360 if mobile else 780
    height = STATS_HEIGHTS[1] if mobile else STATS_HEIGHTS[0]
    _, border, ink, muted, _ = PALETTES[theme]
    green = '#3fb950' if theme == 'dark' else '#1a7f37'
    total = stats['calendar']['totalContributions']
    parts = [text(24, 32, f'{total:,} contributions'+('' if mobile else ' in the last year'), 17, ink, 600),
             text(24, 53, 'Weekly contributions · past 12 months', 12, muted)]
    weeks = stats['calendar']['weeks']
    values = [sum(day['contributionCount'] for day in week['contributionDays']) for week in weeks]
    if not values:
        raise ValueError('Contribution calendar is empty.')
    left, right, top, bottom = 44, width-24, 82, 218
    maximum = max(values)
    raw_tick = max(maximum/5, 1)
    magnitude = 10**math.floor(math.log10(raw_tick))
    tick = next(step*magnitude for step in (1, 2, 5, 10) if step*magnitude >= raw_tick)
    intervals = max(1, math.ceil(maximum/tick))
    ceiling = tick*intervals
    for i in range(intervals+1):
        y = bottom-(bottom-top)*i/intervals
        parts.extend([f'<path d="M{left} {y:.1f}H{right}" stroke="{border}" stroke-dasharray="3 4"/>',
                      text(8 if mobile else 12, y+4, i*tick, 10, muted)])
    points = [(left+(right-left)*i/max(len(values)-1, 1), bottom-(bottom-top)*v/ceiling) for i,v in enumerate(values)]
    line = ' '.join(f'{x:.2f},{y:.2f}' for x,y in points)
    parts.append(f'<g fill="{green}"><polygon points="{left},{bottom} {line} {right},{bottom}" fill-opacity="0.07"/>')
    parts.append(f'<polyline points="{line}" fill="none" stroke="{green}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    # A point title gives each weekly aggregate an inspectable date and exact count.
    for (x,y),week,value in zip(points,weeks,values):
        when = week['contributionDays'][0]['date']
        parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2"><title>Week of {when}: {value} contributions</title></circle>')
    parts.append('</g>')
    previous_month = None
    last_label = -100
    for i,week in enumerate(weeks):
        month = date.fromisoformat(week['contributionDays'][0]['date']).strftime('%b')
        spacing = 7 if mobile else 3
        if month != previous_month and i-last_label >= spacing:
            x = points[i][0]
            parts.append(text(x-5, bottom+18, month, 10, muted))
            last_label = i
        previous_month = month
    divider = 255 if mobile else 252
    parts.append(f'<path d="M24 {divider}H{width-24}" stroke="{border}"/>')
    metrics = [(stats['stars'], 'Stars earned'), (stats['prs'], 'Pull requests'),
               (stats['merged_prs'], 'Merged PRs'), (stats['contributions'], 'Contributions'),
               (stats['repos'], 'Public repos'), (stats['followers'], 'Followers')]
    columns = 2 if mobile else 6
    cell = (width-48)/columns
    for i, (value, label) in enumerate(metrics):
        x, y = 24+(i % columns)*cell, (290 if mobile else 286)+(i//columns)*57
        parts.extend([text(x, y, f'{value:,}', 23, ink, 600),
                      text(x, y+20, label, 12 if mobile else 11, muted)])
        if label == 'Contributions':
            parts.append(text(x, y+34, 'All time', 10, muted))
    parts.append(text(24, height-15, 'GitHub activity · updated daily', 11, muted))
    return frame(width, height, theme, 'Weekly GitHub contributions and account summary', parts)


def save_variants(name, data, renderer):
    ASSETS.mkdir(parents=True, exist_ok=True)
    for theme in PALETTES:
        for mobile in (False, True):
            suffix = '-mobile' if mobile else ''
            path = ASSETS / f'{name}-{theme}{suffix}.svg'
            value = renderer(data, theme, mobile)
            if not path.exists() or path.read_text() != value:
                path.write_text(value)


def picture(name, alt, heights):
    # GitHub strips inline styles on pictures. Reserve space before each SVG
    # arrives, accounting for the sidebar that appears at 768px.
    desktop, mobile = heights
    slots = [
        ('(max-width: 359px)', '-mobile', round(mobile * 255 / 360)),
        ('(max-width: 420px)', '-mobile', round(mobile * 310 / 360)),
        ('(max-width: 480px)', '-mobile', round(mobile * 370 / 360)),
        ('(max-width: 575px), (min-width: 768px) and (max-width: 865px)', '', round(desktop * 445 / 780)),
        ('(max-width: 1100px)', '', round(desktop * 595 / 780)),
        ('', '', round(desktop * 846 / 780)),
    ]
    lines = ['<picture>']
    dark = '(prefers-color-scheme: dark)'
    for media, suffix, height in slots:
        size = f'width="100%" height="{height}"'
        query = ', '.join(f'{part} and {dark}' for part in media.split(', ')) if media else dark
        lines.append(f'  <source media="{query}" srcset="assets/generated/{name}-dark{suffix}.svg" {size} />')
        light = f'assets/generated/{name}-light{suffix}.svg'
        if media:
            lines.append(f'  <source media="{media}" srcset="{light}" {size} />')
        else:
            lines.append(f'  <img src="{light}" alt="{escape(alt, quote=True)}" {size} />')
    return '\n'.join([*lines, '</picture>'])
