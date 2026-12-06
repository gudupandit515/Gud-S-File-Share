#!/usr/bin/env python3
"""Gud's File Share - same WiFi par phone <-> PC file sharing.
Double-click karo ya `python share.py` chalao. Browser apne aap khul jayega.
(Python 3.7+, koi install nahi chahiye)
"""
import concurrent.futures, hashlib, hmac, json, os, re, socket, struct, subprocess, sys, tempfile, threading, time, urllib.parse, urllib.request, zlib
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

HIDDEN = sys.stdout is None  # pythonw se chala hai: koi terminal nahi
if HIDDEN:
    sys.stdout = sys.stderr = open(os.devnull, "w")
HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
PORT = int(ARGS[0]) if ARGS and ARGS[0].isdigit() else 8000
IS_WIN = os.name == "nt"
NOWIN = 0x08000000 if IS_WIN else 0  # helper commands ki kaali window na khule
RULE = "GudFileShare"


def run(cmd, timeout=10):
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True,
                           errors="ignore", timeout=timeout, creationflags=NOWIN)
        return r.returncode, r.stdout or ""
    except Exception as e:
        return -1, str(e)


def fatal(text):
    """Bina terminal ke error dikhane ka tarika: log file + Windows popup."""
    try:
        with open(os.path.join(os.path.expanduser("~"), "gud-error.log"), "a", encoding="utf-8") as f:
            f.write(text + "\n")
    except OSError:
        pass
    if IS_WIN:
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, text[-500:] + "\n\nFix ke liye 'Gud File Share.bat' chalao.", "Gud's File Share", 0x10)
        except Exception:
            pass


def pick_folder():
    """Files ka folder: script ke saath 'shared', na ban sake to Home folder me."""
    for p in (os.path.join(HERE, "shared"), os.path.join(os.path.expanduser("~"), "Gud File Share")):
        try:
            os.makedirs(p, exist_ok=True)
            t = os.path.join(p, ".w")
            open(t, "w").close()
            os.remove(t)
            return p
        except OSError:
            continue
    raise SystemExit("Koi writable folder nahi mila")


FOLDER = pick_folder()

