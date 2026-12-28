/* mic.js: open the microphone, hand its sound to a listener, and let it go again. No analysis: listen.js (claps) and tuner.js (pitch) do that.
 *
 * Precedent, how it's built: the usual Web Audio capture, getUserMedia into a source node, with echo cancelling, noise suppression
 * and auto-gain asked off so the sound arrives as it was made.
 *
 *   const m = Mic.open({ connect:(ctx, source) => cleanup, onEnd:reason => {} });     options for tests: AudioContext, getUserMedia
 *   m.start();   // call inside a tap (iOS needs it); resolves true / false.  connect() is called once the sound is there
 *   m.stop(reason);   m.running;   m.state -> the audio context's ("suspended" until a tap when started without one);   m.resume();
 *   onEnd reasons: "denied", "unsupported", or what was passed to stop() ("stopped" if nothing)
 */
(function () {
  "use strict";
  function open(o) {
    let run = null;
    function end(why) {
      const r = run; if (!r) return; run = null;
      try { if (r.cleanup) r.cleanup(); if (r.src) r.src.disconnect(); } catch (e) {}
      try { if (r.stream) r.stream.getTracks().forEach(t => t.stop()); } catch (e) {}
      try { if (r.ctx && r.ctx.close) r.ctx.close(); } catch (e) {}
      if (o.onEnd) o.onEnd(why);
    }
    const resume = () => { if (run && run.ctx.state === "suspended" && run.ctx.resume) run.ctx.resume(); };
    async function start() {
      if (run) return true;
      const AC = o.AudioContext || window.AudioContext || window.webkitAudioContext;
      const gum = o.getUserMedia || (navigator.mediaDevices && navigator.mediaDevices.getUserMedia ? c => navigator.mediaDevices.getUserMedia(c) : null);
      if (!AC || !gum) { if (o.onEnd) o.onEnd("unsupported"); return false; }
      const r = run = { ctx:new AC() };                        // made now, inside the tap; claimed before the first wait so a second press does nothing
      resume();
      try { r.stream = await gum({ audio:{ echoCancellation:false, noiseSuppression:false, autoGainControl:false } }); }
      catch (e) { if (run === r) end("denied"); return false; }
      if (run !== r) { r.stream.getTracks().forEach(t => t.stop()); return false; }   // stopped while waiting for permission
      r.src = r.ctx.createMediaStreamSource(r.stream);
      r.cleanup = o.connect(r.ctx, r.src);
      return true;
    }
    return { start, resume, stop(why) { end(why || "stopped"); }, get running() { return run !== null; }, get state() { return run ? run.ctx.state : "closed"; } };
  }
  window.Mic = { open };
})();
