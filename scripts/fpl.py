"""My fantasy team for the page fun.qmd: python3 scripts/fpl.py
Reads the public Fantasy Premier League pages of my team and writes _fpl.qmd (the part of the page) and fpl.json (the same numbers).
If the FPL site does not answer, it keeps the last numbers that are online, and then the ones in this folder.
A new season gives every team a new number, so change TEAM in August."""
import json, math, pathlib, sys, urllib.request
from datetime import datetime, timezone
from html import escape as e

TEAM = 1134895
API, LIVE = 'https://fantasy.premierleague.com/api/', 'https://mokakaleji.github.io/fpl.json'
ROOT = pathlib.Path(__file__).resolve().parent.parent

def get(url):
    r = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (mokakaleji.github.io)', 'Accept': 'application/json'})
    with urllib.request.urlopen(r, timeout=40) as f: return json.load(f)

def fetch():
    b, h, t = get(API + 'bootstrap-static/'), get(API + f'entry/{TEAM}/history/'), get(API + f'entry/{TEAM}/')
    g = t['current_event']; p = get(API + f'entry/{TEAM}/event/{g}/picks/'); live = {x['id']: x['stats']['total_points'] for x in get(API + f'event/{g}/live/')['elements']}
    el, club, ev = {x['id']: x for x in b['elements']}, {x['id']: x['name'] for x in b['teams']}, {x['id']: x for x in b['events']}; y = int(ev[1]['deadline_time'][:4]); now = p['entry_history']
    squad = [dict(player=el[k['element']]['web_name'], club=club[el[k['element']]['team']], role=k['element_type'], place=k['position'], times=k['multiplier'], captain=k['is_captain'], points=live.get(k['element'], 0), season=el[k['element']]['total_points'], price=el[k['element']]['now_cost'] / 10) for k in p['picks']]
    assert len(squad) == 15 and h['current']
    return dict(team=t['name'], season=f'{y}/{(y + 1) % 100:02d}', week=g, done=bool(ev[g]['finished'] and ev[g]['data_checked']), week_points=now['points'], average=ev[g]['average_entry_score'], total=now['total_points'], rank=now['overall_rank'], players=b['total_players'], chip=p.get('active_chip'),
                weeks=[dict(week=x['event'], points=x['points'], rank=x['overall_rank']) for x in h['current']], past=[dict(season=x['season_name'], points=x['total_points'], rank=x['rank'], top=x.get('rank_percentage')) for x in h['past']], squad=squad, day=datetime.now(timezone.utc).strftime('%Y-%m-%d'))

n = lambda v: f'{v:,.0f}'
short = lambda v: f'{v / 1e6:.1f}m'.replace('.0m', 'm') if v >= 1e6 else f'{v / 1e3:.0f}k'
CHIP = {'bboost': 'the bench boost, so the bench counts too', '3xc': 'the triple captain', 'freehit': 'the free hit, so this team is for one week only', 'wildcard': 'the wildcard', 'manager': 'the assistant manager'}

def chart(W, H, weeks, f):
    """Overall rank week by week on a log scale, best at the top. Same look as the football charts."""
    L, R, T, B = 52, 58, 16, 24; r = [w['rank'] for w in weeks if w['rank']]; w = [w['week'] for w in weeks if w['rank']]; lo, hi = math.log10(min(r)) - .08, math.log10(max(r)) + .08
    X = lambda k: L + (W - L - R) * ((k - w[0]) / max(1, w[-1] - w[0])); Y = lambda v: T + (H - T - B) * (math.log10(v) - lo) / (hi - lo)
    s = f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Overall rank by gameweek, from {n(r[0])} to {n(r[-1])}">'
    for v in (1e3, 1e4, 1e5, 1e6, 1e7, 3e3, 3e4, 3e5, 3e6):
        if lo <= math.log10(v) <= hi: s += f'<line x1="{L - 5}" x2="{L}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#6E6E6E"/><text x="{L - 9}" y="{Y(v) + f * .35:.1f}" text-anchor="end" fill="#5c5c5c" font-size="{f}">{short(v)}</text>'
    step = 1 if len(w) < 8 else 5 if W > 500 or len(w) > 20 else 3
    for k in w:
        if k == w[0] or k % step == 0 and w[-1] - k > step / 2 or k == w[-1]: s += f'<text x="{X(k):.1f}" y="{H - 4}" text-anchor="middle" fill="#5c5c5c" font-size="{f}">{k}</text>'
    s += '<polyline fill="none" stroke="#161616" stroke-width="1.8" points="' + ' '.join(f'{X(a):.1f},{Y(b):.1f}' for a, b in zip(w, r)) + '"/>' + ''.join(f'<circle cx="{X(a):.1f}" cy="{Y(b):.1f}" r="3.2" fill="#161616"/>' for a, b in zip(w[:-1], r))
    return s + f'<circle cx="{X(w[-1]):.1f}" cy="{Y(r[-1]):.1f}" r="5" fill="#C4161C"/><text x="{X(w[-1]) + 10:.1f}" y="{Y(r[-1]) + f * .35:.1f}" fill="#C4161C" font-weight="700" font-size="{f + 2}">{short(r[-1])}</text></svg>'

