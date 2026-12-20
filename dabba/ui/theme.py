"""Dabba's look: a pink table in hard afternoon sun, enamel plates, matchbox-label cards.

Shrikhand (display) and Anek Latin (text, variable width) were both drawn in India and ship with the app under the SIL Open
Font Licence. Every shadow falls the same way, down and to the right, because there is one sun.
"""
from __future__ import annotations

import streamlit as st

GROUNDS = {  # card colours, one per cuisine family: background, text
    "haldi": ("#FFB21A", "#3A0A2A"), "leaf": ("#006B47", "#FFF6E4"), "blue": ("#1C3FAA", "#FFF6E4"), "chilli": ("#D92B1A", "#FFF6E4"),
    "sky": ("#9ED8EE", "#3A0A2A"), "plum": ("#5A1546", "#FFE3EA"), "rice": ("#FFFBF5", "#3A0A2A"),
}
CUISINE_GROUND = {
    "Indian": "haldi", "Italian": "chilli", "Greek": "blue", "Middle Eastern": "leaf", "Moroccan": "plum", "Mexican": "leaf", "Chinese": "chilli",
    "Japanese": "sky", "Thai": "plum", "Korean": "blue", "West African": "haldi", "British": "sky", "French": "blue", "American": "chilli",
    "Australian": "leaf", "Egyptian": "haldi",
}

