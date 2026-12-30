// 画面：地图（MapLibre 底图 + deck.gl 叠加）、窄屏的上栏与下方抽屉、提示框、防挤。
// 面板容器在 index.html：#title #era #legend #left(#events #pin) #tip #tour #credit #top #dock

export const $ = id => document.getElementById(id);
export const esc = s => String(s).replace(/[&<>"]/g, c => '&#' + c.charCodeAt(0) + ';');

// map: { home: { desk, phone }（取景范围）, padding（宽屏取景时让开面板）, zoom: [最小, 最大], basemap（周边陆地 GeoJSON 网址）, colors }
export function createView({ maplibregl, map: opt }) {
  const phone = matchMedia('(max-width:700px)');

  // 窄屏：面板搬进上栏和下方抽屉，地图只占两者之间，不被盖住
  function place() {
    if (phone.matches) { $('top').append($('title'), $('era')); $('dock').append($('tour'), $('legend'), $('left'), $('credit')); }
    else document.body.append($('title'), $('legend'), $('left'), $('era'), $('tour'), $('credit'));
    edges();
  }
  function edges() {
    const edge = (name, box) => document.body.style.setProperty(name, phone.matches ? box.offsetHeight + 'px' : '0px');
    edge('--top', $('top')); edge('--dock', $('dock'));
  }
  place();

  const home = () => phone.matches ? opt.home.phone : opt.home.desk;
  const homeFit = () => ({ padding: phone.matches ? 12 : opt.padding });
  const c = { sea: '#0b1a2b', land: '#262b32', coast: '#3f4854', ...opt.colors };
  const map = new maplibregl.Map({
    container: 'map', attributionControl: false, bounds: home(), fitBoundsOptions: homeFit(), minZoom: opt.zoom[0], maxZoom: opt.zoom[1],
    style: {
      version: 8,
      sources: { land: { type: 'geojson', data: opt.basemap } },
      layers: [
        { id: 'sea', type: 'background', paint: { 'background-color': c.sea } },
        { id: 'land', type: 'fill', source: 'land', paint: { 'fill-color': c.land } },
        { id: 'coast', type: 'line', source: 'land', paint: { 'line-color': c.coast, 'line-width': 1 } }]
    }
  });
  map.dragRotate.disable();
  map.touchZoomRotate.disableRotation();
  const resized = new ResizeObserver(() => { edges(); map.resize(); });
  resized.observe($('dock')); resized.observe($('top'));
  phone.addEventListener('change', place);

  const overlay = new deck.MapLibreOverlay({ interleaved: false, layers: [] });
  map.addControl(overlay);

  const goHome = (duration = 900) => map.fitBounds(home(), { ...homeFit(), duration });
  // 移镜头时让开面板
  const roomy = (extra = {}) => ({ duration: 900, ...extra, padding: phone.matches ? 24 : { left: 340, right: 260, top: 185, bottom: 100 } });
  const metersPerPixel = () => 156543.03 / 2 * Math.cos(map.getCenter().lat * Math.PI / 180) / 2 ** map.getZoom();

  // 名称挤在一起时，只留排在前面的，继续放大会全部出现
  function uncrowded(list, w, h = 16) {
    const kept = [];
    for (const d of list) {
      const { x, y } = map.project(d.position);
      if (kept.every(k => Math.abs(k.x - x) > w || Math.abs(k.y - y) > h)) kept.push({ x, y, d });
    }
    return kept.map(k => k.d);
  }
  const lines = (id, data, color, width) => new deck.PathLayer({
    id, data, getPath: d => d, getColor: color, widthUnits: 'pixels', getWidth: width, capRounded: true, jointRounded: true, pickable: false
  });
  const text = (id, data, size, extra = {}) => new deck.TextLayer({
    id, data, getPosition: d => d.position, getText: d => d.text, getSize: size, characterSet: 'auto',
    fontFamily: 'system-ui, "PingFang TC", "Noto Sans TC", "Noto Sans CJK TC", "Microsoft JhengHei", sans-serif',
    fontWeight: 600, getColor: [255, 255, 255], fontSettings: { sdf: true, fontSize: 48, buffer: 8 },
    outlineWidth: 5, outlineColor: [0, 0, 0, 255], pickable: false, ...extra
  });
  // 提示框跟着游标，靠右边时翻到左边
  function placeTip(tip, x, y) {
    const w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = (x + 16 + w > innerWidth ? Math.max(4, x - w - 12) : x + 16) + 'px';
    tip.style.top = Math.max(4, Math.min(y + 12, innerHeight - h - 8)) + 'px';
  }

  return { map, overlay, phone, goHome, roomy, metersPerPixel, uncrowded, lines, text, placeTip };
}

// 窄屏的下方抽屉：几页面板一次只开一页，可以收起。
//   tabs() → [[页名, 标签]]；settle(dock) 在重画前修正当前页；pick(新页, 旧页) 换页时的额外动作，返回 true 表示它自己会重画
export function createDock(phone, { tabs, settle = () => {}, pick = () => false }) {
  const dock = { tab: 'legend', open: true, draw };
  function draw() {
    if (!phone.matches) return;
    settle(dock);
    const box = $('dock'), list = tabs();
    if (!list.some(([k]) => k === dock.tab)) dock.tab = list[0][0];
    Object.assign(box.dataset, { tab: dock.tab, open: dock.open });
    box.firstElementChild.innerHTML = list.map(([k, v]) => `<button data-tab="${k}" aria-pressed="${dock.open && k === dock.tab}">${esc(v)}</button>`).join('')
      + `<button class="x" data-tab="" aria-label="${dock.open ? '收起面板' : '展开面板'}">${dock.open ? '▾' : '▴'}</button>`;
    box.firstElementChild.querySelectorAll('button').forEach(b => b.onclick = () => {
      const k = b.dataset.tab, was = dock.tab;
      if (!k || (k === was && dock.open)) { dock.open = !dock.open; return draw(); }
      Object.assign(dock, { tab: k, open: true });
      if (!pick(k, was)) draw();
    });
  }
  return dock;
}
