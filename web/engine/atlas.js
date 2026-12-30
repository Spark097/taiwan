// 把一组 SVG 拼成一张大图给 deck.gl 的 IconLayer。画好之前 image 是 null，不耽误地图打开；画好后调用 ready()
// srcOf(name) 返回图片网址（可以是 Promise）
export function atlas(names, cell, cols, srcOf, ready = () => {}) {
  const out = { image: null, map: Object.fromEntries(names.map((name, i) =>
    [name, { x: i % cols * cell, y: Math.floor(i / cols) * cell, width: cell, height: cell, mask: false }])) };
  Promise.all(names.map(name => new Promise(done => {
    const img = new Image(cell, cell);
    img.onload = () => done(img);
    img.onerror = () => { console.warn('插画没有载入：' + name); done(null); };
    Promise.resolve(srcOf(name)).then(src => { img.src = src; }, img.onerror);
  }))).then(images => {
    const c = Object.assign(document.createElement('canvas'), { width: cols * cell, height: Math.ceil(names.length / cols) * cell }), g = c.getContext('2d');
    images.forEach((img, i) => img && g.drawImage(img, out.map[names[i]].x, out.map[names[i]].y, cell, cell));
    out.image = c;
    ready();
  });
  return out;
}

export const svgUrl = s => 'data:image/svg+xml,' + encodeURIComponent(s);