PAGE = """<!doctype html><html lang="hi" data-mode="dark" data-anim="true"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Gud's File Share</title>
<link rel="icon" type="image/png" href="/favicon.png">
<style>
:root{--acc:#7c9cff;--onacc:#0b1020;--blur:22px;--alpha:.14;--ink:#fff;--mute:rgba(255,255,255,.72);--edge:rgba(255,255,255,.32);--sh:0,0,0;--ok:#4ade80;--red:#ff7a8a;--base:#0b1020;--b1:#7c3aed;--b2:#06b6d4;--b3:#f472b6;color-scheme:dark}
html[data-mode=light]{--ink:#10223a;--mute:rgba(16,34,58,.7);--edge:rgba(255,255,255,.9);--sh:40,60,110;--ok:#15803d;--red:#c62839;color-scheme:light}
*{box-sizing:border-box;scrollbar-width:none;-ms-overflow-style:none}
*::-webkit-scrollbar{display:none}
html,body{margin:0}
body{min-height:100vh;background:var(--base);color:var(--ink);font:16px/1.5 ui-rounded,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;overflow-x:hidden}
button{font:inherit;color:inherit;cursor:pointer}
:focus-visible{outline:3px solid var(--acc);outline-offset:3px}
.wall{position:fixed;inset:0;z-index:0;overflow:hidden;background:var(--base) center/cover;transition:background-color .6s}
.wall i{position:absolute;width:55vmax;height:55vmax;border-radius:50%;filter:blur(70px);opacity:.75;animation:drift 18s ease-in-out infinite alternate;transition:background .6s}
html[data-mode=light] .wall i{opacity:.5}
.wall i:nth-child(1){background:var(--b1);top:-20vmax;left:-15vmax}
.wall i:nth-child(2){background:var(--b2);bottom:-25vmax;right:-15vmax;animation-delay:-6s}
.wall i:nth-child(3){background:var(--b3);top:30%;left:35%;width:34vmax;height:34vmax;animation-delay:-11s}
.wall.photo i{display:none}
@keyframes drift{to{transform:translate(12vmax,8vmax) scale(1.2)}}
main{position:relative;z-index:1;max-width:680px;margin:0 auto;padding:16px 16px 90px}
.glass{position:relative;overflow:hidden;border-radius:28px;border:1px solid var(--edge);background:linear-gradient(145deg,rgba(255,255,255,calc(var(--alpha)*1.7)),rgba(255,255,255,calc(var(--alpha)*.5)));-webkit-backdrop-filter:blur(var(--blur)) saturate(170%);backdrop-filter:blur(var(--blur)) saturate(170%);box-shadow:inset 0 1px 1px rgba(255,255,255,.65),inset 0 -10px 20px -12px rgba(255,255,255,.35),0 26px 50px -26px rgba(var(--sh),.75)}
.glass::before{content:"";position:absolute;inset:0;pointer-events:none;background:radial-gradient(240px circle at var(--mx,18%) var(--my,0%),rgba(255,255,255,.3),transparent 65%)}
.bar{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px 12px 10px 14px;border-radius:999px;animation:down .7s cubic-bezier(.2,.9,.3,1) both}
@keyframes down{from{opacity:0;transform:translateY(-18px)}}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:1.1rem;letter-spacing:-.02em}
.logo{width:36px;height:36px;border-radius:50%;background:var(--acc);color:var(--onacc);display:grid;place-items:center;box-shadow:0 8px 20px -6px var(--acc);animation:bob 3.2s ease-in-out infinite}
.logo svg{width:19px;height:19px}
@keyframes bob{50%{transform:translateY(-3px) rotate(-8deg)}}
.tools{display:flex;gap:8px;align-items:center}
.ib{width:38px;height:38px;border-radius:50%;border:1px solid var(--edge);background:rgba(255,255,255,.14);display:grid;place-items:center;transition:transform .25s cubic-bezier(.3,1.6,.5,1)}
.ib:hover{transform:scale(1.12) rotate(8deg)}.ib svg{width:20px;height:20px}
.status{display:flex;align-items:center;gap:7px;font-size:.8rem;color:var(--mute)}
.dot{width:9px;height:9px;border-radius:50%;background:var(--ok);position:relative}
.dot::after{content:"";position:absolute;inset:0;border-radius:50%;background:var(--ok);animation:blip 2s ease-out infinite}
@keyframes blip{from{transform:scale(1);opacity:.7}to{transform:scale(3.2);opacity:0}}
@media(max-width:480px){.status span{display:none}}
.conn{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:16px 0;padding:16px 18px;animation:down .7s .12s cubic-bezier(.2,.9,.3,1) both}
.wifi{flex:none;width:42px;height:42px;color:var(--acc)}
.wifi path{fill:none;stroke:currentColor;stroke-width:3.2;stroke-linecap:round;animation:wv 1.8s ease-in-out infinite}
.wifi path:nth-child(2){animation-delay:.25s}.wifi path:nth-child(3){animation-delay:.5s}
.wifi circle{fill:currentColor}
@keyframes wv{0%,100%{opacity:.25}40%{opacity:1}}
.cm{flex:1;min-width:190px}
.cm small{display:block;color:var(--mute)}
.addr{font:700 clamp(1.05rem,4.6vw,1.4rem)/1.3 ui-monospace,Consolas,monospace;overflow-wrap:anywhere;min-height:1.8rem}
.addr span{display:inline-block;animation:ch .5s cubic-bezier(.3,1.5,.5,1) both;animation-delay:calc(var(--i)*38ms + .5s)}
@keyframes ch{from{opacity:0;transform:translateY(16px) scale(.5)}}
.btn{border:1px solid var(--edge);border-radius:999px;padding:9px 18px;font-weight:700;background:rgba(255,255,255,.16);box-shadow:inset 0 1px 1px rgba(255,255,255,.5);transition:transform .2s cubic-bezier(.3,1.6,.5,1)}
.btn:hover{transform:translateY(-2px)}.btn:active{transform:scale(.93)}
.btn.p{background:var(--acc);color:var(--onacc);border-color:transparent;box-shadow:0 10px 24px -8px var(--acc),inset 0 1px 1px rgba(255,255,255,.5)}
.btn:disabled{opacity:.5;pointer-events:none}
[hidden]{display:none!important}
.seg{position:relative;display:grid;grid-template-columns:1fr 1fr;padding:6px;border-radius:34px;margin-bottom:6px;animation:down .7s .24s cubic-bezier(.2,.9,.3,1) both}
.lens{position:absolute;top:6px;bottom:6px;left:6px;width:calc(50% - 6px);border-radius:28px;background:rgba(255,255,255,.3);border:1px solid var(--edge);box-shadow:inset 0 1px 1px rgba(255,255,255,.8),0 10px 24px -10px var(--acc);transition:transform .55s cubic-bezier(.3,1.5,.5,1)}
.seg[data-m=recv] .lens{transform:translateX(100%)}
.mode{position:relative;z-index:1;display:flex;align-items:center;gap:10px;justify-content:center;border:0;background:transparent;padding:12px 8px;border-radius:28px;font-weight:700}
.mode svg{width:22px;height:22px;color:var(--acc)}
.mode[aria-selected=true] svg{animation:push 1.4s ease-in-out infinite}
.mode.r[aria-selected=true] svg{animation-name:pull}
@keyframes push{50%{transform:translateY(-4px)}}
@keyframes pull{50%{transform:translateY(4px)}}
.mode small{display:block;font-weight:500;color:var(--mute);font-size:.74rem;line-height:1.1}
.badge{position:absolute;top:4px;right:12px;min-width:22px;height:22px;border-radius:11px;padding:0 6px;display:grid;place-items:center;background:var(--acc);color:var(--onacc);font-weight:800;font-size:.75rem}
.badge.bump{animation:bump .5s cubic-bezier(.3,1.8,.5,1)}
@keyframes bump{40%{transform:scale(1.7)}}
.panel{display:none}
.panel.on{display:block;animation:pin .5s cubic-bezier(.2,.9,.3,1)}
@keyframes pin{from{opacity:0;transform:translateY(20px) scale(.98)}}
.hero{position:relative;display:grid;place-items:center;height:320px}
.ring{position:absolute;width:140px;height:140px;border-radius:50%;border:2px solid var(--acc);opacity:0;animation:ping 3.6s cubic-bezier(.2,.6,.3,1) infinite;pointer-events:none}
.ring:nth-child(2){animation-delay:1.2s}.ring:nth-child(3){animation-delay:2.4s}
@keyframes ping{from{transform:scale(1);opacity:.7}to{transform:scale(2.5);opacity:0}}
.orb{position:relative;z-index:1;width:150px;height:150px;border-radius:50%;border:1px solid var(--edge);color:#fff;display:grid;place-items:center;background:radial-gradient(circle at 30% 22%,rgba(255,255,255,.85),rgba(255,255,255,.15) 38%,var(--acc) 100%);box-shadow:inset 0 2px 3px rgba(255,255,255,.9),inset 0 -12px 24px rgba(0,0,0,.18),0 24px 50px -12px var(--acc);transition:transform .3s cubic-bezier(.3,1.5,.5,1)}
.orb:hover{transform:scale(1.07)}.orb:active{transform:scale(.94)}
.orb svg{width:54px;height:54px;filter:drop-shadow(0 3px 6px rgba(0,0,0,.35))}
.hint{position:absolute;bottom:6px;left:0;right:0;text-align:center;font-weight:600;color:var(--mute)}
body.over .ring{animation-duration:1.1s}
body.over .orb{transform:scale(1.16)}
body.over .orb svg{animation:hop .5s ease-in-out infinite}
@keyframes hop{50%{transform:translateY(-9px)}}
.plane{position:absolute;left:50%;top:50%;width:32px;height:32px;margin:-16px;color:var(--acc);opacity:0;pointer-events:none;z-index:2}
.plane.fly{animation:fly 1.3s cubic-bezier(.5,0,.8,.5) forwards}
@keyframes fly{to{opacity:0;transform:translate(200px,-250px) scale(.4)}}
h2{font-size:1.05rem;margin:22px 4px 10px;display:flex;align-items:center;gap:8px}
.cnt{background:var(--acc);color:var(--onacc);border-radius:999px;padding:0 10px;font-size:.85rem;font-weight:800}
.row{display:flex;align-items:center;gap:12px;border-radius:22px;padding:10px 12px;margin-bottom:8px;overflow:hidden;max-height:92px;border:1px solid var(--edge);background:linear-gradient(145deg,rgba(255,255,255,calc(var(--alpha)*1.5)),rgba(255,255,255,calc(var(--alpha)*.5)));-webkit-backdrop-filter:blur(calc(var(--blur)*.6));backdrop-filter:blur(calc(var(--blur)*.6));box-shadow:inset 0 1px 1px rgba(255,255,255,.55);transition:transform .25s cubic-bezier(.3,1.6,.5,1)}
.row:hover{transform:translateY(-2px) scale(1.012)}
.row.in{animation:slide .55s cubic-bezier(.2,.9,.3,1) both,glow 1.6s ease-out;animation-delay:var(--d,0s)}
@keyframes slide{from{opacity:0;transform:translateX(-26px) scale(.95)}}
@keyframes glow{from{box-shadow:inset 0 1px 1px rgba(255,255,255,.55),0 0 30px 2px var(--acc)}}
.row.out{animation:gone .3s ease forwards}
@keyframes gone{to{opacity:0;transform:translateX(70px);max-height:0;padding-top:0;padding-bottom:0;margin-bottom:0;border-width:0}}
.ext{flex:none;width:44px;height:44px;border-radius:14px;display:grid;place-items:center;font-weight:800;font-size:.74rem;background:hsl(var(--h) 80% 60%/.35);border:1px solid var(--edge)}
.info{flex:1;min-width:0}
.name{display:block;font-weight:600;color:var(--ink);text-decoration:none;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.meta{color:var(--mute);font-size:.8rem}
.x{flex:none;border:0;background:transparent;color:var(--mute);width:36px;height:36px;border-radius:50%}
.x:hover{color:var(--red);background:rgba(255,120,140,.18)}
.bar2{height:6px;border-radius:3px;background:rgba(255,255,255,.2);margin-top:6px;overflow:hidden}
.bar2 i{display:block;height:100%;width:0;border-radius:3px;background:repeating-linear-gradient(120deg,var(--acc) 0 10px,rgba(255,255,255,.55) 10px 20px);background-size:28px 100%;animation:run .7s linear infinite;transition:width .2s}
@keyframes run{to{background-position:28px 0}}
.row.done .bar2 i{animation:none;background:var(--ok)}
.empty{text-align:center;color:var(--mute);padding:30px 0}
.empty svg{width:40px;height:40px;color:var(--acc);animation:pull 1.6s ease-in-out infinite}
#toast{position:fixed;left:50%;bottom:24px;transform:translate(-50%,120px);padding:10px 20px;border-radius:999px;font-weight:700;max-width:90vw;transition:transform .4s cubic-bezier(.3,1.4,.5,1);z-index:40}
#toast.show{transform:translate(-50%,0)}
.sheet{position:fixed;inset:0;z-index:30;display:none;place-items:center;padding:14px;background:rgba(0,0,0,.35);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px)}
.sheet.open{display:grid;animation:fade .25s}
@keyframes fade{from{opacity:0}}
.sheet .glass{width:min(520px,100%);max-height:92vh;overflow:auto;padding:20px;animation:pop .5s cubic-bezier(.2,1.3,.4,1)}
@keyframes pop{from{opacity:0;transform:translateY(40px) scale(.9)}}
.sh{display:flex;align-items:center;justify-content:space-between;margin-bottom:12px}
.sh b{font-size:1.2rem}
.qrbox{position:relative;width:210px;height:210px;margin:6px auto 12px;border-radius:22px;background:#fff;padding:8px;box-shadow:0 20px 40px -18px var(--acc)}
.qrbox img{width:100%;height:100%;display:block;border-radius:12px}
.qrbox::after{content:"";position:absolute;left:10px;right:10px;height:3px;border-radius:2px;background:var(--acc);box-shadow:0 0 16px var(--acc);animation:sweep 2.4s ease-in-out infinite}
@keyframes sweep{0%,100%{top:10px}50%{top:calc(100% - 13px)}}
.lnk{text-align:center;font:700 1.05rem ui-monospace,Consolas,monospace;overflow-wrap:anywhere;margin-bottom:12px}
.acts{display:flex;gap:10px;justify-content:center;flex-wrap:wrap}
.note{color:var(--mute);font-size:.82rem;text-align:center;margin:10px 0 0}
.dh{display:flex;align-items:center;justify-content:space-between;margin:20px 0 8px}
.dev{display:flex;align-items:center;gap:12px;padding:10px 12px;border-radius:18px;margin-bottom:6px;border:1px solid var(--edge);background:rgba(255,255,255,.1);animation:slide .45s cubic-bezier(.2,.9,.3,1) both;animation-delay:var(--d)}
.dev svg{flex:none;width:30px;height:30px;color:var(--acc)}
.dev .info b{display:block}
.chip{flex:none;font-size:.74rem;font-weight:700;padding:3px 10px;border-radius:999px;background:rgba(255,255,255,.14)}
.chip.on{background:var(--ok);color:#06210f}
.radar{display:grid;place-items:center;padding:22px 0;color:var(--mute);gap:10px}
.radar i{width:54px;height:54px;border-radius:50%;border:2px solid var(--acc);position:relative}
.radar i::before{content:"";position:absolute;inset:0;border-radius:50%;background:conic-gradient(from 0deg,transparent 0 70%,var(--acc));animation:spin 1.2s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.opt{margin-bottom:16px}
.opt>label,.opt>span{display:block;font-weight:700;margin-bottom:8px}
.chips{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.chip2{border:1px solid var(--edge);border-radius:999px;padding:6px 14px;background:rgba(255,255,255,.12);font-weight:600}
.chip2[aria-pressed=true]{background:var(--acc);color:var(--onacc);border-color:transparent}
.sw{width:32px;height:32px;border-radius:50%;border:2px solid var(--edge);transition:transform .25s cubic-bezier(.3,1.8,.5,1)}
.sw:hover{transform:scale(1.2)}.sw[aria-pressed=true]{outline:3px solid var(--ink);outline-offset:2px}
input[type=color]{width:32px;height:32px;border:0;padding:0;background:none;border-radius:50%}
input[type=range]{width:100%;accent-color:var(--acc)}
.title{margin:4px 0 16px;text-align:center;font-weight:900;font-size:clamp(2.3rem,10vw,3.8rem);line-height:1.1;letter-spacing:-.03em;display:flex;flex-wrap:wrap;justify-content:center;gap:0 .32em}
.title .w{display:inline-flex;white-space:nowrap}
.title .l{display:inline-block;text-shadow:0 6px 26px currentColor;animation:drop .8s cubic-bezier(.3,1.6,.5,1) both,wave 2.8s ease-in-out infinite,rainbow 5s linear infinite;animation-delay:calc(var(--i)*65ms),calc(var(--i)*130ms + 1.2s),calc(var(--i)*-.35s)}
@keyframes drop{from{opacity:0;transform:translateY(-46px) scale(.3) rotate(-14deg)}}
@keyframes wave{0%,100%{transform:translateY(0)}50%{transform:translateY(-9px)}}
@keyframes rainbow{0%,100%{color:#ff4d6d}16%{color:#ff9f1c}33%{color:#ffe14d}50%{color:#4dff9a}66%{color:#4dd2ff}83%{color:#b57bff}}
html[data-mode=light] .title .l{text-shadow:0 6px 22px rgba(255,255,255,.9);animation-name:drop,wave,rainbowL}
@keyframes rainbowL{0%,100%{color:#e11d48}16%{color:#ea580c}33%{color:#ca8a04}50%{color:#16a34a}66%{color:#0891b2}83%{color:#7c3aed}}
.wall.rainbow::before{content:"";position:absolute;left:50%;top:50%;width:150vmax;height:150vmax;margin:-75vmax 0 0 -75vmax;background:conic-gradient(from 0deg,#ff0040,#ff9a00,#ffe600,#2bff88,#00d4ff,#4d5bff,#c026ff,#ff0040);filter:blur(70px);opacity:.5;animation:spin 26s linear infinite}
html[data-mode=light] .wall.rainbow::before{opacity:.38}
.wall.rainbow i{opacity:.45}
.flow{flex:1;min-width:60px;display:flex;align-items:center;margin:0 10px;color:var(--acc)}
.flow>svg{flex:none;width:26px;height:26px}
.flow>svg:last-child{animation:rcv 1.07s ease-out infinite}
@keyframes rcv{0%,70%{transform:scale(1)}85%{transform:scale(1.2)}100%{transform:scale(1)}}
.track{position:relative;flex:1;height:2px;margin:0 8px;background:repeating-linear-gradient(90deg,var(--edge) 0 6px,transparent 6px 12px);background-size:12px 2px;animation:dash .9s linear infinite}
@keyframes dash{to{background-position:12px 0}}
.track i{position:absolute;top:50%;width:14px;height:18px;margin-top:-9px;border-radius:4px;background:hsl(var(--h) 90% 62%);box-shadow:0 0 12px hsl(var(--h) 90% 62%);opacity:0;animation:xfer 3.2s linear infinite;animation-delay:var(--d)}
.track i::after{content:"";position:absolute;left:3px;right:3px;top:5px;height:2px;background:rgba(255,255,255,.8);box-shadow:0 4px 0 rgba(255,255,255,.8)}
@keyframes xfer{0%{left:2%;opacity:0;transform:scale(.4)}12%{opacity:1;transform:scale(1)}86%{opacity:1;transform:scale(1)}100%{left:88%;opacity:0;transform:scale(.4)}}
.track b{position:absolute;top:50%;width:6px;height:6px;margin-top:-3px;border-radius:50%;background:var(--ink);opacity:0;animation:back 3.2s linear infinite;animation-delay:var(--d)}
@keyframes back{0%{left:92%;opacity:0}15%,85%{opacity:.7}100%{left:6%;opacity:0}}
button.dev{width:100%;text-align:left;color:inherit;font:inherit}
.dev.go{cursor:pointer;transition:transform .25s cubic-bezier(.3,1.6,.5,1)}
.dev.go:hover{transform:translateY(-2px) scale(1.015)}
.dev:disabled{cursor:default}
.chip.wait{animation:blinkc 1s ease-in-out infinite}
@keyframes blinkc{50%{opacity:.4}}
.chip.bad{background:var(--red);color:#fff}
.qrbox.shake{animation:shake .5s}
@keyframes shake{20%,60%{transform:translateX(-9px)}40%,80%{transform:translateX(9px)}}
.req{position:fixed;left:50%;top:14px;width:min(420px,calc(100% - 24px));transform:translate(-50%,-160%);z-index:50;padding:20px;text-align:center;transition:transform .7s cubic-bezier(.2,1.4,.4,1)}
.req.show{transform:translate(-50%,0)}
.ava{position:relative;width:72px;height:72px;margin:0 auto 12px;border-radius:50%;background:var(--acc);color:var(--onacc);display:grid;place-items:center}
.ava svg{width:34px;height:34px}
.ava::before,.ava::after{content:"";position:absolute;inset:0;border-radius:50%;border:2px solid var(--acc);animation:ping2 1.8s ease-out infinite}
.ava::after{animation-delay:.9s}
@keyframes ping2{to{transform:scale(2.1);opacity:0}}
.req b{display:block;font-size:1.1rem}
.req p{margin:4px 0 12px;color:var(--mute)}
.cd{height:4px;border-radius:2px;background:rgba(255,255,255,.2);overflow:hidden;margin-bottom:14px}
.cd i{display:block;height:100%;background:var(--acc);animation:cd 30s linear forwards}
@keyframes cd{from{width:100%}to{width:0}}
.to{display:flex;align-items:center;gap:10px;width:100%;margin:14px 0 0;padding:12px 18px;border-radius:999px;text-align:left;color:inherit;font:inherit;cursor:pointer;transition:transform .25s cubic-bezier(.3,1.6,.5,1)}
.to:hover{transform:translateY(-2px)}
.to span{color:var(--mute);font-size:.82rem}
.to b{flex:1}
.to svg{width:18px;height:18px;color:var(--acc)}
.to.sel{border-color:var(--acc);box-shadow:inset 0 1px 1px rgba(255,255,255,.65),0 0 0 2px var(--acc)}
.row.priv{border-color:var(--acc)}
.dev.peer{flex-wrap:wrap}
.dev.peer .info{flex:1 1 40%}
.dev.peer .pa{flex:1 0 100%;display:flex;gap:8px}
.dev.peer .pa .btn{flex:1}
.inp{flex:1;min-width:0;border:1px solid var(--edge);background:rgba(255,255,255,.12);color:inherit;border-radius:999px;padding:9px 16px;font:inherit;outline-offset:2px}
.lockwrap{position:fixed;inset:0;z-index:70;display:none;place-items:center;padding:14px;background:rgba(0,0,0,.45);-webkit-backdrop-filter:blur(16px);backdrop-filter:blur(16px)}
.lockwrap.open{display:grid;animation:fade .25s}
.lockwrap .glass{width:min(360px,100%);padding:28px 24px;text-align:center;animation:pop .5s cubic-bezier(.2,1.3,.4,1)}
.lockwrap .glass.shakeit{animation:shake .5s}
.lockwrap svg{width:44px;height:44px;color:var(--acc);margin-bottom:6px}
.lockwrap .inp{width:100%;text-align:center;font-size:1.4rem;letter-spacing:.3em;margin:12px 0}
.ib{position:relative}
.ib.warn::after{content:"";position:absolute;top:1px;right:1px;width:10px;height:10px;border-radius:50%;background:var(--red);animation:blip 1.6s ease-out infinite}
@media(max-height:820px){.qrbox{width:168px;height:168px}}
html[data-anim=false] *,html[data-anim=false] *::before,html[data-anim=false] *::after{animation:none!important;transition:none!important}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style></head><body>
<div class="wall" id="wall"><i></i><i></i><i></i></div>
<main>
<h1 class="title" id="title" aria-label="Gud’s File Share"></h1>
<header class="glass bar">
<div class="brand"><span class="logo"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M2.5 11.2 21 3.5a.6.6 0 0 1 .8.7l-4.6 16.2a.6.6 0 0 1-1 .3l-4.3-3.7-2.6 2.4a.5.5 0 0 1-.8-.3l-.3-4.3-7.3-2.6a.6.6 0 0 1 0-1.2z"/></svg></span></div>
<div class="flow" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/></svg><div class="track"><i style="--h:35;--d:0s"></i><i style="--h:150;--d:1.07s"></i><i style="--h:215;--d:2.14s"></i><b style="--d:.5s"></b><b style="--d:1.6s"></b><b style="--d:2.7s"></b></div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18.5h2"/></svg></div>
<div class="tools"><span class="status"><i class="dot"></i><span>WiFi par online</span></span>
<button class="ib" id="bFix" hidden aria-label="Setup aur Fix"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4z"/></svg></button>
<button class="ib" id="bTheme" aria-label="UI customize karo"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/></svg></button></div>
</header>

<section class="glass conn">
<svg class="wifi" viewBox="0 0 48 48"><path d="M6 19a26 26 0 0 1 36 0"/><path d="M13 26a16 16 0 0 1 22 0"/><path d="M20 33a6 6 0 0 1 8 0"/><circle cx="24" cy="40" r="3"/></svg>
<div class="cm"><small>Phone ke browser me ye link kholo</small><div class="addr" id="addr" aria-live="polite">...</div></div>
<button class="btn p" id="bShare" hidden>Share Code</button>
<button class="btn" id="copy">Copy</button>
</section>

<nav class="glass seg" id="seg" data-m="send" role="tablist">
<i class="lens"></i>
<button class="mode" id="bSend" role="tab" aria-selected="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5.5 11.5 12 5l6.5 6.5"/></svg><span>Send<small>Yahan se bhejo</small></span></button>
<button class="mode r" id="bRecv" role="tab" aria-selected="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M5.5 12.5 12 19l6.5-6.5"/></svg><span>Receive<small>Files download karo</small></span><span class="badge" id="badge">0</span></button>
</nav>

<section class="panel on" id="pSend">
<button class="glass to" id="toBar"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="3.2"/><path d="M5.5 20a6.5 6.5 0 0 1 13 0"/></svg><span>Kisko bhejna hai:</span><b id="toName">Sabko (public)</b><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg></button>
<div class="hero">
<span class="ring"></span><span class="ring"></span><span class="ring"></span>
<button class="orb" id="orb" aria-label="Files chuno"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 16V4M6.5 9.5 12 4l5.5 5.5M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/></svg></button>
<svg class="plane" id="plane" viewBox="0 0 24 24" fill="currentColor"><path d="M2.5 11.2 21 3.5a.6.6 0 0 1 .8.7l-4.6 16.2a.6.6 0 0 1-1 .3l-4.3-3.7-2.6 2.4a.5.5 0 0 1-.8-.3l-.3-4.3-7.3-2.6a.6.6 0 0 1 0-1.2z"/></svg>
<div class="hint" id="hint">Tap karke files chuno ya yahan chhod do</div>
</div>
<input id="pick" type="file" multiple hidden>
<div id="up"></div>
</section>

<section class="panel" id="pRecv">
<h2>Mili hui files <span class="cnt" id="count">0</span></h2>
<div id="list"></div>
</section>
</main>

<div class="sheet" id="shareSheet"><div class="glass">
<div class="sh"><b>Share Code</b><button class="ib" data-close aria-label="Band karo"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
<div class="qrbox"><img id="qr" alt="Link ka QR code"></div>
<div class="lnk" id="lnk"></div>
<div class="acts"><button class="btn p" id="bNative">Share karo</button><button class="btn" id="copy2">Link copy</button></div>
<p class="note">Phone ka camera QR par rakho, ya "Share karo" se WhatsApp, Nearby Share jaise app me bhejo.</p>
<div class="dh"><b>Is WiFi par devices</b><button class="btn" id="scanBtn">Scan</button></div>
<div id="devs"></div>
<p class="note">Device par tap karo: jis device par page khula hai (hara chip), usko Accept wala popup jayega. Baaki ke liye upar wala QR scan karao.</p>
</div></div>

<div class="sheet" id="themeSheet"><div class="glass">
<div class="sh"><b>UI customize karo</b><button class="ib" data-close aria-label="Band karo"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
<div class="opt"><span>Mode</span><div class="chips"><button class="chip2" data-k="mode" data-v="dark">Dark</button><button class="chip2" data-k="mode" data-v="light">Light</button></div></div>
<div class="opt"><span>Accent rang</span><div class="chips" id="swatches"></div></div>
<div class="opt"><span>Wallpaper</span><div class="chips" id="walls"></div></div>
<div class="opt"><label for="rBlur">Glass blur: <b id="vBlur"></b></label><input type="range" id="rBlur" min="0" max="44"></div>
<div class="opt"><label for="rGlass">Glass roshni: <b id="vGlass"></b></label><input type="range" id="rGlass" min="4" max="40"></div>
<div class="opt"><span>Animations</span><div class="chips"><button class="chip2" data-k="anim" data-v="true">On</button><button class="chip2" data-k="anim" data-v="false">Off</button></div></div>
<div class="acts"><button class="btn" id="reset">Reset</button><button class="btn p" data-close>Ho gaya</button></div>
</div></div>
<div class="sheet" id="peerSheet"><div class="glass">
<div class="sh"><b>Kisko bhejna hai</b><button class="ib" data-close aria-label="Band karo"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
<div class="opt"><label for="myName">Mera naam (dusre devices ko yahi dikhega)</label><div class="chips"><input class="inp" id="myName" maxlength="30" placeholder="Jaise: Aarav ka phone"><button class="btn" id="saveName">Save</button></div></div>
<button class="dev go" id="allRow" style="width:100%;text-align:left;color:inherit;font:inherit"><div class="info"><b>Sabko (public)</b><span class="meta">File sabko dikhegi</span></div><span class="chip on">Chuna hai</span></button>
<div id="peers" style="margin-top:6px"></div>
<p class="note">"Poochho": us device par Accept ka popup jayega, accept karte hi wahi chun liya jayega. "Seedha": bina poochhe chun lo. Chuni hui file sirf usi device ko dikhegi.</p>
</div></div>
<div class="lockwrap" id="lock"><div class="glass"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg><b style="display:block;font-size:1.2rem">PIN daalo</b><p class="note" style="margin:4px 0 0">Is app par PIN lagi hai.</p><input class="inp" id="pinIn" type="password" inputmode="numeric" maxlength="8" autocomplete="off" aria-label="PIN"><button class="btn p" id="unlock" style="width:100%">Unlock</button><p class="note" id="lockMsg"></p></div></div>
<div class="sheet" id="fixSheet"><div class="glass">
<div class="sh"><b>Setup &amp; Fix</b><button class="ib" data-close aria-label="Band karo"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
<p class="note" style="text-align:left;margin:0 0 12px">Is app ko chalne ke liye jo cheezein chahiye unki jaanch. Kuch lal ho to "Fix karo" dabao.</p>
<div id="checks"></div>
<div class="opt" style="margin-top:14px"><span>PIN lock <small id="pinState" style="font-weight:500;color:var(--mute)"></small></span><div class="chips"><input class="inp" id="pin" type="password" inputmode="numeric" maxlength="8" placeholder="4 se 8 ank" autocomplete="off"><button class="btn p" id="pinSet">PIN lagao</button><button class="btn" id="pinOff">Hatao</button></div><p class="note" id="pinMsg" style="text-align:left"></p></div>
<div class="acts" style="margin-top:14px"><button class="btn" id="recheck">Dobara jaanch</button><button class="btn p" id="mkShort">Desktop shortcut banao</button></div>
<p class="note" id="fixMsg"></p>
</div></div>
<div class="glass req" id="req" role="alertdialog" aria-live="assertive"></div>
<div id="toast" class="glass" role="status"></div>
<input id="photo" type="file" accept="image/*" hidden>
<script>
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const fmt=n=>n<1024?n+' B':n<1048576?(n/1024).toFixed(1)+' KB':n<1073741824?(n/1048576).toFixed(1)+' MB':(n/1073741824).toFixed(2)+' GB';
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const hue=n=>{const e=(n.split('.').pop()||'').toLowerCase();
  if(/^(jpe?g|png|gif|webp|heic|svg)$/.test(e))return 150;
  if(/^(mp4|mkv|mov|avi|webm)$/.test(e))return 280;
  if(/^(mp3|wav|m4a|flac|ogg)$/.test(e))return 330;
  if(/^(pdf|docx?|txt|pptx?|xlsx?|csv)$/.test(e))return 215;
  if(/^(zip|rar|7z|tar|gz)$/.test(e))return 35;
  return 190};
let li=0;$('#title').innerHTML='Gud’s File Share'.split(' ').map(w=>'<span class="w">'+[...w].map(c=>'<span class="l" aria-hidden="true" style="--i:'+(li++)+'">'+c+'</span>').join('')+'</span>').join('');
const ext=n=>n.includes('.')?n.split('.').pop().slice(0,4):'file';
let tT;function toast(t){const el=$('#toast');el.textContent=t;el.classList.add('show');clearTimeout(tT);tT=setTimeout(()=>el.classList.remove('show'),2800)}
// liquid glass: cursor ke saath chamak
addEventListener('pointermove',e=>{const g=e.target.closest&&e.target.closest('.glass');if(g){const r=g.getBoundingClientRect();g.style.setProperty('--mx',(e.clientX-r.left)+'px');g.style.setProperty('--my',(e.clientY-r.top)+'px')}});

// ---- theme ----
const DEF={mode:'dark',acc:'#7c9cff',wall:'rainbow',blur:22,glass:14,anim:'true',img:''};
const WALLS={rainbow:{n:'Rainbow',c:['#ff3b6b','#2bff88','#3b82f6'],d:'#0b0b1a',l:'#f6f1ff'},aurora:{n:'Aurora',c:['#7c3aed','#06b6d4','#f472b6'],d:'#0b1020',l:'#e9eeff'},sunset:{n:'Sunset',c:['#ff7a59','#ffb703','#d946ef'],d:'#1c0f1e',l:'#fff0e6'},ocean:{n:'Ocean',c:['#0ea5e9','#14b8a6','#6366f1'],d:'#06121f',l:'#e6f6ff'},forest:{n:'Forest',c:['#10b981','#84cc16','#06b6d4'],d:'#07140f',l:'#e8f8ef'},mono:{n:'Mono',c:['#94a3b8','#64748b','#e2e8f0'],d:'#0e1014',l:'#eef1f5'}};
const ACCS=['#7c9cff','#ff6b9d','#ffb347','#3fd8c8','#a78bfa','#4ade80','#f87171'];
let T={...DEF};try{Object.assign(T,JSON.parse(localStorage.getItem('gud-theme2')||'{}'))}catch(e){}
const lum=h=>{const n=parseInt(h.slice(1),16),f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(n>>16&255)+.7152*f(n>>8&255)+.0722*f(n&255)};
function apply(){
  const d=document.documentElement,r=d.style,w=WALLS[T.wall]||WALLS.aurora;
  d.dataset.mode=T.mode;d.dataset.anim=T.anim;
  r.setProperty('--acc',T.acc);r.setProperty('--onacc',lum(T.acc)>.4?'#0b1020':'#fff');
  r.setProperty('--blur',T.blur+'px');r.setProperty('--alpha',T.glass/100);
  w.c.forEach((c,i)=>r.setProperty('--b'+(i+1),c));r.setProperty('--base',T.mode==='dark'?w.d:w.l);
  const wl=$('#wall');wl.style.backgroundImage=T.img?'url('+T.img+')':'';wl.classList.toggle('photo',!!T.img);wl.classList.toggle('rainbow',T.wall==='rainbow'&&!T.img);
  try{localStorage.setItem('gud-theme2',JSON.stringify(T))}catch(e){}
  $$('[data-k]').forEach(b=>b.setAttribute('aria-pressed',String(T[b.dataset.k])===b.dataset.v));
  $$('.sw').forEach(b=>b.setAttribute('aria-pressed',b.dataset.c===T.acc));
  $$('#walls [data-w]').forEach(b=>b.setAttribute('aria-pressed',!T.img&&b.dataset.w===T.wall));
  $('#rBlur').value=T.blur;$('#vBlur').textContent=T.blur+'px';$('#rGlass').value=T.glass;$('#vGlass').textContent=T.glass+'%';
}
$('#swatches').innerHTML=ACCS.map(c=>`<button class="sw" data-c="${c}" style="background:${c}" aria-label="Rang ${c}"></button>`).join('')+'<input type="color" id="cust" aria-label="Apna rang" value="#7c9cff">';
$('#walls').innerHTML=Object.entries(WALLS).map(([k,v])=>`<button class="chip2" data-w="${k}">${v.n}</button>`).join('')+'<button class="chip2" id="bPhoto">Apni photo</button>';
$('#themeSheet').addEventListener('click',e=>{
  const k=e.target.closest('[data-k]'),s=e.target.closest('.sw'),w=e.target.closest('[data-w]');
  if(k)T[k.dataset.k]=k.dataset.v;
  if(s)T.acc=s.dataset.c;
  if(w){T.wall=w.dataset.w;T.img=''}
  if(k||s||w)apply();
});
$('#cust').oninput=e=>{T.acc=e.target.value;apply()};
$('#rBlur').oninput=e=>{T.blur=+e.target.value;apply()};
$('#rGlass').oninput=e=>{T.glass=+e.target.value;apply()};
$('#reset').onclick=()=>{T={...DEF};apply();toast('Default UI wapas aa gaya')};
$('#bPhoto').onclick=()=>$('#photo').click();
$('#photo').onchange=e=>{
  const f=e.target.files[0];if(!f)return;
  const im=new Image();im.onload=()=>{
    const k=Math.min(1,1600/Math.max(im.width,im.height)),c=document.createElement('canvas');
    c.width=im.width*k;c.height=im.height*k;c.getContext('2d').drawImage(im,0,0,c.width,c.height);
    T.img=c.toDataURL('image/jpeg',.82);apply();toast('Wallpaper laga diya')};
  im.src=URL.createObjectURL(f);e.target.value='';
};
apply();

// ---- sheets ----
const openSheet=s=>$(s).classList.add('open');
$$('.sheet').forEach(s=>s.addEventListener('click',e=>{if(e.target===s||e.target.closest('[data-close]'))s.classList.remove('open')}));
addEventListener('keydown',e=>{if(e.key==='Escape')$$('.sheet').forEach(s=>s.classList.remove('open'))});
$('#bTheme').onclick=()=>openSheet('#themeSheet');

// ---- send / receive ----
function setMode(m){const s=m==='send';$('#seg').dataset.m=m;$('#bSend').setAttribute('aria-selected',s);$('#bRecv').setAttribute('aria-selected',!s);$('#pSend').classList.toggle('on',s);$('#pRecv').classList.toggle('on',!s)}
$('#bSend').onclick=()=>setMode('send');$('#bRecv').onclick=()=>setMode('recv');

let seen=null,last='',quietUntil=0;
async function load(force){
  try{
    const files=await (await jf('/api/files')).json(),j=JSON.stringify(files);
    if(j===last&&!force)return;last=j;
    const key=f=>(f.private?'p:':'')+f.name;
    const b=$('#badge');if(b.textContent!=files.length){b.textContent=files.length;b.classList.remove('bump');void b.offsetWidth;b.classList.add('bump')}
    $('#count').textContent=files.length;
    const fresh=seen?files.filter(f=>!seen.has(key(f))):[];
    if(fresh.length&&Date.now()>quietUntil){const f=fresh[0];toast(f.private?(f.from||'Kisi device')+' ne file bheji: '+f.name:'Nayi file mili: '+f.name)}
    $('#list').innerHTML=files.length?files.map((f,i)=>{
      const isNew=!seen||!seen.has(key(f)),u='/files/'+encodeURIComponent(f.name)+(f.private?'?p=1':'');
      return `<div class="row${isNew?' in':''}${f.private?' priv':''}" style="--d:${seen?0:Math.min(i,8)*.07}s" data-n="${esc(f.name)}" data-p="${f.private?1:0}">
      <span class="ext" style="--h:${hue(f.name)}">${esc(ext(f.name))}</span>
      <div class="info"><a class="name" href="${u}" download title="${esc(f.name)}">${esc(f.name)}</a>
      <div class="meta">${fmt(f.size)} &middot; ${new Date(f.time*1000).toLocaleString()}${f.from?' &middot; '+esc(f.from)+' se':''}${f.private?' &middot; sirf aapke liye':''}</div></div>
      <a class="btn p" href="${u}" download style="text-decoration:none">Download</a>
      <button class="x" aria-label="${esc(f.name)} delete karo">&#10005;</button></div>`}).join('')
      :'<div class="empty"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M5.5 12.5 12 19l6.5-6.5"/></svg><p>Abhi koi file nahi aayi.<br>Dusre device se Send karo.</p></div>';
    seen=new Set(files.map(key));
  }catch(e){}
}
$('#list').addEventListener('click',async e=>{
  const b=e.target.closest('.x');if(!b)return;
  const row=b.closest('.row'),n=row.dataset.n;
  if(!confirm(n+' delete karni hai?'))return;
  row.classList.remove('in');row.classList.add('out');
  await new Promise(r=>setTimeout(r,300));
  await fetch('/files/'+encodeURIComponent(n)+(row.dataset.p==='1'?'?p=1':''),{method:'DELETE'});toast('Delete ho gayi');load(true);
});
function fly(){const p=$('#plane');p.classList.remove('fly');void p.getBoundingClientRect();p.classList.add('fly')}
function send(file){
  const row=document.createElement('div');row.className='row in';
  row.innerHTML=`<span class="ext" style="--h:${hue(file.name)}">${esc(ext(file.name))}</span><div class="info"><span class="name">${esc(file.name)}</span><div class="meta">Shuru ho raha hai...</div><div class="bar2"><i></i></div></div>`;
  $('#up').prepend(row);
  const xhr=new XMLHttpRequest(),bar=row.querySelector('i'),meta=row.querySelector('.meta');
  xhr.open('PUT','/upload/'+encodeURIComponent(file.name)+(TO.ip?'?to='+encodeURIComponent(TO.ip):''));
  xhr.upload.onprogress=e=>{if(e.lengthComputable){bar.style.width=(e.loaded/e.total*100)+'%';meta.textContent=fmt(e.loaded)+' / '+fmt(e.total)}};
  xhr.onload=()=>{
    if(xhr.status===200){bar.style.width='100%';row.classList.add('done');meta.textContent='Bhej di gayi';quietUntil=Date.now()+4000;fly();toast(TO.ip?file.name+' '+TO.name+' ko bheji':file.name+' bhej di gayi');load();
      setTimeout(()=>{row.classList.remove('in');row.classList.add('out');setTimeout(()=>row.remove(),320)},2000)}
    else meta.textContent='Fail ho gayi (code '+xhr.status+')'};
  xhr.onerror=()=>meta.textContent='Network error, dobara try karo';
  xhr.send(file);
}
const add=fs=>[...fs].forEach(send);
$('#orb').onclick=()=>$('#pick').click();
$('#pick').onchange=e=>{add(e.target.files);e.target.value=''};
const H='Tap karke files chuno ya yahan chhod do';let depth=0;
addEventListener('dragenter',e=>{e.preventDefault();depth++;setMode('send');document.body.classList.add('over');$('#hint').textContent='Chhod do, bhej dete hain'});
addEventListener('dragover',e=>e.preventDefault());
addEventListener('dragleave',()=>{if(--depth<=0){depth=0;document.body.classList.remove('over');$('#hint').textContent=H}});
addEventListener('drop',e=>{e.preventDefault();depth=0;document.body.classList.remove('over');$('#hint').textContent=H;add(e.dataTransfer.files)});

// ---- link / share code ----
let URLX='';
function showUrl(u){URLX=u;const a=$('#addr');a.innerHTML=[...u].map((c,i)=>`<span style="--i:${i}">${esc(c)}</span>`).join('');$('#lnk').textContent=u}
function copyText(t){
  const ok=()=>toast('Link copy ho gaya');
  if(navigator.clipboard&&window.isSecureContext)navigator.clipboard.writeText(t).then(ok);
  else{const a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();try{document.execCommand('copy');ok()}catch(e){}a.remove()}
}
$('#copy').onclick=$('#copy2').onclick=()=>copyText(URLX);
$('#bNative').onclick=()=>{
  if(navigator.share)navigator.share({title:"Gud's File Share",text:'Is link ko phone me kholo (same WiFi par):',url:URLX}).catch(()=>{});
  else copyText(URLX);
};
const DEVSVG='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18.5h2"/></svg>';
async function scan(){
  const l=$('#devs'),b=$('#scanBtn');b.disabled=true;
  l.innerHTML='<div class="radar"><i></i>WiFi par devices dhundh rahe hain...</div>';
  try{
    const ds=await (await fetch('/api/devices')).json();
    l.innerHTML=ds.map((d,i)=>`<button class="dev${d.me?'':' go'}" data-ip="${d.ip}" data-j="${d.joined?1:0}" ${d.me?'disabled':''} style="--d:${i*.06}s">${DEVSVG}<div class="info"><b>${esc(d.name||d.kind)}${d.me?' (aap)':''}</b><span class="meta">${esc(d.kind)} &middot; ${d.ip}</span></div><span class="chip${d.joined||d.me?' on':''}">${d.me?'Ye PC':d.joined?'Tap karke bhejo':'Page band hai'}</span></button>`).join('')||'<div class="radar">Koi device nahi mila</div>';
  }catch(e){l.innerHTML='<div class="radar">Scan nahi ho paya. Dobara dabao.</div>'}
  b.disabled=false;
}
$('#scanBtn').onclick=scan;
$('#bShare').onclick=()=>{$('#qr').src='/api/qr?t='+Date.now();openSheet('#shareSheet');scan()};

$('#devs').addEventListener('click',async e=>{
  const b=e.target.closest('.dev.go');if(!b||b.dataset.busy)return;
  if(b.dataset.j!=='1'){const q=$('.qrbox');q.classList.remove('shake');void q.offsetWidth;q.classList.add('shake');toast('Is device par page khula nahi hai. QR scan karao.');return}
  const chip=b.querySelector('.chip'),nm=b.querySelector('b').textContent;
  b.dataset.busy='1';
  await askPeer(b.dataset.ip,nm,(t,c)=>{chip.textContent=t;chip.className='chip '+c});
  delete b.dataset.busy;
});
const PCSVG='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/></svg>';
const shown=new Set();let reqId='',reqT;
function hideReq(){$('#req').classList.remove('show');clearTimeout(reqT)}
async function answer(ok){
  const id=reqId;hideReq();
  await fetch('/api/respond',{method:'POST',body:JSON.stringify({id,ok})}).catch(()=>{});
  if(ok){setMode('recv');load(true);toast('Connected, ab files mil jayengi')}
}
function showReq(r){
  reqId=r.id;shown.add(r.id);const el=$('#req');
  el.innerHTML=`<div class="ava">${PCSVG}</div><b>${esc(r.from)} file share karna chahta hai</b><p>Accept karoge to files Receive me dikhengi.</p><div class="cd"><i></i></div><div class="acts"><button class="btn" id="rNo">Decline</button><button class="btn p" id="rYes">Accept</button></div>`;
  el.classList.add('show');if(navigator.vibrate)navigator.vibrate([90,60,90]);
  clearTimeout(reqT);reqT=setTimeout(hideReq,30000);
  $('#rYes').onclick=()=>answer(true);$('#rNo').onclick=()=>answer(false);
}
setInterval(async()=>{try{const l=await (await jf('/api/inbox')).json();if(l.length&&!shown.has(l[0].id))showReq(l[0])}catch(e){}},2000);
async function checks(){
  const c=$('#checks');c.innerHTML='<div class="radar"><i></i>Jaanch ho rahi hai...</div>';
  try{
    const l=await (await fetch('/api/health')).json();
    c.innerHTML=l.map((x,i)=>`<div class="dev" style="--d:${i*.06}s"><span class="chip ${x.ok?'on':'bad'}">${x.ok?'OK':'Dikkat'}</span><div class="info"><b>${esc(x.label)}</b><span class="meta">${esc(x.detail)}</span></div>${x.fix?`<button class="btn p" data-fix="firewall">Fix karo</button>`:''}</div>`).join('');
    $('#bFix').classList.toggle('warn',l.some(x=>!x.ok));
  }catch(e){c.innerHTML='<div class="radar">Jaanch nahi ho payi</div>'}
}
async function doFix(id,btn){
  const t=btn.textContent;btn.disabled=true;btn.textContent='Ho raha hai...';
  $('#fixMsg').textContent=id==='firewall'?'Windows permission poochhega, "Yes" dabao.':'';
  try{const r=await (await fetch('/api/fix',{method:'POST',body:JSON.stringify({id})})).json();$('#fixMsg').textContent=r.msg;toast(r.msg)}
  catch(e){$('#fixMsg').textContent='Fix nahi ho paya, dobara try karo'}
  btn.disabled=false;btn.textContent=t;if(id==='firewall')checks();
}
$('#bFix').onclick=()=>{openSheet('#fixSheet');checks()};
$('#recheck').onclick=checks;
$('#checks').addEventListener('click',e=>{const b=e.target.closest('[data-fix]');if(b)doFix(b.dataset.fix,b)});
$('#mkShort').onclick=e=>doFix('shortcut',e.target);
// ---- login, peers, targeted send ----
function jf(u,o){return fetch(u,o).then(r=>{if(r.status===401){showLock();throw 0}return r})}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let TO={ip:'',name:''},ME={};
function setTarget(ip,name){TO={ip,name};$('#toName').textContent=ip?name:'Sabko (public)';$('#toBar').classList.toggle('sel',!!ip);if(ip)toast(name+' ko bhejoge, sirf wahi dekhega')}
async function askPeer(ip,name,on){
  const set=(t,c)=>on&&on(t,c);set('Request bheja...','wait');
  try{
    const r=await jf('/api/push',{method:'POST',body:JSON.stringify({ip})});if(!r.ok)throw 0;
    const {id}=await r.json();let st='pending';
    for(let k=0;k<34&&st==='pending';k++){await sleep(1000);st=(await (await jf('/api/req?id='+id)).json()).status}
    if(st==='accepted'){set('Accept hua','on');setTarget(ip,name);return true}
    set(st==='declined'?'Decline kiya':'Jawab nahi aaya','bad');
  }catch(e){set('Bhej nahi paye','bad')}
  return false;
}
async function loadPeers(){
  const l=$('#peers');
  try{
    const ps=await (await jf('/api/peers')).json();
    l.innerHTML=ps.length?ps.map(p=>`<div class="dev peer" data-ip="${p.ip}" data-name="${esc(p.name)}">${p.pc?PCSVG:DEVSVG}<div class="info"><b>${esc(p.name)}</b><span class="meta">${p.pc?'PC':'Device'} &middot; ${p.ip}</span></div><span class="chip${TO.ip===p.ip?' on':''}">${TO.ip===p.ip?'Chuna hai':'Online'}</span><div class="pa"><button class="btn" data-a="direct">Seedha</button><button class="btn p" data-a="ask">Poochho</button></div></div>`).join('')
      :'<div class="radar">Koi aur device nahi mila.<br>Dusre device me bhi ye page kholo.</div>';
  }catch(e){}
  $('#allRow .chip').textContent=TO.ip?'Chuno':'Chuna hai';
}
$('#toBar').onclick=()=>{openSheet('#peerSheet');loadPeers()};
$('#allRow').onclick=()=>{setTarget('','');$('#peerSheet').classList.remove('open')};
$('#peers').addEventListener('click',async e=>{
  const b=e.target.closest('[data-a]');if(!b)return;
  const row=b.closest('.dev'),ip=row.dataset.ip,nm=row.dataset.name,chip=row.querySelector('.chip');
  if(b.dataset.a==='direct'){setTarget(ip,nm);$('#peerSheet').classList.remove('open');return}
  b.disabled=true;
  const ok=await askPeer(ip,nm,(t,c)=>{chip.textContent=t;chip.className='chip '+c});
  b.disabled=false;if(ok)setTimeout(()=>$('#peerSheet').classList.remove('open'),800);
});
setInterval(()=>{if($('#peerSheet').classList.contains('open'))loadPeers()},3000);
$('#saveName').onclick=async()=>{
  const n=$('#myName').value.trim().slice(0,30);try{localStorage.setItem('gud-name',n)}catch(e){}
  try{await jf('/api/hello',{method:'POST',body:JSON.stringify({name:n})});toast('Naam save ho gaya')}catch(e){}
};
function showLock(){const l=$('#lock');if(!l.classList.contains('open')){l.classList.add('open');setTimeout(()=>$('#pinIn').focus(),300)}}
$('#unlock').onclick=async()=>{
  const d=await (await fetch('/api/unlock',{method:'POST',body:JSON.stringify({pin:$('#pinIn').value})})).json().catch(()=>({}));
  if(d.ok){location.reload();return}
  $('#lockMsg').textContent=d.msg||'Galat PIN';$('#pinIn').value='';
  const g=$('#lock .glass');g.classList.remove('shakeit');void g.offsetWidth;g.classList.add('shakeit');
};
$('#pinIn').addEventListener('keydown',e=>{if(e.key==='Enter')$('#unlock').click()});
async function setPin(pin){
  const d=await (await fetch('/api/pin',{method:'POST',body:JSON.stringify({pin})})).json();
  $('#pinMsg').textContent=d.msg;if(d.ok){$('#pinState').textContent=pin?'(laga hua hai)':'(nahi laga)';$('#pin').value=''}
}
$('#pinSet').onclick=()=>setPin($('#pin').value.trim());
$('#pinOff').onclick=()=>setPin('');
function start(){load();setInterval(load,4000)}
fetch('/api/info').then(r=>r.json()).then(i=>{
  if(i.locked){showLock();return}
  ME=i;showUrl(i.url);
  let nm='';try{nm=localStorage.getItem('gud-name')||''}catch(e){}
  if(nm)fetch('/api/hello',{method:'POST',body:JSON.stringify({name:nm})});
  $('#myName').value=nm||i.me||'';
  if(i.host){
    $('#bShare').hidden=false;$('#bFix').hidden=false;new EventSource('/api/alive');
    $('#pinState').textContent=i.pin?'(laga hua hai)':'(nahi laga)';
    fetch('/api/health').then(r=>r.json()).then(l=>{if(l.some(x=>!x.ok))$('#bFix').classList.add('warn')}).catch(()=>{});
  }
  start();
}).catch(()=>showUrl(location.origin));
</script></body></html>"""


