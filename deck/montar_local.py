"""Monta deck/local/index.html: os slides do deck navegáveis offline.

    uv run python deck/montar_local.py
    xdg-open deck/local/index.html

Setas ou espaço: navegar · N: notas do apresentador · F: tela cheia
"""

import json
from html import escape
import re
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
UPLOAD = RAIZ.parent / "imagens" / "upload"
SAIDA = RAIZ / "local"

# id do asset no artifact -> arquivo local
ASSETS = {
    "3a384dfb3935d59a3d0592a6aff0b20b": "estadio.jpg",
    "dc3e4e63dfa0a4454aa093a9599141e1": "prova-naruto.jpg",
    "a6a37cdbf58653e7c457ebc97df80960": "examinadores.jpg",
    "ffcb1e5d1c84173085ebf2b060e43579": "guizos.jpg",
    "56ee23735cee7c3d51afac1314dffb7f": "pergaminho.png",
    "404225c3aa03b7f22384b121ea83d4dc": "v1-avaliacao.png",
    "5d26922c210564f2a7919bb516a6daf4": "fiscais-monitores.jpg",
    "5c7525afafb65894ebc5786de3a41e61": "t-v1-7310.png",
    "7267d617608b77a2eadd23b20bccbde0": "invasao.jpg",
    "bb85e3f19b3890ca93d55af020b3b9d5": "g-v2-genjutsu.png",
    "d097c04340860d357fd3b8ace98f6789": "v2-juiz.png",
    "ecefad7879bd33c13ae7f06d1e8e974a": "shikamaru.jpg",
    "1f2b644b87321608f89843f61d504c60": "t-v1-5530.png",
    "15618d30772cfacc17cd6cc2a1656541": "t-v3-5530.png",
    "007ac3d8ecadb6f1ac9fb5dc387c3cc4": "clones.jpg",
    "220e51572124be5d31be6df9b33895d0": "konoha.jpg",
    "50ec245b7cdd25a80041bfc16bd88ee3": "njnaruto.ttf",
    "86cb2d2a53e950979737a9099f0579b1": "rv-fila.png",
    "4a3f662080b9e3105280ee3132c482ec": "rv-item.png",
    "858fdaeb6257d4230addb0095eaa6615": "hokage.jpg",
    "7185845e6700508400b25a7683bbc4cd": "hokage2.jpg",
    "8e42f9f7ca5f8d973549ffeec8722d3a": "v1-avaliacao.png",
    "8d8d8e3271ad065121a881760c6146af": "t-v1-7310.png",
    "ff04a1d97b62e79966a040d207fe5f90": "t-v1-7310-detalhe.png",
    "1afb77c1058e0f7cac07611603a48f82": "casca-noite.jpg",
    "d680da6d64e616b909ca312878912a5a": "casca2.jpg",
    "d497aec7bab4648f69cb1d2adb7e33cf": "obrigado3.png",
    "7f08fc2d797fb84d8319c257a0cd4872": "casca.jpg",
    "90f5bdb236e57b578a0820acb03932ed": "obrigado2.png",
    "99e29102c7adf40a5c8bfa0be3ac5341": "madeira.jpg",
    "8fd26f2bfa40b2844f096bd1991ff4ff": "obrigado.png",
    "12bd5c1ec0785e95e7ea210cb676a321": "shuriken1.png",
    "e9cfaa96cab2fa6cd16f4d3b40006d69": "shuriken2.png",
    "f7d425d81e88d81fc4d29c1c854cd353": "shuriken3.png",
    "8f401b89153409733c7402fe02348256": "qr-linkedin.png",
    "d474077712aeb9309d59942ddde0304a": "tex-pass1.png",
    "0c77debd03ceb819700aa8464c3d642a": "tex-passat5.png",
    "f5b6a70e4cc4d9af0eb453fa783163cb": "tex-passhat5.png",
    "6c7e11ba3601c1c4a5edfe7a6f3070b5": "t5530-v1.png",
    "39b8ec594960d8b5bef9e63e72e9caab": "t5530-v2.png",
    "e1f842f9d281d93aaa02a1a357769d8a": "t5530-v3.png",
    "e13a7169d1db38bde88b103b2efd0cfd": "barreira.jpg",
    "475a8b07e3f0ba1d02a1f3c287051bc7": "pg-tools-cfg.png",
    "936713bd8e1f10b4f9cf20c8417a88af": "pg-tools-cfg1.png",
    "fb2697024d97e671e13f6c8acc4e6872": "pgB-4-submit.png",
    "d61d13b6606d14f7e2e1c888087aa8cc": "pgB-5-resp.png",
    "a46ae15e701d3990a3de620b1d687fc7": "pg-chain.png",
    "143e6c58890db9fa66352d2590e0d58a": "academia-blur3.jpg",
    "0a7e3c85cc4264551f9772f1f117e86a": "pgB-1-endpoint.png",
    "615b0a6a5de7bcff7bbd5f0ca5e2a21c": "pgB-2-load.png",
    "ffd457ac0c7ef4895c12f67924ed4f49": "pgB-3-vars.png",
    "52d080e665693875e1cec1e9f047d1f9": "pgB-4-resp.png",
    "48c8f17d3cf20df86d3a5206bf2ebebe": "pgA-main.png",
    "50b817c06b7d1d8b3e47c34b33b75838": "pgA-vars.png",
    "f241aa3649cd5dc6c811554d8af62e57": "academia-blur.jpg",
    "7ba8fe8bc69e442e84d6ba5d0baa71b8": "academia-blur2.jpg",
    "267a3179bbc264f85f6458dc5268c667": "v2-elisa-veneno.png",
    "f3d6e9c73247c91179404229638ce328": "v2-juiz-medio.png",
    "a973ffdd13569558bb60447b17db51d7": "t-v2-carla-evidencia.png",
    "829d9ad496fba2cb5570c786c1f8604f": "t-v2-bruno-evidencia.png",
    "c6ab64ff7a283b7c6b6a41e8739ec9aa": "t-v1-5530.png",
    "cbe8f0ea840bf64ce8d57821f959622a": "t-v3-5530.png",
    "2de9a51be43c8835c49ebf24049d10ea": "g-v2-genjutsu.png",
    "83aa8fbb42251aa2dc472cfa02e653f1": "v2-juiz.png",
    "f70577156aab6b0e08f34b09e27d1f1c": "reg-prompt.png",
    "6a0a16b06e18fd4916ea5c1e451dffee": "reg-agente-ui.png",
    "86740db9538086a1706c78154061d2fb": "reg-modelo-params.png",
    "08aa5a9d2ce4756bd1cf155f19c8cf2f": "reg-modelo-mlmodel.png",
    "af9c37d6abd7ec69f939c1c74bac4b1c": "reg-agentes.png",
    "7f29f0a80ea8c6a779dc69e12cd1f930": "reg-judges.png",
    "3d7514bf58b5380abe75c8b7e5029c52": "reg-gateway.png",
    "138b8c01357cdb038ae8447c4e184a75": "pg-v3.png",
}
EXTRA = RAIZ.parent / "imagens" / "mlflow"  # recortes de trace ficam aqui