def page(d):
    top = 100 * d['rank'] / d['players']; so_far = '' if d['done'] else ', so far'; when = datetime.strptime(d['day'], '%Y-%m-%d'); when = f'{when.day} {when:%B %Y}'
    card = lambda a, b, c: f'<div><b>{a}</b><strong>{b}</strong><span>{c}</span></div>'
    o = '<div class="four">' + card('Overall rank', n(d['rank']), f"of {d['players'] / 1e6:.1f} million teams, so the top {top:.1f}%" if top >= .1 else f"of {d['players'] / 1e6:.1f} million teams") + card(f"Season {d['season']}", n(d['total']), f"points after {d['week']} gameweeks") + card(f"Gameweek {d['week']}{so_far}", str(d['week_points']), f"points. The average team has {d['average']}") + '</div>\n'
    if len(d['weeks']) > 2: o += f'<figure class="fig"><p class="ft">Overall rank, gameweek by gameweek</p><div class="wide">{chart(640, 250, d["weeks"], 14.5)}</div><div class="slim">{chart(333, 220, d["weeks"], 14)}</div><p class="fc">Higher is better. The scale is logarithmic, because from 5 million to 1 million is easier than from 100,000 to 20,000.</p></figure>\n'
    o += f"<div class=\"fig tb\"><p class=\"ft\">{e(d['team'])} in gameweek {d['week']}</p><table><thead><tr><th>Player</th><th>Club</th><th class=\"r pr\">Price</th><th class=\"r\">This week</th><th class=\"r\">Season</th></tr></thead><tbody>"
    for t, f in (('Goalkeeper', lambda x: x['place'] < 12 and x['role'] == 1), ('Defenders', lambda x: x['place'] < 12 and x['role'] == 2), ('Midfielders', lambda x: x['place'] < 12 and x['role'] == 3), ('Forwards', lambda x: x['place'] < 12 and x['role'] == 4), ('Bench', lambda x: x['place'] >= 12)):
        o += f'<tr class="h"><td colspan="5">{t}</td></tr>' + ''.join(f"<tr><td>{e(x['player'])}{' <b>(C)</b>' if x['captain'] else ''}</td><td>{e(x['club'])}</td><td class=\"r pr\">{x['price']:.1f}</td><td class=\"r\"><b>{x['points'] * max(1, x['times'])}</b></td><td class=\"r\">{x['season']}</td></tr>" for x in d['squad'] if f(x))
    chip = f" In this gameweek I played {CHIP[d['chip']]}." if d['chip'] in CHIP else ''
    o += f'</tbody></table><p class="fc"><span class="pr">Prices in million pounds. </span>(C) is the captain, and his points count double.{chip}</p></div>\n'.replace('count double', 'count three times' if d['chip'] == '3xc' else 'count double')
    if d['past']: o += '<div class="fig tb"><p class="ft">Past seasons</p><table><thead><tr><th>Season</th><th class="r">Points</th><th class="r">Overall rank</th><th class="r">Top</th></tr></thead><tbody>' + ''.join(f"<tr><td>{e(x['season'])}</td><td class=\"r\">{n(x['points'])}</td><td class=\"r\">{n(x['rank'])}</td><td class=\"r\">{e(str(x['top']))}%</td></tr>" for x in reversed(d['past'])) + '</tbody></table></div>\n'
    return '```{=html}\n' + o + f'<p class="meta">This part updates by itself. Last time: {when}.</p>\n```\n'

def main():
    if len(sys.argv) > 1: d = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
    else:
        for name, f in (('the FPL site', fetch), ('the numbers online', lambda: get(LIVE)), ('the numbers in this folder', lambda: json.loads((ROOT / 'fpl.json').read_text(encoding='utf-8')))):
            try: d = f(); s = page(d); print('Fantasy team from', name); break
            except Exception as x: print(f'No answer from {name}: {type(x).__name__} {x}')
        else: sys.exit('No numbers for the fantasy team')
    (ROOT / '_fpl.qmd').write_text(page(d), encoding='utf-8'); (ROOT / 'fpl.json').write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8'); print(d['season'], 'gameweek', d['week'], 'rank', d['rank'])

if __name__ == '__main__': main()