def safe_name(raw):
    name = os.path.basename(urllib.parse.unquote(raw).replace("\\", "/"))
    return name if name not in ("", ".", "..") else None


def unique_path(name):
    base, ext = os.path.splitext(name)
    path, i = os.path.join(FOLDER, name), 1
    while os.path.exists(path):
        path = os.path.join(FOLDER, f"{base} ({i}){ext}")
        i += 1
    return path


MYIP = "127.0.0.1"
CLIENTS = {}  # ip -> last time jis device ne page se baat ki
HOST = {"n": 0, "timer": None, "lock": threading.Lock()}


def is_local(ip):
    return ip in ("127.0.0.1", "::1") or ip == MYIP


def quit_now():
    print("\n  Page band ho gaya, isliye server bhi band ho raha hai. Bye!")
    os._exit(0)


def host_joined():
    with HOST["lock"]:
        HOST["n"] += 1
        HOST["ever"] = True
        if HOST["timer"]:
            HOST["timer"].cancel()
            HOST["timer"] = None


def host_left():
    with HOST["lock"]:
        HOST["n"] -= 1
        if HOST["n"] <= 0:  # reload ke liye 3 sec ki mohlat
            HOST["timer"] = threading.Timer(3, quit_now)
            HOST["timer"].start()


def scan_devices():
    """WiFi par jude devices: UDP se ARP bharwao, phir `arp -a` padho."""
    base = MYIP.rsplit(".", 1)[0]
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    for i in range(1, 255):
        try:
            s.sendto(b"x", (f"{base}.{i}", 9))
        except OSError:
            pass
    s.close()
    time.sleep(1.3)
    try:
        txt = run(["arp", "-a"], 8)[1]
    except Exception:
        txt = ""
    pat = r"(\d+\.\d+\.\d+\.\d+)\)?\s+(?:at\s+)?((?:[0-9a-fA-F]{1,2}[:-]){5}[0-9a-fA-F]{1,2})"
    found = {}
    for ip, mac in re.findall(pat, txt):
        last = int(ip.rsplit(".", 1)[1])
        mac = ":".join(p.zfill(2) for p in re.split("[:-]", mac)).upper()
        if ip.startswith(base + ".") and 0 < last < 255 and mac not in ("FF:FF:FF:FF:FF:FF", "00:00:00:00:00:00"):
            found[ip] = mac
    found.setdefault(MYIP, "")
    names = {}
    with concurrent.futures.ThreadPoolExecutor(12) as ex:
        futs = {ex.submit(socket.gethostbyaddr, ip): ip for ip in found}
        done, _ = concurrent.futures.wait(futs, timeout=1.5)
        for f in done:
            try:
                names[futs[f]] = f.result()[0].split(".")[0]
            except Exception:
                pass
    now, out = time.time(), []
    for ip, mac in found.items():
        if ip == MYIP:
            kind = "Ye PC"
        elif ip.endswith(".1"):
            kind = "Router"
        elif mac and int(mac[:2], 16) & 2:
            kind = "Phone ya laptop"
        else:
            kind = "Device"
        out.append({"ip": ip, "mac": mac, "name": NAMES.get(ip) or names.get(ip, "") or UA.get(ip, ""), "kind": kind,
                    "joined": now - CLIENTS.get(ip, 0) < 15, "me": ip == MYIP})
    out.sort(key=lambda d: (not d["me"], tuple(int(x) for x in d["ip"].split("."))))
    return out


