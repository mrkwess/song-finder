"""Screenshot the set builder's show page as the harness seeds it (phone size), to look at a change.
Usage, with the local server running (see README):  python3 shot.py out.png ["JS to run first"]
e.g.  python3 shot.py a.png "localStorage.setItem('box.show:sh-a','{}'); location.reload()"   (every box closed)"""
import sys
from harness import T
t = T(view={"v": "show", "id": "sh-a"})
if len(sys.argv) > 2: t.pg.evaluate(sys.argv[2]); t.pg.wait_for_timeout(400)
t.pg.screenshot(path=sys.argv[1], full_page=True)
print("page errors:", t.errs); t.b.close(); t.p.stop()
