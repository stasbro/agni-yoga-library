/* Sample the dominant hue of each cover and keep it in the journal's pastel range. */
(() => {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 32;
  const context = canvas.getContext('2d', {willReadFrequently: true});
  if (!context) return;

  function colorCover(figure, img) {
    if (!img.naturalWidth) return;
    try {
      context.clearRect(0, 0, 32, 32);
      context.drawImage(img, 0, 0, 32, 32);
      const pixels = context.getImageData(0, 0, 32, 32).data;
      const hues = Array.from({length: 12}, () => ({weight: 0, x: 0, y: 0}));
      for (let i = 0; i < pixels.length; i += 4) {
        if (pixels[i + 3] < 230) continue;
        const r = pixels[i] / 255, g = pixels[i + 1] / 255, b = pixels[i + 2] / 255;
        const max = Math.max(r, g, b), min = Math.min(r, g, b), delta = max - min;
        if (delta < 0.05 || max < 0.16) continue;
        const sector = max === r ? (g - b) / delta : max === g ? 2 + (b - r) / delta : 4 + (r - g) / delta;
        const hue = (sector * 60 + 360) % 360;
        const angle = hue * Math.PI / 180;
        const bucket = hues[Math.floor((hue + 15) / 30) % 12];
        bucket.weight += delta;
        bucket.x += Math.cos(angle) * delta;
        bucket.y += Math.sin(angle) * delta;
      }
      const dominant = hues.reduce((best, hue) => hue.weight > best.weight ? hue : best);
      if (dominant.weight < 4) return;
      const hue = (Math.atan2(dominant.y, dominant.x) * 180 / Math.PI + 360) % 360;
      const saturation = Math.min(38, 22 + dominant.weight / 16);
      figure.style.setProperty('--cor-cover-color', `hsl(${hue} ${saturation}% 88%)`);
    } catch {
      // A media CDN can disallow pixel access. Keep the neutral background.
    }
  }

  document.querySelectorAll('[data-cover-palette]').forEach(figure => {
    const img = figure.querySelector('img');
    if (!img) return;
    img.addEventListener('load', () => colorCover(figure, img));
    if (img.complete) colorCover(figure, img);
  });
})();