# ---- chhota QR code banane wala (byte mode, level L, version 1-4) ----
def qr_svg(text):
    data = text.encode()
    for ver, (dc, ec) in enumerate([(19, 7), (34, 10), (55, 15), (80, 20)], 1):
        if len(data) + 2 <= dc:
            break
    else:
        raise ValueError("text bahut lamba hai")
    bits = "0100" + format(len(data), "08b") + "".join(format(b, "08b") for b in data)
    bits += "0" * min(4, dc * 8 - len(bits))
    bits += "0" * (-len(bits) % 8)
    cw = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    pad = [0xEC, 0x11]
    while len(cw) < dc:
        cw.append(pad[(len(cw) - len(bits) // 8) % 2])
    exp, log, x = [0] * 512, [0] * 256, 1
    for i in range(255):
        exp[i], log[x] = x, i
        x <<= 1
        if x & 256:
            x ^= 0x11D
    for i in range(255, 512):
        exp[i] = exp[i - 255]
    mul = lambda a, b: 0 if not a or not b else exp[log[a] + log[b]]
    gen = [1]
    for i in range(ec):
        nxt = [0] * (len(gen) + 1)
        for j, c in enumerate(gen):
            nxt[j] ^= c
            nxt[j + 1] ^= mul(c, exp[i])
        gen = nxt
    rem = [0] * ec
    for b in cw:
        f = b ^ rem[0]
        rem = rem[1:] + [0]
        for i in range(ec):
            rem[i] ^= mul(gen[i + 1], f)
    allbits = "".join(format(b, "08b") for b in cw + rem)

    n = 17 + 4 * ver
    M = [[False] * n for _ in range(n)]
    F = [[False] * n for _ in range(n)]

    def put(x, y, v):
        if 0 <= x < n and 0 <= y < n:
            M[y][x] = v
            F[y][x] = True

    for i in range(n):
        put(6, i, i % 2 == 0)
        put(i, 6, i % 2 == 0)
    for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                put(cx + dx, cy + dy, max(abs(dx), abs(dy)) not in (2, 4))
    if ver >= 2:
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                put(n - 7 + dx, n - 7 + dy, max(abs(dx), abs(dy)) != 1)
    d = (1 << 3) | 0  # level L, mask 0
    r = d
    for _ in range(10):
        r = (r << 1) ^ ((r >> 9) * 0x537)
    fb = ((d << 10) | r) ^ 0x5412
    bit = lambda i: (fb >> i) & 1 == 1
    for i in range(6):
        put(8, i, bit(i))
    put(8, 7, bit(6)); put(8, 8, bit(7)); put(7, 8, bit(8))
    for i in range(9, 15):
        put(14 - i, 8, bit(i))
    for i in range(8):
        put(n - 1 - i, 8, bit(i))
    for i in range(8, 15):
        put(8, n - 15 + i, bit(i))
    put(8, n - 8, True)
    k = 0
    for right in range(n - 1, 0, -2):
        if right == 6:
            right = 5
        for vert in range(n):
            for j in range(2):
                x = right - j
                y = n - 1 - vert if (right + 1) & 2 == 0 else vert
                if not F[y][x]:
                    v = k < len(allbits) and allbits[k] == "1"
                    k += 1
                    M[y][x] = v ^ ((x + y) % 2 == 0)
    q = 4
    path = "".join(f"M{x + q} {y + q}h1v1h-1z" for y in range(n) for x in range(n) if M[y][x])
    s = n + 2 * q
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s} {s}" shape-rendering="crispEdges">'
            f'<rect width="{s}" height="{s}" fill="#fff"/><path d="{path}" fill="#000"/></svg>')


def fw_rule_exists():
    code, _ = run(["netsh", "advfirewall", "firewall", "show", "rule", "name=" + RULE])
    return code == 0


def net_public():
    code, out = run(["powershell", "-NoProfile", "-Command", "(Get-NetConnectionProfile).NetworkCategory -join ','"], 15)
    return code == 0 and "Public" in out


def health():
    v = sys.version_info
    c = [{"id": "py", "label": "Python", "ok": v >= (3, 7), "detail": "Version %d.%d.%d" % tuple(v[:3])},
         {"id": "net", "label": "WiFi / network", "ok": not MYIP.startswith("127."),
          "detail": MYIP if not MYIP.startswith("127.") else "Network se connect nahi hai, WiFi on karo"},
         {"id": "dir", "label": "Files ka folder", "ok": True, "detail": FOLDER},
         {"id": "port", "label": "Port", "ok": True, "detail": "%d (8000 busy ho to apne aap badal jata hai)" % PORT}]
    if IS_WIN:
        rule, pub = fw_rule_exists(), net_public()
        ok = rule and not pub
        why = "Phone se page na khule to Fix dabao" if not rule else "WiFi 'Public' hai, Windows phone ko rokta hai"
        c.append({"id": "firewall", "label": "Phone ke liye Firewall", "ok": ok,
                  "detail": "Sab theek hai" if ok else why, "fix": not ok})
    return c


def do_fix(port):  # admin ke saath chalta hai
    run(["netsh", "advfirewall", "firewall", "delete", "rule", "name=" + RULE])
    code, out = run(["netsh", "advfirewall", "firewall", "add", "rule", "name=" + RULE, "dir=in", "action=allow",
                     "protocol=TCP", "localport=%d-%d" % (port, port + 10), "profile=private,domain"])
    if net_public():
        run(["powershell", "-NoProfile", "-Command",
             "Get-NetConnectionProfile | Where-Object {$_.NetworkCategory -eq 'Public'} | "
             "Set-NetConnectionProfile -NetworkCategory Private"], 20)
    return code == 0, "Firewall khul gaya, ab phone se try karo" if code == 0 else "Fix nahi hua: " + out.strip()[:100]


def fix_firewall():
    if not IS_WIN:
        return False, "Ye fix sirf Windows ke liye hai"
    import ctypes
    if ctypes.windll.shell32.IsUserAnAdmin():
        return do_fix(PORT)
    arg = '"%s" --fix-firewall %d' % (os.path.abspath(__file__), PORT)
    if ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, arg, None, 1) <= 32:
        return False, "Admin permission nahi mili"
    for _ in range(45):  # UAC me Yes dabane ka intezaar
        time.sleep(1)
        if fw_rule_exists():
            time.sleep(3)
            return True, "Firewall khul gaya, ab phone se try karo"
    return False, "Fix poora nahi hua. Windows ke popup me Yes dabaya tha?"