CSS = """
@font-face{font-family:'Shrikhand';src:url('app/static/fonts/Shrikhand.woff2') format('woff2');font-display:swap}
@font-face{font-family:'Anek';src:url('app/static/fonts/AnekLatin.woff2') format('woff2');font-weight:100 800;font-stretch:75% 125%;font-display:swap}
:root{--table:#FFC7D3;--ink:#3A0A2A;--soft:#7A3A5E;--chilli:#D92B1A;--haldi:#FFB21A;--leaf:#006B47;--blue:#1C3FAA;--sky:#9ED8EE;--rice:#FFFBF5;
  --shade:rgba(110,8,52,.26);--show:'Shrikhand',Georgia,serif;--text:'Anek',system-ui,sans-serif;--out:cubic-bezier(.2,.8,.2,1)}
html,body,.stApp{background:var(--table)!important}
.stApp{color:var(--ink);font-family:var(--text);font-size:1.06rem}
.stApp::before{content:"";position:fixed;inset:0;pointer-events:none;background:
  linear-gradient(116deg,transparent 0 13%,rgba(255,255,255,.30) 13% 27%,transparent 27% 30%,rgba(255,255,255,.30) 30% 45%,transparent 45% 62%,rgba(255,255,255,.18) 62% 69%,transparent 69% 71%,rgba(255,255,255,.18) 71% 79%,transparent 79%)}
header[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"],#MainMenu,footer,[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"]{display:none!important}
[data-testid="stMainBlockContainer"]{max-width:1320px;padding:1.1rem 2.4rem 7rem!important}
[data-testid="stVerticalBlock"]{gap:.9rem}
::selection{background:var(--haldi);color:var(--ink)}
*{scrollbar-width:thin;scrollbar-color:rgba(110,8,52,.4) transparent}
[data-testid="stElementContainer"]:has(>[data-testid="stMarkdown"] style:only-child),[data-testid="stElementContainer"]:has(.unseen){position:absolute!important;height:0!important;overflow:hidden}
.stage{font-family:var(--text);color:var(--ink);line-height:1.32}
.stage *{box-sizing:border-box}
.stage button{font:inherit;color:inherit;background:none;border:0;padding:0;margin:0;text-align:inherit;cursor:pointer}
.stage button:focus-visible,.stage a:focus-visible{outline:4px solid var(--blue);outline-offset:3px;border-radius:8px}
.stage canvas{display:block;width:100%;aspect-ratio:1}
.stage h1,.stage h2{font-family:var(--show);font-weight:400;color:var(--chilli);margin:0;padding:0;letter-spacing:-.005em;text-wrap:balance}
.stage h1{margin-top:1.5rem;font-size:clamp(3rem,6.5vw,6.3rem);line-height:.94}
.stage h2{font-size:clamp(1.9rem,3.4vw,3rem);line-height:1}
.stage h3{font:800 1.25rem/1.12 var(--text);font-stretch:88%;margin:0;padding:0;color:inherit;letter-spacing:-.005em}
.stage p{margin:0;font-size:1.12rem;max-width:62ch;text-wrap:pretty}
.stage .lead{font-size:1.28rem;line-height:1.35;max-width:34ch;margin-top:1rem}

/* masthead */
.mast{display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:.2rem 0 .6rem}
.mast .logo{font:400 2.3rem/1 var(--show);color:var(--chilli);display:flex;align-items:center;gap:.55rem}
.mast .logo svg{width:34px;height:44px;overflow:visible}
.mast nav{display:flex;gap:.2rem;background:var(--rice);border-radius:99px;padding:.3rem;box-shadow:4px 6px 0 var(--shade)}
.mast nav button{padding:.5rem 1.15rem;border-radius:99px;font-weight:700;font-stretch:94%;transition:background .15s}
.mast nav button:hover{background:#FFE3EA}
.mast nav button[aria-current]{background:var(--ink);color:var(--rice)}
.mast .helper{display:flex;align-items:center;gap:.5rem;font-weight:700;padding:.55rem .95rem;border-radius:99px;border:2px solid var(--ink)}
.mast .helper:hover{background:var(--rice)}
.mast .helper i{width:.7rem;height:.7rem;border-radius:50%;background:transparent;border:2px solid var(--ink)}
.mast .helper.on i{background:#00A368;border-color:#00A368}

/* buttons drawn by us */
.btn{display:inline-flex!important;align-items:center;gap:.5rem;font:800 1.08rem/1 var(--text)!important;background:var(--ink)!important;color:var(--rice)!important;padding:1rem 1.5rem!important;border-radius:99px!important;box-shadow:5px 7px 0 var(--shade);transition:transform .16s var(--out),box-shadow .16s var(--out)}
.btn:hover{transform:translate(-2px,-3px);box-shadow:8px 11px 0 var(--shade)}
.btn:active,.pressed.btn{transform:translate(4px,5px);box-shadow:1px 2px 0 var(--shade)}
.btn.red{background:var(--chilli)!important}
.btn.ghost{background:transparent!important;color:var(--ink)!important;border:2px solid var(--ink)!important;box-shadow:none;padding:.9rem 1.35rem!important}
.btn.ghost:hover{background:var(--rice)!important}
.btn.small{font-size:.95rem!important;padding:.65rem 1rem!important}

/* the dish on the table */
.feature{position:relative;margin:-1rem -6rem 0 0}
.feature button{display:block;width:100%}
.feature canvas{transition:transform .5s var(--out)}
.feature button:hover canvas{transform:rotate(-5deg) scale(1.015)}
.label{position:absolute;left:0;bottom:6%;background:var(--haldi);padding:.95rem 1.2rem 1rem;max-width:19rem;border-radius:5px;box-shadow:6px 9px 0 var(--shade);transform:rotate(-2.5deg)}
.label::after{content:"";position:absolute;inset:5px;border:1.5px solid currentColor;border-radius:2px;opacity:.45;pointer-events:none}
.label>b{display:block;font:400 1.65rem/1.02 var(--show)}
.label>span{display:block;font-weight:600;margin-top:.35rem;line-height:1.2}
.acts{display:flex;flex-wrap:wrap;gap:.8rem;margin-top:1.5rem;align-items:center}

/* shelf */
.shelf{display:grid;grid-template-columns:repeat(auto-fill,minmax(132px,1fr));gap:1rem .9rem;margin-top:1.1rem}
.jar{position:relative;display:flex!important;flex-direction:column;align-items:center;text-align:center!important;padding:.5rem .4rem .7rem!important;border-radius:16px;transition:background .15s}
.jar:hover{background:rgba(255,251,245,.65)}
.jar canvas{width:112px;height:112px;transition:transform .3s var(--out)}
.jar:hover canvas{transform:translateY(-4px)}
.jar b{font-weight:800;font-stretch:92%;line-height:1.1;margin-top:.15rem}
.jar small{font-size:.95rem;color:var(--soft);font-weight:600}
.jar .due{position:absolute;top:.1rem;right:.35rem;font:800 .9rem/1 var(--text);padding:.36rem .55rem;border-radius:99px;background:var(--rice)}
.jar .due.now{background:var(--chilli);color:#fff}.jar .due.soon{background:var(--haldi)}.jar .due.gone{background:var(--ink);color:var(--rice)}
.shelfline{height:14px;border-radius:4px;background:#A8345F;box-shadow:0 9px 0 var(--shade);margin:.2rem 0 1.4rem}

/* spice tin */
.spices{display:flex;align-items:center;gap:2.6rem;margin:1.2rem 0}.spices>div:last-child{flex:1;min-width:0}
.masala{position:relative;width:270px;height:270px;border-radius:50%;flex:none;background:radial-gradient(circle at 34% 28%,#fff,#B9C2CA 72%);box-shadow:14px 19px 0 var(--shade),inset 0 0 0 9px #D9DFE4,inset 0 0 0 12px #8D969F}
.masala button{position:absolute;width:76px;height:76px;margin:-38px 0 0 -38px;border-radius:50%;background:#7E8790;box-shadow:inset 5px 7px 0 rgba(0,0,0,.28),0 0 0 4px #DCE2E7,3px 5px 0 4px rgba(40,50,60,.35);transition:transform .2s var(--out)}
.masala button:hover{transform:scale(1.07)}
.masala button[aria-pressed=true]{background:var(--c);box-shadow:inset -5px -7px 0 rgba(0,0,0,.14),inset 6px 7px 0 rgba(255,255,255,.22),0 0 0 4px #DCE2E7,3px 5px 0 4px rgba(40,50,60,.35)}
.spicelist{display:flex;flex-wrap:wrap;gap:.45rem;max-width:44rem;margin-top:.8rem}
.spicelist button{padding:.45rem .85rem;border-radius:99px;border:2px solid var(--ink);font-weight:700}
.spicelist button[aria-pressed=true]{background:var(--ink);color:var(--rice)}

/* matchbox cards */
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(258px,1fr));gap:5.2rem 1.5rem;padding:4.4rem 0 1.4rem}
.stage .card{position:relative;display:flex!important;flex-direction:column;padding:8.6rem 1.25rem 1.2rem!important;border-radius:7px;background:var(--g);color:var(--t)!important;box-shadow:8px 11px 0 var(--shade);transition:transform .22s var(--out),box-shadow .22s var(--out);min-height:18.6rem}
.card::after{content:"";position:absolute;inset:7px;border:1.5px solid currentColor;border-radius:3px;opacity:.42;pointer-events:none}
.card:hover{transform:translate(-3px,-5px);box-shadow:13px 18px 0 var(--shade)}
.card .art{position:absolute;left:50%;top:-4.6rem;width:13.2rem;transform:translateX(-50%);transition:transform .45s var(--out)}
.card:hover .art{transform:translateX(-50%) rotate(-6deg)}
.card .nm{font:400 1.42rem/1.04 var(--show);text-wrap:balance}
.card .meta{font-weight:700;font-stretch:90%;margin-top:.4rem;opacity:.92}
.card .use{margin-top:auto;padding-top:.8rem;font-weight:600;line-height:1.22;font-size:1.02rem}
.card .use b{font-weight:800}
.card .ai{position:absolute;right:.9rem;top:.9rem;font-weight:800;font-size:.9rem}

/* tiffin */
.rack{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(230px,1fr);gap:1.8rem;overflow-x:auto;padding:1rem 1rem 2.4rem 0;scroll-snap-type:x proximity}
.tiffin{scroll-snap-align:start;position:relative;display:flex;flex-direction:column;align-items:center}
.tiffin .day{font:400 1.75rem/1 var(--show);color:var(--chilli)}
.tiffin .sum{font-weight:700;color:var(--soft);margin:.25rem 0 .7rem}
.handle{width:118px;height:56px;border:13px solid #C6CED5;border-bottom:0;border-radius:60px 60px 0 0;filter:drop-shadow(9px 11px 0 var(--shade));position:relative}
.handle::after{content:"";position:absolute;left:8px;right:8px;top:-17px;height:21px;border-radius:12px;background:var(--chilli)}
.stack{position:relative;width:100%;display:flex;flex-direction:column;align-items:center;gap:.1rem}
.stack::before{content:"";position:absolute;top:-6px;bottom:34px;left:50%;width:118px;transform:translateX(-50%);border:solid #C6CED5;border-width:0 13px;filter:drop-shadow(9px 4px 0 var(--shade))}
.tin{position:relative;width:100%;max-width:262px;display:flex;flex-direction:column;align-items:center}
.tin>.open{width:100%;display:block;transition:transform .3s var(--out)}
.tin>.open:hover{transform:scale(1.035)}
.tin .cap{position:relative;margin-top:-2.3rem;background:var(--g);color:var(--t);padding:.6rem .8rem .65rem;border-radius:5px;box-shadow:4px 6px 0 var(--shade);width:88%;text-align:center;min-height:6.1rem;display:flex;flex-direction:column;justify-content:center}
.tin .cap b{font:800 1.08rem/1.08 var(--text);font-stretch:86%;text-wrap:balance}
.tin .cap span{font-weight:600;font-size:.95rem;margin-top:.15rem}
.tin .chg{position:absolute;right:.1rem;top:.6rem;width:2.75rem;height:2.75rem;border-radius:50%;background:var(--rice);box-shadow:3px 4px 0 var(--shade);display:grid;place-items:center;text-align:center}
.tin .chg:hover{background:var(--haldi)}
.tin .chg svg{width:20px;height:20px}
.tin.empty .open{aspect-ratio:1;border-radius:50%;margin:.5rem;width:90%;border:4px dashed var(--soft);display:grid;place-items:center;text-align:center;padding:2rem;font-weight:700}
.tin.eaten canvas{filter:grayscale(1) opacity(.45)}

/* facts and lists */
.facts{display:flex;flex-wrap:wrap;gap:1rem 2.6rem;margin:1.4rem 0 .6rem}
.facts div{max-width:15rem}
.facts b{display:block;font:400 2.7rem/1 var(--show);color:var(--blue)}
.facts span{font-weight:600;line-height:1.2;display:block;margin-top:.25rem}
.list{background:var(--rice);border-radius:7px;padding:1.5rem 1.6rem 1.7rem;box-shadow:8px 11px 0 var(--shade);position:relative}
.list.cols{columns:2;column-gap:2.4rem}
.list h3{margin:0 0 .35rem;break-after:avoid}
.list ul{list-style:none;margin:0 0 1.1rem;padding:0;break-inside:avoid}
.list li{display:flex;justify-content:space-between;gap:1rem;padding:.38rem 0;border-bottom:1.5px dotted #D9A3B6;font-weight:600;margin:0;font-size:1.05rem}
.list li span{color:var(--soft);white-space:nowrap}
.note{background:var(--haldi);border-radius:7px;padding:1rem 1.2rem;font-weight:600;line-height:1.3;box-shadow:5px 7px 0 var(--shade)}
.note.calm{background:rgba(255,251,245,.75);box-shadow:none}
.note b{font-weight:800}

.st-key-askbox{background:var(--rice);border-radius:7px;padding:1.5rem 1.6rem 1.7rem;box-shadow:8px 11px 0 var(--shade);margin:1rem 0 1.6rem}
.st-key-askbox h2{margin:0}
.stage .said{font-weight:600;margin:.8rem 0 0!important;max-width:62rem;white-space:pre-line}.stage .said.no{color:var(--chilli)}

/* a dish, up close */
.dish{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.02fr);gap:3rem;align-items:start}
.dish .big{position:sticky;top:1rem;margin-left:-3.4rem}
.dish h1{margin-top:0;font-size:clamp(2.6rem,5vw,4.6rem)}
.chips{display:flex;flex-wrap:wrap;gap:.45rem;margin:1rem 0 0}
.chips span{background:var(--rice);border-radius:99px;padding:.42rem .85rem;font-weight:700;font-size:1rem}
.chips .warn{background:var(--chilli);color:#fff}.chips .good{background:var(--leaf);color:#fff}
.ing{list-style:none;margin:1.5rem 0 0;padding:0}
.ing li{display:grid;grid-template-columns:54px 1fr auto;gap:.8rem;align-items:center;padding:.42rem 0;border-bottom:1.5px solid rgba(58,10,42,.16);margin:0;font-size:1.1rem}
.ing canvas{width:54px;height:54px}
.ing b{font-weight:800}.ing small{display:block;font-size:.98rem;color:var(--soft);font-weight:600;line-height:1.2}
.ing .amt{font-weight:700;white-space:nowrap}
.ing .skip b{text-decoration:line-through;font-weight:600}
.ing .tagbuy{background:var(--haldi);border-radius:99px;padding:.1rem .55rem;font-weight:800;font-size:.92rem;margin-left:.45rem}
.ing .tagswap{background:var(--leaf);color:#fff;border-radius:99px;padding:.1rem .55rem;font-weight:800;font-size:.92rem;margin-left:.45rem}
.steps{list-style:none;counter-reset:s;margin:1.8rem 0 0;padding:0}
.steps li{counter-increment:s;display:grid;grid-template-columns:3.2rem 1fr;gap:.6rem;margin:0 0 1.35rem;font-size:1.28rem;line-height:1.42;text-wrap:pretty}
.steps li::before{content:counter(s);font:400 2.6rem/1 var(--show);color:var(--blue)}
.steps b{font-weight:800}.steps s{opacity:.55}
.tm{background:var(--ink)!important;color:var(--rice)!important;border-radius:99px;padding:.16rem .75rem!important;font-weight:800!important;font-variant-numeric:tabular-nums;white-space:nowrap;margin:0 .1rem!important}
.tm:hover{background:var(--blue)!important}.tm.run{background:var(--chilli)!important}.tm.done{background:var(--leaf)!important}

/* why */
.prose{display:grid;gap:1rem}
.split{display:grid;grid-template-columns:1.05fr 1fr;gap:3rem;align-items:center;margin:1rem 0 3.4rem}
.huge{font:400 clamp(6rem,15vw,13.5rem)/.82 var(--show);color:var(--chilli)}
.bars{display:grid;gap:.75rem;margin:.9rem 0 0}
.bars .row{display:grid;grid-template-columns:13.5rem 1fr;gap:1rem;align-items:center;font-weight:700;line-height:1.15}
.bars .track{display:flex;align-items:center;gap:.7rem}
.bars .bar{height:2.1rem;border-radius:4px;background:var(--c,var(--blue));box-shadow:4px 5px 0 var(--shade);min-width:4px}
.bars .track b{font-weight:800;white-space:nowrap}
.stage table{border-collapse:collapse;width:100%;background:var(--rice);border-radius:7px;box-shadow:8px 11px 0 var(--shade);font-size:1.04rem}
.stage th,.stage td{text-align:left;padding:.7rem 1rem;border:0;border-bottom:1.5px dotted #D9A3B6;vertical-align:top;color:var(--ink)}
.stage th{font-weight:800}.stage td.n,.stage th.n{text-align:right;font-variant-numeric:tabular-nums}
.stage tr.us td{background:#FFE9B8;font-weight:800}
.scroll{overflow-x:auto;padding:0 10px 14px 0}
.stage a{color:var(--blue);font-weight:700;text-underline-offset:3px}

/* Streamlit's own widgets, dressed to match */
:is(body,.stApp) label p,:is(body,.stApp) [data-testid="stWidgetLabel"] p{font:700 1.02rem/1.2 var(--text)!important;color:var(--ink)!important}
:is(body,.stApp) [data-testid="stCaptionContainer"] p{color:var(--soft)!important;font-size:1rem!important}
.stTextArea textarea,.stTextInput input,.stNumberInput input,.stDateInput input{font:600 1.15rem/1.4 var(--text)!important;color:var(--ink)!important;caret-color:var(--chilli)}
:is(body,.stApp) [data-testid="stTextAreaRootElement"],:is(body,.stApp) [data-testid="stTextInputRootElement"],[data-testid="stNumberInputContainer"],[data-testid="stSelectbox"] [role="group"],[data-testid="stMultiSelect"] [role="group"],[data-testid="stDateInput"] [role="group"],[data-testid="stSelectbox"] [data-baseweb="select"]>div,[data-testid="stMultiSelect"] [data-baseweb="select"]>div{border:2px solid var(--ink)!important;border-radius:16px!important;box-shadow:none!important;background:var(--rice)!important}
:is(body,.stApp) [data-testid="stTextAreaRootElement"]:focus-within,:is(body,.stApp) [data-testid="stTextInputRootElement"]:focus-within{border-color:var(--blue)!important;box-shadow:0 0 0 3px rgba(28,63,170,.25)!important}
:is(body,.stApp) [data-testid="stTextInputRootElement"]{min-height:3.1rem}
[data-testid="stExpander"] details{border:2px solid var(--ink)!important;border-radius:22px!important;background:rgba(255,251,245,.55)!important}
[data-testid="stExpander"] summary p{font:800 1.08rem/1.2 var(--text)!important}
textarea::placeholder,input::placeholder{color:#8A4D6E!important;opacity:1!important}
[data-testid="stForm"]{border:0!important;padding:0!important}
:is(body,.stApp) [data-testid="stBaseButton-secondary"],:is(body,.stApp) [data-testid="stBaseButton-secondaryFormSubmit"],:is(body,.stApp) [data-testid="stPopoverButton"],.stDownloadButton button{background:var(--rice)!important;color:var(--ink)!important;border:2px solid var(--ink)!important;border-radius:99px!important;padding:.55rem 1.15rem!important;min-height:2.9rem;transition:background .15s}
:is(body,.stApp) [data-testid="stBaseButton-secondary"]:hover,:is(body,.stApp) [data-testid="stBaseButton-secondaryFormSubmit"]:hover,:is(body,.stApp) [data-testid="stPopoverButton"]:hover,.stDownloadButton button:hover{background:var(--haldi)!important}
:is(body,.stApp) [data-testid="stBaseButton-primary"],:is(body,.stApp) [data-testid="stBaseButton-primaryFormSubmit"]{background:var(--ink)!important;color:var(--rice)!important;border:0!important;border-radius:99px!important;padding:.75rem 1.5rem!important;min-height:3.1rem;box-shadow:5px 7px 0 var(--shade);transition:transform .16s var(--out),box-shadow .16s var(--out)}
:is(body,.stApp) [data-testid="stBaseButton-primary"]:hover,:is(body,.stApp) [data-testid="stBaseButton-primaryFormSubmit"]:hover{transform:translate(-2px,-3px);box-shadow:8px 11px 0 var(--shade)}
:is(body,.stApp) [data-testid="stBaseButton-primary"]:active,:is(body,.stApp) [data-testid="stBaseButton-primaryFormSubmit"]:active{transform:translate(4px,5px);box-shadow:1px 2px 0 var(--shade)}
:is(body,.stApp) button p{font:800 1.05rem/1.1 var(--text)!important}
:is(body,.stApp) button:focus-visible{outline:4px solid var(--blue)!important;outline-offset:3px}
:is(body,.stApp) button:disabled{opacity:.5}
:is(body,.stApp) [data-variant="pills"],:is(body,.stApp) [data-variant="segmented_control"]{background:var(--rice)!important;border-color:var(--ink)!important;border-width:2px!important;color:var(--ink)!important;min-height:2.7rem;transition:background .15s}
:is(body,.stApp) [data-variant="pills"]:hover,:is(body,.stApp) [data-variant="segmented_control"]:hover{background:#FFE3EA!important}
:is(body,.stApp) :is([data-variant="pills"],[data-variant="segmented_control"]):is([aria-checked="true"],[aria-pressed="true"],[aria-selected="true"]){background:var(--ink)!important;color:var(--rice)!important}
:is(body,.stApp) :is([data-variant="pills"],[data-variant="segmented_control"]):is([aria-checked="true"],[aria-pressed="true"],[aria-selected="true"]) p{color:var(--rice)!important}
[data-testid="stPopoverBody"]{background:#FFF1F0!important;border:2px solid var(--ink)!important;border-radius:18px!important;box-shadow:8px 11px 0 var(--shade)!important;min-width:23rem}
[data-testid="stDialog"]>div{background:#FFF1F0!important;border-radius:20px!important;box-shadow:12px 16px 0 var(--shade)!important}
[data-testid="stDialog"]{background:rgba(58,10,42,.45)!important}
[data-testid="stDialog"] [slot="title"],[data-testid="stDialog"] [slot="title"] *{font:400 1.9rem/1.1 var(--show)!important;color:var(--chilli)!important}
[data-testid="stAlertContainer"]{border-radius:14px;background:var(--rice)!important;color:var(--ink)!important}
[data-testid="stAlertContainer"] p{font-weight:600}
[data-testid="stToast"]{background:var(--ink)!important;color:var(--rice)!important;border-radius:14px;font-weight:700}
[data-testid="stToast"] p{color:var(--rice)!important}

[data-testid="stMain"]{overflow-x:hidden!important}
@media (hover:none){.feature button:hover canvas,.card:hover .art{transform:none}.card:hover .art{transform:translateX(-50%)}}
.drop{animation:drop .34s var(--out) both}
@keyframes drop{from{transform:translateY(-14px) scale(1.03)}to{transform:none}}
@media (max-width:900px){
  [data-testid="stMainBlockContainer"]{padding:.8rem 1.1rem 7rem!important}
  .mast{flex-wrap:wrap}.mast nav{order:3;width:100%;justify-content:space-between}.mast nav button{padding:.6rem .8rem;flex:1;text-align:center}
  .feature{margin:0 -1.1rem}.label{left:1rem;bottom:1%}
  .dish,.split{grid-template-columns:minmax(0,1fr);gap:1rem}.dish .big{position:static;margin:-1rem -1rem -2rem}
  .list.cols{columns:1}.bars .row{grid-template-columns:1fr;gap:.25rem}
  .rack{grid-auto-columns:74vw}.cards{gap:5rem 1rem}
  .spices{flex-wrap:wrap;justify-content:center}.spices>div:last-child{flex:1 1 100%}
  .shelf{grid-template-columns:repeat(4,minmax(0,1fr));gap:.6rem .2rem}.jar canvas{width:74px;height:74px}.stage .jar{padding:.9rem .1rem .4rem!important}.jar .due{top:0;right:0;font-size:.8rem;padding:.3rem .42rem}.jar b{font-size:.94rem}
  [data-testid="stPopoverBody"]{min-width:min(88vw,23rem)}
}
@media (prefers-reduced-motion:reduce){.stage *,:is(body,.stApp) button{animation:none!important;transition:none!important}}
"""


def inject() -> None:
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)
