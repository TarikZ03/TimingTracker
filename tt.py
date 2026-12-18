import json, sys, time
from pathlib import Path
from textual.app import App
from textual.binding import Binding
from textual.screen import ModalScreen
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer, Input, Static, Tree

DATA = Path(__file__).parent / 'data.json'
DAYS = Path(__file__).parent / 'days'
MOTTO = '''█▀▀ █ █ █▀▀ █▀▄ █ █   █▀▀ █▀▀ █▀▀ █▀█ █▄ █ █▀▄   █▀▀ █▀█ █ █ █▄ █ ▀█▀ █▀▀
█▀▀ █ █ █▀▀ █▀▄  █    ▀▀█ █▀▀ █   █ █ █ ▀█ █ █   █   █ █ █ █ █ ▀█  █  ▀▀█
▀▀▀  ▀  ▀▀▀ ▀ ▀  ▀    ▀▀▀ ▀▀▀ ▀▀▀ ▀▀▀ ▀  ▀ ▀▀    ▀▀▀ ▀▀▀ ▀▀▀ ▀  ▀  ▀  ▀▀▀'''
WORDS = [[l[a:b] for l in MOTTO.split('\n')] for a, b in [(0, 19), (22, 46), (49, 73)]]


def fmt(s):
    s = int(s)
    return f'{s // 3600}:{s // 60 % 60:02}:{s % 60:02}'


def load():
    return json.loads(DATA.read_text()) if DATA.exists() else {'projects': [], 'sessions': [], 'run': None}


def save(d):
    DATA.write_text(json.dumps(d, indent=1))
    days = {}
    for x in d['sessions']:
        days.setdefault(time.strftime('%Y-%m-%d', time.localtime(x['start_ts'])), []).append(x)
    DAYS.mkdir(exist_ok=True)
    for k, xs in days.items():
        (DAYS / f'{k}.json').write_text(json.dumps(xs, indent=1))


def add(d, path):
    parts = path.strip('/ ').split('/')
    for i in range(1, len(parts) + 1):
        p = '/'.join(parts[:i])
        if p and p not in d['projects']:
            d['projects'].append(p)


def stop(d):
    p, s = d['run']
    e = time.time()
    lt = lambda f, t: time.strftime(f, time.localtime(t))
    d['sessions'].append({'project': p, 'date': lt('%d%m%Y', s), 'start_time': lt('%H:%M', s),
                          'end_time': lt('%H:%M', e), 'start_ts': s, 'end_ts': e})
    d['run'] = None


class Confirm(ModalScreen):
    DEFAULT_CSS = 'Confirm { align: center middle; } #box { width: 50; height: auto; border: round $error; padding: 1 2; background: $panel; }'
    BINDINGS = [('y', 'dismiss(True)'), ('n,escape', 'dismiss(False)')]

    def __init__(self, msg):
        super().__init__()
        self.msg = msg

    def compose(self):
        yield Static(f'{self.msg}\n\n[b]y[/] yes   [b]n[/] no', id='box')


class Motto(Static):
    def on_resize(self, e):  # wrap the big words like text; plain text if they don't fit
        rows, cur = [], None
        for w in WORDS:
            if cur and len(cur[0]) + 3 + len(w[0]) > e.size.width:
                rows.append(cur)
                cur = None
            cur = [a + '   ' + b for a, b in zip(cur, w)] if cur else w
        rows.append(cur)
        fits = max(len(r[0]) for r in rows) <= e.size.width and 4 * len(rows) - 1 <= e.size.height
        self.update('\n\n'.join('\n'.join(r) for r in rows) if fits else 'EVERY SECOND COUNTS')