def make_png(size=64, S=3):
    """App ka logo (gradient + kagaz ka jahaz), bina kisi library ke."""
    A, B, C, E = (.80, .22), (.20, .48), (.43, .57), (.52, .80)
    def tri(x, y, a, b, c):
        d1 = (x - b[0]) * (a[1] - b[1]) - (a[0] - b[0]) * (y - b[1])
        d2 = (x - c[0]) * (b[1] - c[1]) - (b[0] - c[0]) * (y - c[1])
        d3 = (x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])
        return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))
    stops = [(255, 95, 109), (124, 58, 237), (34, 211, 238)]
    rows = bytearray()
    for py in range(size):
        rows.append(0)
        for px in range(size):
            r = g = b = n = 0
            for sy in range(S):
                for sx in range(S):
                    x, y = (px + (sx + .5) / S) / size, (py + (sy + .5) / S) / size
                    dx, dy = max(abs(x - .5) - .27, 0), max(abs(y - .5) - .27, 0)
                    if dx * dx + dy * dy > .23 * .23:
                        continue
                    t = (x + y) / 2 * 2
                    i = min(int(t), 1)
                    f = t - i
                    col = [stops[i][k] + (stops[i + 1][k] - stops[i][k]) * f for k in range(3)]
                    if tri(x, y, B, A, C):
                        col = [255, 255, 255]
                    elif tri(x, y, A, C, E):
                        col = [c * .2 + 255 * .8 for c in col]
                    r, g, b, n = r + col[0], g + col[1], b + col[2], n + 1
            rows += bytes([int(r / n), int(g / n), int(b / n), int(255 * n / (S * S))] if n else [0, 0, 0, 0])
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b""))


