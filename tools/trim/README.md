# Trim tools (Dec 29, used for releases 97 and 98)

For taking code out of `setlist/index.html`. Once: `cd tools/trim && npm i acorn acorn-walk` (don't commit `node_modules`).

- `node dead.js` lists top-level functions and constants nothing calls (repeats until none are left); `--del` removes them.
- `node free.js < file.html` lists names used but not defined; compare the list before and after a removal (`comm -13`).
- Folding a flag: walk the tree for `?:`, `&&`, `||` and `if` whose test is the flag, and replace each with the side that stays.