CSS = """
* { margin: 0; box-sizing: border-box }
html, body { background: #0b0a0f; height: 100%; overflow: hidden; font: 32px/1.2 sans-serif }
#palco { position: absolute; left: 50%; top: 50%; width: 1920px; height: 1080px; transform-origin: center }
#palco > section { position: absolute; inset: 0; width: 1920px; height: 1080px; overflow: hidden; isolation: isolate }
#palco > section:not(.atual) { display: none !important }
aside { display: none }
h1 { font-size: 96px; font-weight: 600 } h2 { font-size: 64px; font-weight: 600 } h3 { font-size: 44px; font-weight: 600 }
x-icon { display: block }
table { border-collapse: collapse }

[data-build-in] { transition: opacity .55s ease, transform .55s cubic-bezier(.2,.7,.2,1) }
.pre[data-build-in] { opacity: 0 !important }
.pre[data-build-in^="rise"] { transform: translateY(48px) }
.pre[data-build-in^="drop"] { transform: translateY(-48px) }
.pre[data-build-in^="left"] { transform: translateX(-90px) }
.pre[data-build-in^="right"] { transform: translateX(90px) }
.pre[data-build-in^="scale"], .pre[data-build-in^="pop"] { transform: scale(.82) }
#notas { position: fixed; left: 0; right: 0; bottom: 0; max-height: 40%; overflow: auto; background: #1d1b24ee; color: #f4ecdc;
  font: 18px/1.5 sans-serif; padding: 16px 24px; white-space: pre-wrap; display: none }
#notas a { color: #f08a4b }
#num { position: fixed; right: 16px; bottom: 12px; color: #8a90a0; font: 14px sans-serif }
"""