ICON = {}


def create_shortcut():
    if not IS_WIN:
        return "Shortcut banana sirf Windows par chalta hai"
    ico = os.path.join(HERE, "gud.ico")
    png = make_png(256, 2)
    with open(ico, "wb") as f:
        f.write(struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png), 22) + png)
    bat = os.path.join(HERE, "Gud File Share.bat")
    script = '"%s"' % os.path.abspath(__file__)
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")  # pythonw = bina terminal window
    if os.path.exists(pyw):
        target, args = pyw, script
    elif os.path.exists(bat):
        target, args = bat, ""
    else:
        target, args = sys.executable, script
    q = lambda s: s.replace("'", "''")
    ps = "\n".join([
        '$d = [Environment]::GetFolderPath("Desktop")',
        '$p = Join-Path $d "Gud\'s File Share.lnk"',
        '$s = (New-Object -ComObject WScript.Shell).CreateShortcut($p)',
        "$s.TargetPath = '%s'" % q(target), "$s.Arguments = '%s'" % q(args),
        "$s.WorkingDirectory = '%s'" % q(HERE), "$s.IconLocation = '%s'" % q(ico), "$s.Save()"])
    fd, tmp = tempfile.mkstemp(suffix=".ps1")
    os.close(fd)
    with open(tmp, "w", encoding="utf-8-sig") as f:
        f.write(ps)
    code, out = run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", tmp], 25)
    try:
        os.remove(tmp)
    except OSError:
        pass
    return "Desktop par Gud's File Share shortcut ban gaya" if code == 0 else "Shortcut nahi bana: " + out.strip()[:100]


