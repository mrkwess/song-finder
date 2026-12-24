/* nofill.js: the browser never offers passwords, cards or addresses in this app's fields. Knows nothing about songs or shows.
 *
 * Why it isn't just autocomplete="off": Android Chrome puts its password / card / address strip above the keyboard for any
 * single-line box, whatever autocomplete says. It leaves out search boxes and multi-line ones. So on a touch screen a text, number
 * or web-address box becomes type="search" (same look, same keyboard); on a desktop only autocomplete="off" is needed, and a
 * search box there would clear itself on Esc.
 *
 * Loading it is enough: fields on the page and fields added later are all covered (a MutationObserver).
 *   NoFill.guard(input)   the same at once, for code that focuses a field in the same breath as adding it. Returns the input.
 */
(function () {
  "use strict";
  const TOUCH = window.matchMedia && matchMedia("(pointer: coarse)").matches;
  const PLAIN = { text:"", number:"decimal", url:"url", email:"email", tel:"tel" };   // type -> the keyboard it had
  // password managers' own opt-outs
  const OFF = { autocomplete:"off", "data-1p-ignore":"", "data-lpignore":"true", "data-bwignore":"", "data-form-type":"other" };
  let styled = false;
  function style() {
    if (styled) return; styled = true;
    const st = document.createElement("style");
    st.textContent = "input[data-nofill]{-webkit-appearance:none;appearance:none}input[data-nofill]::-webkit-search-cancel-button{display:none}";
    document.head.prepend(st);
  }
  function guard(e) {
    if (e.dataset.nofillSeen || !/^(INPUT|TEXTAREA)$/.test(e.tagName) || /^(checkbox|radio|hidden|button|submit|file|range)$/.test(e.type)) return e;
    e.dataset.nofillSeen = "1";
    for (const k in OFF) e.setAttribute(k, OFF[k]);
    if (!TOUCH || e.tagName !== "INPUT" || !(e.type in PLAIN)) return e;
    const was = e.type; style();
    if (PLAIN[was] && !e.hasAttribute("inputmode")) e.setAttribute("inputmode", PLAIN[was]);
    if (!e.hasAttribute("enterkeyhint")) e.setAttribute("enterkeyhint", "done");   // not a magnifier on the keyboard
    e.type = "search"; e.dataset.nofill = was;
    if (was === "number") e.addEventListener("input", () => { const v = e.value.replace(/[^\d.-]/g, ""); if (v !== e.value) e.value = v; }, true);
    // A search box empties itself on Esc and swallows the key. For that one press it is a text box, so Esc does what it did before.
    e.addEventListener("keydown", k => { if (k.key === "Escape") { e.type = "text"; setTimeout(() => { e.type = "search"; }); } });
    return e;
  }
  const sweep = n => { if (n.nodeType !== 1) return; if (/^(INPUT|TEXTAREA)$/.test(n.tagName)) guard(n); else n.querySelectorAll("input,textarea").forEach(guard); };
  window.NoFill = { guard };
  sweep(document.documentElement);
  new MutationObserver(ms => { for (const m of ms) m.addedNodes.forEach(sweep); }).observe(document.documentElement, { childList:true, subtree:true });
})();
