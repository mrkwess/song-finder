/* spectrum.js: how much of each frequency is in a stretch of sound. Pure: no microphone, no screen. The tuner reads high pitches
 * from it; the level meter (planned) will read its bands from it.
 *
 * Precedent, how it's built: a Hann-windowed radix-2 FFT, with the peak placed between bins by a parabola through the log power.
 *
 *   Spectrum.power(samples)            -> Float64Array of power per bin (samples.length a power of two); bin i is i * sampleRate / length
 *   Spectrum.peak(samples, sampleRate) -> { hz, share, rival } : the strongest frequency, how much of all the sound sits in it (0..1),
 *                                        and how strong the next separate frequency is against it (0 = a lone tone)
 */
(function () {
  "use strict";
  function power(x) {
    const n = x.length, re = new Float64Array(n), im = new Float64Array(n);
    for (let i = 0, j = 0; i < n; i++) {                       // windowed, in bit-reversed order
      re[j] = x[i] * (0.5 - 0.5 * Math.cos(2 * Math.PI * i / n));
      let bit = n >> 1;
      for (; j & bit; bit >>= 1) j ^= bit;
      j ^= bit;
    }
    for (let len = 2; len <= n; len <<= 1) {
      const a = -2 * Math.PI / len, half = len >> 1;
      for (let k = 0; k < half; k++) {
        const c = Math.cos(a * k), s = Math.sin(a * k);
        for (let i = k; i < n; i += len) {
          const j = i + half, tr = re[j] * c - im[j] * s, ti = re[j] * s + im[j] * c;
          re[j] = re[i] - tr; im[j] = im[i] - ti; re[i] += tr; im[i] += ti;
        }
      }
    }
    const p = new Float64Array(n >> 1);
    for (let i = 0; i < p.length; i++) p[i] = re[i] * re[i] + im[i] * im[i];
    return p;
  }
  function peak(x, sr) {
    const p = power(x);
    let top = 2, all = 0;
    for (let i = 2; i < p.length - 2; i++) { all += p[i]; if (p[i] > p[top]) top = i; }
    if (!all || top >= p.length - 3) return { hz:0, share:0, rival:0 };
    const a = Math.log(p[top - 1] + 1e-30), b = Math.log(p[top] + 1e-30), c = Math.log(p[top + 1] + 1e-30), k = a - 2 * b + c;
    const near = p[top - 2] + p[top - 1] + p[top] + p[top + 1] + p[top + 2];
    let next = 0;
    for (let i = 2; i < p.length - 2; i++) if (Math.abs(i - top) > 4 && p[i] > next) next = p[i];
    return { hz:(top + (k ? (a - c) / (2 * k) : 0)) * sr / x.length, share:Math.min(1, near / all), rival:next / p[top] };
  }
  window.Spectrum = { power, peak };
})();