def ours(port):  # kya is port par hamara hi app chal raha hai?
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/api/info" % port, timeout=1.5) as r:
            d = json.loads(r.read().decode())
        return "pc" in d and "host" in d
    except Exception:
        return False


UA = {}    # ip -> device ka naam (browser se pehchana)
REQS = {}  # share request id -> {ip, from, status, t}


def ua_name(ua):
    if "iPhone" in ua:
        return "iPhone"
    if "iPad" in ua:
        return "iPad"
    m = re.search(r"Android [\d.]+; ([^;)]+)", ua)
    if m:
        n = m.group(1).split(" Build")[0].strip()
        return n if len(n) > 1 else "Android phone"
    for key, name in (("Android", "Android phone"), ("Windows", "Windows PC"), ("Macintosh", "Mac"), ("Linux", "Linux PC")):
        if key in ua:
            return name
    return ""


def pending_for(ip):
    now = time.time()
    return [{"id": i, "from": r["from"]} for i, r in REQS.items()
            if r["ip"] == ip and r["status"] == "pending" and now - r["t"] < 30]


PUBLIC = ("/", "/favicon.png", "/api/info", "/api/unlock")
NAMES, META, SESS, FAILS = {}, {}, set(), {}  # device ke naam, file bhejne wala, login tokens, galat PIN ginti
IP_RE = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")
CFG_PATH = os.path.join(os.path.expanduser("~"), ".gud_file_share.json")