class TT(App):
    CSS = """
    #side { width: 36; border: round $accent; border-title-color: $accent; }
    #daily { width: 34; border: round $panel-lighten-2; }
    #main { border: round $panel-lighten-2; align: center middle; }
    #main Static { width: 100%; text-align: center; }
    #timer { text-style: bold; color: $accent; }
    #motto, #pad { height: 1fr; content-align: center middle; }
    #motto { text-style: bold; color: $accent; }
    #sub { color: $text-muted; }
    Tree { background: transparent; }
    Input { border: round $panel-lighten-2; background: transparent; }
    """
    BINDINGS = [('s', 'toggle', 'Start/Stop'), ('n', 'new', 'New project'), ('a', 'sub', 'New subproject'),
                ('delete', 'delete', 'Delete'), ('q', 'quit', 'Quit'),
                Binding('escape', "focus('tree')", show=False)]

    def compose(self):
        with Horizontal():
            with Vertical(id='side'):
                yield Tree('', id='tree')
                yield Input(placeholder='Name', select_on_focus=False)
            with Vertical(id='daily'):
                yield Tree('', id='days')
            with Vertical(id='main'):
                yield Motto(id='motto')
                yield Static(id='timer')
                yield Static(id='sub')
                yield Static(id='pad')
        yield Footer()

    def on_mount(self):
        self.theme = 'tokyo-night'
        self.d = load()
        self.mtime = DATA.exists() and DATA.stat().st_mtime
        self.query_one('#tree', Tree).show_root = False
        self.query_one('#days', Tree).show_root = False
        self.query_one('#side').border_title = 'Projects'
        self.query_one('#daily').border_title = 'Daily'
        self.nodes = {}
        self.refresh_tree()
        self.set_interval(1, self.tick)
        self.query_one('#tree', Tree).focus()

    def selected(self):
        n = self.query_one('#tree', Tree).cursor_node
        return n.data if n and isinstance(n.data, str) else None

    def total(self, p):
        return sum(x['end_ts'] - x['start_ts'] for x in self.d['sessions'] if x['project'] == p or x['project'].startswith(p + '/'))

    def save(self):
        save(self.d)
        self.mtime = DATA.stat().st_mtime

    def refresh_tree(self):
        t = self.query_one('#tree', Tree)
        sel = self.selected()
        t.clear()
        nodes = {'': t.root}
        ps = sorted(self.d['projects'])
        for p in ps:
            parent, _, name = p.rpartition('/')
            nodes[p] = nodes[parent].add(f'{name}  [dim]{fmt(self.total(p))}[/]', p,
                                         expand=p not in self.nodes or self.nodes[p].is_expanded)
        for x in reversed(self.d['sessions']):
            label = f'{time.strftime("%b %d", time.localtime(x["start_ts"]))} {x["start_time"]}  {fmt(x["end_ts"] - x["start_ts"])}'
            nodes[x['project']].add_leaf(f'[dim]{label}[/]', x)
        for n in list(nodes.values())[1:]:
            n.allow_expand = bool(n.children)
        self.nodes = nodes
        dt = self.query_one('#days', Tree)
        dt.clear()
        days = {}
        for x in self.d['sessions']:
            days.setdefault(time.strftime('%a %b %d', time.localtime(x['start_ts'])), []).append((x['project'], x['end_ts'] - x['start_ts']))
        for k, xs in list(reversed(days.items()))[:7]:
            dn = {'': dt.root.add(f'{k}  [b]{fmt(sum(d for _, d in xs))}[/]', expand=True)}
            for p in ps:
                v = sum(d for q, d in xs if q == p or q.startswith(p + '/'))
                if v:
                    parent, _, name = p.rpartition('/')
                    dn[p] = dn[parent].add(f'{name}  [dim]{fmt(v)}[/]', expand=True)
            for n in dn.values():
                n.allow_expand = bool(n.children)
        self.call_after_refresh(t.move_cursor, nodes.get(sel) or (t.root.children or [None])[0])
        self.tick()

    def tick(self):
        if DATA.exists() and DATA.stat().st_mtime != self.mtime:  # changed by the `timing` command
            self.mtime = DATA.stat().st_mtime
            self.d = load()
            return self.refresh_tree()
        run = self.d['run']
        self.query_one('#timer', Static).update(fmt(time.time() - run[1] if run else 0))
        self.query_one('#sub', Static).update(f'[green]●[/] {run[0]}' if run else self.selected() or 'Select a project')

    def on_tree_node_highlighted(self):
        self.tick()

    def action_toggle(self):
        if self.d['run']:
            stop(self.d)
        elif self.selected():
            self.d['run'] = [self.selected(), time.time()]
        self.save()
        self.refresh_tree()

    def action_new(self):
        self.query_one(Input).focus()

    def action_sub(self):
        if self.selected():
            i = self.query_one(Input)
            i.value = self.selected() + '/'
            i.focus()
            i.action_end()

    def on_input_submitted(self, e):
        add(self.d, e.value)
        e.input.clear()
        self.save()
        self.refresh_tree()
        self.query_one('#tree', Tree).focus()

    def action_delete(self):
        n = self.query_one('#tree', Tree).cursor_node
        if not n or not n.data:
            return

        def done(ok):
            if not ok:
                return
            if isinstance(n.data, dict):
                self.d['sessions'].remove(n.data)
            else:
                under = lambda q: q == n.data or q.startswith(n.data + '/')
                self.d['projects'] = [q for q in self.d['projects'] if not under(q)]
                self.d['sessions'] = [x for x in self.d['sessions'] if not under(x['project'])]
            self.save()
            self.refresh_tree()

        self.push_screen(Confirm(f'Delete {n.label.plain}?'), done)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        TT().run()
    else:
        d = load()
        if d['run']:
            print(f"stopped {d['run'][0]}  {fmt(time.time() - d['run'][1])}")
            stop(d)
        if sys.argv[1] != 'stop':
            add(d, sys.argv[1])
            d['run'] = [sys.argv[1].strip('/ '), time.time()]
            print(f'started {d["run"][0]}')
        save(d)
