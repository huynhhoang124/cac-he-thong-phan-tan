"""Export trustmesh-ptit.html -> TrustMesh_PTIT.pptx (native shapes/text) via DOM geometry."""
import json, pathlib, re
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.dml import MSO_LINE

here = pathlib.Path(__file__).parent.resolve()
JS = r"""
() => {
  const out = [];
  document.querySelectorAll('section.s').forEach(sec => {
    const sr = sec.getBoundingClientRect();
    const items = [];
    const rel = r => ({x: r.left - sr.left, y: r.top - sr.top, w: r.width, h: r.height});
    const INL = ['B','SPAN','BR','I','SMALL'];
    function runs(node, out, cs0) {
      node.childNodes.forEach(n => {
        if (n.nodeType === 3) {
          const t = n.textContent.replace(/\s+/g, ' ');
          if (t) { const cs = getComputedStyle(n.parentElement); out.push({text: t, color: cs.color, size: parseFloat(cs.fontSize), bold: parseInt(cs.fontWeight) >= 600, italic: cs.fontStyle === 'italic', mono: /courier|consolas|mono/i.test(cs.fontFamily)}); }
        } else if (n.nodeType === 1) {
          if (n.tagName === 'BR') out.push({text: '\n'});
          else runs(n, out);
        }
      });
    }
    function walk(el) {
      if (el.tagName === 'IMG') { items.push({t: 'img', src: el.getAttribute('src'), ...rel(el.getBoundingClientRect())}); return; }
      const cs = getComputedStyle(el), r = el.getBoundingClientRect();
      if (el !== sec) {
        const hasBg = cs.backgroundColor !== 'rgba(0, 0, 0, 0)';
        const grad = cs.backgroundImage !== 'none';
        const bl = parseFloat(cs.borderLeftWidth) || 0, bt = parseFloat(cs.borderTopWidth) || 0;
        if (hasBg || grad || bl > 0 || bt > 0)
          items.push({t: 'box', ...rel(r), bg: hasBg ? cs.backgroundColor : null, grad: grad, radius: parseFloat(cs.borderTopLeftRadius) || 0,
                      bl, blc: cs.borderLeftColor, bls: cs.borderLeftStyle, bt, btc: cs.borderTopColor});
      }
      const kids = [...el.childNodes];
      const hasText = kids.some(n => n.nodeType === 3 && n.textContent.trim());
      if (hasText) {
        const rs = []; runs(el, rs);
        const lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.2;
        items.push({t: 'text', ...rel(r), align: cs.textAlign, lh, runs: rs, inline: cs.display.startsWith('inline'),
                    pad: [parseFloat(cs.paddingLeft)||0, parseFloat(cs.paddingTop)||0], vmid: cs.display==='flex' && cs.alignItems==='center' && cs.justifyContent==='center'});
        return;
      }
      kids.forEach(n => { if (n.nodeType === 1) walk(n); });
    }
    [...sec.children].forEach(walk);
    out.push({bg: getComputedStyle(sec).backgroundColor, items});
  });
  return out;
}
"""


def rgb(s):
    m = re.findall(r'[\d.]+', s)
    return RGBColor(int(float(m[0])), int(float(m[1])), int(float(m[2])))


def emu(px):
    return Emu(int(px * 9525))


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(channel='msedge')
        pg = b.new_page(viewport={'width': 1440, 'height': 810})
        pg.goto((here / 'trustmesh-ptit.html').as_uri())
        pg.wait_for_timeout(500)
        data = pg.evaluate(JS)
        b.close()

    prs = Presentation()
    prs.slide_width, prs.slide_height = emu(1440), emu(810)
    blank = prs.slide_layouts[6]
    GRAD = ['#d9202a', '#ea580c', '#2563eb', '#0f766e']
    for sd in data:
        s = prs.slides.add_slide(blank)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = rgb(sd['bg'])
        for it in sd['items']:
            t = it['t']
            if t == 'img':
                s.shapes.add_picture(str(here / it['src']), emu(it['x']), emu(it['y']), emu(it['w']), emu(it['h']))
            elif t == 'box':
                x, y, w, h = it['x'], it['y'], it['w'], it['h']
                if it['grad']:
                    seg = w / 4
                    for i, c in enumerate(GRAD):
                        sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, emu(x + i * seg), emu(y), emu(seg), emu(h))
                        sh.fill.solid(); sh.fill.fore_color.rgb = RGBColor.from_string(c[1:]); sh.line.fill.background()
                    continue
                rad = it['radius']
                shp = MSO_SHAPE.ROUNDED_RECTANGLE if rad > 0 else MSO_SHAPE.RECTANGLE
                if rad >= min(w, h) / 2 - 1 and rad > 0:
                    shp = MSO_SHAPE.ROUNDED_RECTANGLE
                sh = s.shapes.add_shape(shp, emu(x), emu(y), emu(w), emu(h))
                if rad > 0:
                    sh.adjustments[0] = min(0.5, rad / min(w, h))
                if it['bg']:
                    sh.fill.solid(); sh.fill.fore_color.rgb = rgb(it['bg'])
                else:
                    sh.fill.background()
                if it['bl'] > 0 and it['blc'] and 'rgba(0, 0, 0, 0)' not in it['blc']:
                    sh.line.color.rgb = rgb(it['blc']); sh.line.width = emu(max(it['bl'], 1))
                    if it['bls'] == 'dashed': sh.line.dash_style = MSO_LINE.DASH
                else:
                    sh.line.fill.background()
                sh.shadow.inherit = False
                if it['bt'] > it['bl'] + 1:
                    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, emu(x + 10), emu(y), emu(w - 20), emu(it['bt']))
                    bar.fill.solid(); bar.fill.fore_color.rgb = rgb(it['btc']); bar.line.fill.background(); bar.shadow.inherit = False
            elif t == 'text':
                runs = it['runs']
                if not runs: continue
                slack = 8
                tb = s.shapes.add_textbox(emu(it['x']), emu(it['y']), emu(it['w'] + slack), emu(it['h']))
                tf = tb.text_frame
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
                tf.word_wrap = not it['inline']
                tf.auto_size = MSO_AUTO_SIZE.NONE
                tf.vertical_anchor = MSO_ANCHOR.MIDDLE if it.get('vmid') else MSO_ANCHOR.TOP
                al = PP_ALIGN.CENTER if it.get('vmid') else {'center': PP_ALIGN.CENTER, 'right': PP_ALIGN.RIGHT, 'end': PP_ALIGN.RIGHT}.get(it['align'], PP_ALIGN.LEFT)
                para = tf.paragraphs[0]
                para.alignment = al
                para.line_spacing = Pt(it['lh'] * 0.75)
                first = True
                # strip leading/trailing spaces per line
                for r_ in runs:
                    if r_['text'] == '\n':
                        para = tf.add_paragraph(); para.alignment = al; para.line_spacing = Pt(it['lh'] * 0.75); first = True
                        continue
                    txt = r_['text']
                    if first: txt = txt.lstrip();
                    if not txt: continue
                    first = False
                    run = para.add_run(); run.text = txt
                    f = run.font
                    f.size = Pt(r_['size'] * 0.75); f.bold = r_['bold']; f.italic = r_['italic']
                    f.name = 'Courier New' if r_['mono'] else 'Arial'
                    f.color.rgb = rgb(r_['color'])
    out = here / 'TrustMesh_PTIT.pptx'
    prs.save(str(out))
    print('saved', len(data), 'slides')


main()
