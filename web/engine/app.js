// 载入一个内容包并启动：packs/<名称>/pack.js 提供
//   title     标题
//   map       取景、缩放、底图（见 view.js 的 createView）
//   data      要载入的资料档名（packs/<名称>/data/<名>.json）
//   start(view, data, base)  建图层、面板，开始互动
import * as maplibregl from '../vendor/maplibre-gl.mjs';
import { $, createView } from './view.js';

export async function boot(name) {
  const base = `packs/${name}/`;
  try {
    const pack = await import(`../${base}pack.js`);
    document.title = pack.title;
    $('title').querySelector('h1').textContent = pack.title;
    document.head.append(Object.assign(document.createElement('link'), { rel: 'stylesheet', href: base + 'pack.css' }));
    const view = createView({ maplibregl, map: { ...pack.map, basemap: base + pack.map.basemap } });
    const data = await Promise.all(pack.data.map(async n => {
      const res = await fetch(`${base}data/${n}.json`);
      if (!res.ok) throw new Error(`${n}.json: HTTP ${res.status}`);
      return res.json();
    }));
    pack.start(view, data, base);
    $('msg').remove();
  } catch (e) {
    console.error(e);
    $('msg').textContent = '资料载入失败：' + e.message;
  }
}
