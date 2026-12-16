# icons.js alone (lab/icons.html): every icon draws, follows its button's colour and size, hides from screen readers.
from harness import T
t = T(path="/lab/icons.html"); pg = t.pg
names = pg.evaluate("Icons.names")
t.ok(set(names) >= {"filter", "sort", "select", "play", "lyrics", "chart", "recording"}, "the icons the app uses are there", names)
for n in names:
    r = pg.evaluate(f"""(() => {{ const s = document.querySelector('[data-name="{n}"] button svg'), b = s.getBoundingClientRect(), f = parseFloat(getComputedStyle(s.parentElement).fontSize);
      return {{ shapes: s.querySelectorAll('path,circle,rect').length, size: Math.round(b.width) === Math.round(f), color: getComputedStyle(s).stroke === getComputedStyle(s.parentElement).color, hidden: s.getAttribute('aria-hidden') === 'true' }}; }})()""")
    t.ok(r["shapes"] > 0 and r["size"] and r["color"] and r["hidden"], f"{n}: drawn, 1em, in its button's colour, aria-hidden", r)
try:
    pg.evaluate("Icons.el('nope')"); t.ok(False, "an unknown name throws")
except Exception: t.ok(True, "an unknown name throws")
t.done()