JS = r"""
const ss = [...document.querySelectorAll('#palco > section')];
ss.forEach(s => { for (const c of s.children) { if (getComputedStyle(c).position !== 'absolute') break; c.style.zIndex = '-1'; } });
let i = Math.max(0, Math.min(ss.length - 1, (parseInt(location.hash.slice(1)) || 1) - 1));
const notas = document.getElementById('notas'), num = document.getElementById('num');
let timers = [], pendentes = [];   // passos de clique ainda nao revelados (grupos de elementos)

function agrupar(slide) {
  // grupos por "order N"; sem order, cada elemento vira o proximo passo, em ordem de documento
  const els = [...slide.querySelectorAll('[data-build-in]')]; const mapa = new Map(); let seq = 100;
  els.forEach(e => {
    const m = /order\s+(\d+)/.exec(e.dataset.buildIn); const k = m ? +m[1] : (seq++);
    const auto = /\bauto\b/.test(e.dataset.buildIn);
    if (!mapa.has(k)) mapa.set(k, { auto, els: [] }); mapa.get(k).els.push(e);
  });
  return [...mapa.entries()].sort((a, b) => a[0] - b[0]).map(x => x[1]);
}
function revela(g) { g.els.forEach(e => e.classList.remove('pre')); }
function reiniciaSlide(slide) {
  timers.forEach(clearTimeout); timers = [];
  const grupos = agrupar(slide);
  grupos.forEach(g => g.els.forEach(e => e.classList.add('pre')));
  pendentes = [];
  let t = 600;
  grupos.forEach(g => {
    if (g.auto) { timers.push(setTimeout(() => revela(g), t)); t += 520; }
    else pendentes.push(g);
  });
  // embeds (x-embed virou iframe): recarrega para a animacao comecar do zero
  slide.querySelectorAll('iframe[srcdoc]').forEach(f => { const d = f.getAttribute('srcdoc'); f.removeAttribute('srcdoc'); setTimeout(() => f.setAttribute('srcdoc', d), 50); });
}
function mostra() {
  ss.forEach((s, k) => s.classList.toggle('atual', k === i));
  const a = ss[i].querySelector('aside');
  notas.innerHTML = a ? a.innerHTML.replace(/(https?:\/\/[^\s<]+)/g, '<a href="$1" target="_blank">$1</a>') : '';
  num.textContent = (i + 1) + ' / ' + ss.length;
  history.replaceState(null, '', '#' + (i + 1));
  reiniciaSlide(ss[i]);
}
function avanca() {
  if (pendentes.length) { revela(pendentes.shift()); return; }   // primeiro os builds por clique
  i = Math.min(ss.length - 1, i + 1); mostra();
}
function volta() { i = Math.max(0, i - 1); mostra(); }
function escala() {
  const k = Math.min(innerWidth / 1920, innerHeight / 1080);
  document.getElementById('palco').style.transform = `translate(-50%, -50%) scale(${k})`;
}
addEventListener('resize', escala);
addEventListener('keydown', e => {
  if (['ArrowRight', 'PageDown', ' '].includes(e.key)) avanca();
  else if (['ArrowLeft', 'PageUp'].includes(e.key)) volta();
  else if (e.key === 'r' || e.key === 'R') reiniciaSlide(ss[i]);
  else if (e.key === 'n' || e.key === 'N') notas.style.display = notas.style.display === 'block' ? 'none' : 'block';
  else if (e.key === 'f' || e.key === 'F') document.documentElement.requestFullscreen?.();
  else return;
  e.preventDefault();
});
document.addEventListener('click', e => { if (!e.target.closest('a') && !e.target.closest('#notas')) avanca(); });
escala(); mostra();
"""


def main():
    deck = json.loads((RAIZ / "project" / "deck.json").read_text())
    SAIDA.mkdir(exist_ok=True)
    (SAIDA / "assets").mkdir(exist_ok=True)

    faltando = set()

    def troca(m):
        nome = ASSETS.get(m.group(1))
        if not nome:
            faltando.add(m.group(1))
            return m.group(0)
        origem = UPLOAD / nome if (UPLOAD / nome).exists() else EXTRA / nome
        shutil.copy2(origem, SAIDA / "assets" / nome)
        return "assets/" + nome

    slides = []
    for sid in deck["order"]:
        html = (RAIZ / "project" / "slides" / f"{sid}.html").read_text()
        html = re.sub(r"/_blob/([0-9a-f]{32})", troca, html)
        # <x-embed> do Slides = iframe sandbox; aqui vira iframe srcdoc
        html = re.sub(
            r'<x-embed([^>]*)style="([^"]*)"([^>]*)>(.*?)</x-embed>',
            lambda e: f'<iframe sandbox="allow-scripts" style="{e.group(2)};border:0;background:transparent;pointer-events:none" srcdoc="{escape(e.group(4), quote=True)}"></iframe>',
            html, flags=re.S)
        slides.append(html)

    fontes = "".join(
        f'<link rel="stylesheet" href="{f["href"]}">' for f in deck["faces"].values() if "href" in f
    )
    face = "@font-face { font-family: 'Ninja Naruto'; src: url(assets/njnaruto.ttf) }"
    shutil.copy2(UPLOAD / "njnaruto.ttf", SAIDA / "assets" / "njnaruto.ttf")

    pagina = (
        f"<!doctype html><html lang=pt-BR><head><meta charset=utf-8><title>{deck['title']}</title>"
        f"{fontes}<style>{face}{CSS}</style></head><body>"
        f"<div id=palco>{''.join(slides)}</div><div id=notas></div><div id=num></div>"
        f"<script>{JS}</script></body></html>"
    )
    (SAIDA / "index.html").write_text(pagina)
    print(f"ok: {SAIDA / 'index.html'} ({len(slides)} slides)")
    if faltando:
        print("assets sem arquivo local:", ", ".join(sorted(faltando)))


if __name__ == "__main__":
    main()
