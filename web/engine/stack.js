// 图层栈：一张图 = 底色（一种编码）+ 至多一种叠加符号（第二种编码）。
// 边界、轮廓、名称、选中框是"框架"，不算编码。叠加符号只能有一种，结构上就放不进第二种。
//
//   base      底色图层
//   overlay   { id, under: [], mid: [], over: [] } 叠加符号拆成三段，分别画在边界下、名称下、名称上
//   chrome    边界、轮廓、选中框
//   labels    名称
//   top       最上面的东西（如提示用的文字）
export function stack({ base, overlay = null, chrome = [], labels = [], top = [] }) {
  if (Array.isArray(overlay)) throw new Error('一张图只能叠一种符号');
  const o = overlay || {};
  return [base, ...(o.under || []), ...chrome, ...(o.mid || []), ...labels, ...(o.over || []), ...top].filter(Boolean);
}