def load_cfg():
    try:
        with open(CFG_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_cfg(c):
    try:
        with open(CFG_PATH, "w", encoding="utf-8") as f:
            json.dump(c, f)
    except OSError:
        pass


PINCFG = load_cfg()


def pin_hash(pin, salt):
    return hashlib.sha256((salt + pin).encode()).hexdigest()


def norm(ip):
    return MYIP if is_local(ip) else ip


def dev_name(ip):
    return NAMES.get(ip) or (socket.gethostname() if ip == MYIP else "") or UA.get(ip) or "Device"


def pdir(ip, make=False):
    p = os.path.join(FOLDER, "to_" + ip.replace(":", "_"))
    if make:
        os.makedirs(p, exist_ok=True)
    return p


def list_files(k):
    out = []
    for private in (False, True):
        d = pdir(k) if private else FOLDER
        if not os.path.isdir(d):
            continue
        for n in os.listdir(d):
            p = os.path.join(d, n)
            if os.path.isfile(p) and not n.startswith("."):
                s = os.stat(p)
                out.append({"name": n, "size": s.st_size, "time": s.st_mtime, "private": private, "from": META.get(p, "")})
    out.sort(key=lambda f: -f["time"])
    return out


def unique_in(d, name):
    base, ext = os.path.splitext(name)
    path, i = os.path.join(d, name), 1
    while os.path.exists(path):
        path = os.path.join(d, "%s (%d)%s" % (base, i, ext))
        i += 1
    return path


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body=b"", ctype="text/plain; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for key, v in (extra or {}).items():
            self.send_header(key, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200, extra=None):
        self._send(code, json.dumps(obj).encode(), "application/json", extra)

    def authed(self):
        if is_local(self.client_address[0]) or not PINCFG.get("hash"):
            return True
        m = re.search(r"gud=([0-9a-f]{32})", self.headers.get("Cookie", ""))
        return bool(m) and m.group(1) in SESS

    def _gate(self, path):  # PIN lagi ho aur login na ho to rok do
        if path in PUBLIC or self.authed():
            return True
        self._json({"locked": True}, 401)
        return False

    def _who(self):
        k = norm(self.client_address[0])
        if self.authed():
            CLIENTS[k] = time.time()
            UA[k] = ua_name(self.headers.get("User-Agent", "")) or UA.get(k, "")
        return k

    def do_GET(self):
        path, _, qs = self.path.partition("?")
        q = urllib.parse.parse_qs(qs)
        ip = self.client_address[0]
        if not self._gate(path):
            return
        k = self._who()
        host = is_local(ip)
        if path == "/":
            return self._send(200, PAGE.encode(), "text/html; charset=utf-8", {"Cache-Control": "no-store"})
        if path == "/favicon.png":
            if "p" not in ICON:
                ICON["p"] = make_png(64, 3)
            return self._send(200, ICON["p"], "image/png", {"Cache-Control": "max-age=3600"})
        if path == "/api/info":
            ok = self.authed()
            body = {"host": host, "pc": socket.gethostname(), "locked": not ok}
            if ok:
                body.update(url="http://%s:%d" % (MYIP, PORT), me=dev_name(k), pin=bool(PINCFG.get("hash")))
            return self._json(body)
        if path == "/api/alive":  # PC wala page khula rahe tab tak server chalta hai
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            if host:
                host_joined()
            try:
                while True:
                    self.wfile.write(b"data: 1\n\n")
                    self.wfile.flush()
                    time.sleep(1)
            except OSError:
                pass
            finally:
                if host:
                    host_left()
            return
        if path == "/api/health" and host:
            return self._json(health())
        if path == "/api/devices" and host:
            return self._json(scan_devices())
        if path == "/api/qr":
            return self._send(200, qr_svg("http://%s:%d" % (MYIP, PORT)).encode(), "image/svg+xml", {"Cache-Control": "no-store"})
        if path == "/api/peers":  # jin devices par abhi page khula hai
            now = time.time()
            return self._json([{"ip": i, "name": dev_name(i), "pc": i == MYIP}
                               for i, t in CLIENTS.items() if i != k and now - t < 15])
        if path == "/api/inbox":
            return self._json(pending_for(k))
        if path == "/api/req":
            r = REQS.get(q.get("id", [""])[0])
            if not r or r["from_ip"] != k:
                return self._send(404, b"Not found")
            if r["status"] == "pending" and time.time() - r["t"] >= 30:
                r["status"] = "timeout"
            return self._json({"status": r["status"]})
        if path == "/api/files":
            return self._json(list_files(k))
        if path.startswith("/files/"):
            name = safe_name(path[7:])
            p = os.path.join(pdir(k) if q.get("p") else FOLDER, name) if name else None
            if not p or not os.path.isfile(p):
                return self._send(404, b"Not found")
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(os.path.getsize(p)))
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + urllib.parse.quote(name))
            self.end_headers()
            with open(p, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    self.wfile.write(chunk)
            return
        self._send(404, b"Not found")

    def do_POST(self):
        ip = self.client_address[0]
        if not self._gate(self.path):
            return
        k = self._who()
        try:
            n = min(int(self.headers.get("Content-Length", 0)), 2048)
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return self._send(400, b"Bad request")
        host = is_local(ip)
        if self.path == "/api/unlock":
            now = time.time()
            cnt, until = FAILS.get(ip, (0, 0))
            if now < until:
                return self._json({"ok": False, "msg": "Bahut galat try hue, 30 second ruko"}, 429)
            h = PINCFG.get("hash")
            if not h or hmac.compare_digest(pin_hash(str(body.get("pin", "")), PINCFG["salt"]), h):
                tok = os.urandom(16).hex()
                SESS.add(tok)
                FAILS.pop(ip, None)
                return self._json({"ok": True}, 200, {"Set-Cookie": "gud=%s; Path=/; HttpOnly; SameSite=Lax; Max-Age=43200" % tok})
            FAILS[ip] = (0, now + 30) if cnt + 1 >= 5 else (cnt + 1, 0)
            return self._json({"ok": False, "msg": "PIN galat hai"}, 401)
        if self.path == "/api/pin" and host:
            pin = str(body.get("pin", ""))
            if pin == "":
                PINCFG.clear()
                msg = "PIN hata diya"
            elif re.fullmatch(r"[0-9]{4,8}", pin):
                salt = os.urandom(8).hex()
                PINCFG.update(salt=salt, hash=pin_hash(pin, salt))
                msg = "PIN lag gaya. Ab dusre devices ko PIN daalna padega"
            else:
                return self._json({"ok": False, "msg": "4 se 8 ank ka PIN daalo"})
            SESS.clear()
            save_cfg(PINCFG)
            return self._json({"ok": True, "msg": msg})
        if self.path == "/api/hello":
            NAMES[k] = str(body.get("name", "")).strip()[:30]
            if not NAMES[k]:
                NAMES.pop(k)
            return self._send(200, b"OK")
        if self.path == "/api/push":  # kisi bhi device se kisi bhi device ko share request
            target = norm(str(body.get("ip", "")))
            if not target or target == k or time.time() - CLIENTS.get(target, 0) > 15:
                return self._send(409, b"Is device par page khula nahi hai")
            rid = os.urandom(4).hex()
            REQS[rid] = {"ip": target, "from": dev_name(k), "from_ip": k, "status": "pending", "t": time.time()}
            return self._json({"id": rid})
        if self.path == "/api/respond":  # Accept / Decline
            r = REQS.get(str(body.get("id", "")))
            if r and r["ip"] == k and r["status"] == "pending":
                r["status"] = "accepted" if body.get("ok") else "declined"
                return self._send(200, b"OK")
            return self._send(404, b"Not found")
        if self.path == "/api/fix" and host:
            if body.get("id") == "shortcut":
                ok, msg = True, create_shortcut()
            else:
                ok, msg = fix_firewall()
            return self._json({"ok": ok, "msg": msg})
        self._send(404, b"Not found")

    def do_PUT(self):
        path, _, qs = self.path.partition("?")
        if not self._gate(path):
            return
        k = self._who()
        if not path.startswith("/upload/"):
            return self._send(404, b"Not found")
        name = safe_name(path[8:])
        if not name:
            return self._send(400, b"Bad filename")
        to = urllib.parse.parse_qs(qs).get("to", [""])[0]
        if to and not IP_RE.match(to):
            return self._send(400, b"Bad target")
        dest = unique_in(pdir(norm(to), True) if to else FOLDER, name)  # 'to' ho to sirf wahi device dekhega
        remaining = int(self.headers.get("Content-Length", 0))
        try:
            with open(dest, "wb") as f:
                while remaining > 0:
                    chunk = self.rfile.read(min(1 << 20, remaining))
                    if not chunk:
                        raise ConnectionError("upload interrupted")
                    f.write(chunk)
                    remaining -= len(chunk)
        except Exception:
            if os.path.exists(dest):
                os.remove(dest)
            return self._send(500, b"Upload failed")
        META[dest] = dev_name(k)
        self._send(200, b"OK")

    def do_DELETE(self):
        path, _, qs = self.path.partition("?")
        if not self._gate(path):
            return
        k = self._who()
        if not path.startswith("/files/"):
            return self._send(404, b"Not found")
        name = safe_name(path[7:])
        p = os.path.join(pdir(k) if urllib.parse.parse_qs(qs).get("p") else FOLDER, name) if name else None
        if p and os.path.isfile(p):
            os.remove(p)
            return self._send(200, b"Deleted")
        self._send(404, b"Not found")

    def log_message(self, fmt, *args):
        pass


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # koi packet nahi jaata, sirf local IP milti hai
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    import traceback, webbrowser
    if ARGS and ARGS[0] == "--fix-firewall":
        ok, msg = do_fix(int(ARGS[1]) if len(ARGS) > 1 and ARGS[1].isdigit() else 8000)
        print("\n  " + msg)
        time.sleep(2)
        sys.exit(0 if ok else 1)
    if ARGS and ARGS[0] == "--fix-admin":
        print("\n  " + fix_firewall()[1])
        time.sleep(2)
        sys.exit(0)
    if ARGS and ARGS[0] == "--shortcut":
        print("\n  " + create_shortcut())
        time.sleep(2)
        sys.exit(0)
    if IS_WIN and not HIDDEN and "--console" not in ARGS and not os.environ.get("GUD_CONSOLE") and not os.environ.get("GUD_CHILD"):
        pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if os.path.exists(pyw):  # terminal ke bina dobara chalao, ye window band ho jayegi
            print("\n  Gud's File Share shuru ho raha hai...")
            subprocess.Popen([pyw, os.path.abspath(__file__)] + [a for a in ARGS if a != "--console"],
                             creationflags=0x00000208, close_fds=True, env=dict(os.environ, GUD_CHILD="1"))
            for _ in range(25):
                time.sleep(0.4)
                if any(ours(p) for p in range(PORT, PORT + 11)):
                    sys.exit(0)
            print("\n  App shuru nahi ho paya. Error dekhne ke liye chalao: python share.py --console")
            if not os.environ.get("GUD_BAT"):
                input("\n  Enter dabao...")
            sys.exit(1)
    MYIP = lan_ip()
    try:
        server = None
        for p in range(PORT, PORT + 11):  # 8000 busy ho to agla port
            try:
                server = ThreadingHTTPServer(("0.0.0.0", p), Handler)
                PORT = p
                break
            except OSError:
                if ours(p):
                    print("\n  Gud's File Share pehle se chal raha hai, page khol raha hoon.")
                    webbrowser.open("http://localhost:%d" % p)
                    time.sleep(2)
                    sys.exit(0)
        if server is None:
            raise OSError("Port %d-%d sab busy hain" % (PORT, PORT + 10))
        local = "http://localhost:%d" % PORT
        print("\n  Gud's File Share chal raha hai\n")
        print("  Is PC par:          " + local)
        print("  Phone par kholo:    http://%s:%d" % (MYIP, PORT))
        print("  Files yahan save hongi: " + FOLDER)
        print("\n  Browser page band karoge to ye window apne aap band ho jayegi.")
        if IS_WIN:
            print("  Phone par page na khule to page me spanner (Setup & Fix) dabao.\n")
        threading.Timer(0.8, webbrowser.open, [local]).start()
        if HIDDEN:  # browser na khule aur koi page na jude to chhupa hua server band kar do
            threading.Timer(90, lambda: None if HOST.get("ever") else quit_now()).start()
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Band ho gaya.")
    except Exception:
        err = traceback.format_exc()
        print(err)
        if HIDDEN:
            fatal(err)
        else:
            print("\n  Fix ke liye 'Gud File Share.bat' se chalao (usme Fix menu hai).")
            if not os.environ.get("GUD_BAT"):
                input("\n  Enter dabao...")
        sys.exit(1)
