"""HyperFrames scene compositions (HTML + GSAP), one per scene type.

card     a title card: kicker, big title, one line under it
device   a screen recording inside a device frame, with a step number, title and caption beside it
video    full-frame footage with a lower-third title
image    a still with a slow push (Ken Burns) and a lower-third title
endcard  logo, a closing line and a call to action

Layout follows the frame: text beside the device in landscape, above it in portrait.
"""
import html


def esc(t):
    return html.escape(str(t or ""))


def words(t):
    return " ".join(f'<span class="w">{esc(w)}</span>' for w in str(t or "").split(" "))


def device_box(W, H, rec_w, rec_h, dev):
    """Where the device sits, sized from the recording's own aspect ratio."""
    land = W >= H
    oh = round(H * (dev["height"] if land else 0.7))
    b = dev["bezel"]
    sh = oh - 2 * b
    sw = round(sh * rec_w / rec_h)
    ow = sw + 2 * b
    if land:
        left, top = W - ow - round(W * 0.14), (H - oh) // 2
    else:
        left, top = (W - ow) // 2, H - oh - round(H * 0.06)
    ro = round(oh * dev["radius"])
    return dict(L=left, T=top, OW=ow, OH=oh, B=b, SW=sw, SH=sh, RO=ro, RI=max(ro - b, 0))


def _text_box(W, H, box=None):
    """The column the title and caption go in."""
    if W >= H:
        x = round(W * 0.083)
        right = box["L"] - round(W * 0.07) if box else W - x
        return dict(x=x, w=right - x, top=round(H * 0.28), land=True)
    x = round(W * 0.08)
    return dict(x=x, w=W - 2 * x, top=round(H * 0.07), land=False)


def _wrap(sid, W, H, css, body, js, dur):
    js.append(f'tl.to("#{sid}-root", {{ opacity: 1, duration: 0.01 }}, {max(dur - 0.02, 0):.2f});')  # span the whole scene
    return f'''<template>
  <style>
{css}
  </style>
  <div id="{sid}-root" class="root" data-composition-id="{sid}" data-width="{W}" data-height="{H}">
{body}
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      {(chr(10) + "      ").join(js)}
      window.__timelines["{sid}"] = tl;
    }})();
  </script>
</template>
'''


def card(sc, dur, W, H, th, kicker, logo):
    sid = sc["id"]
    s = min(W, H) / 1080
    x = round(W * 0.083)
    tsize = round(112 * s * (1 if W >= H else 0.9))
    top = round(H * (0.49 if W >= H else 0.42))
    css = f'''    #{sid}-root {{ position: absolute; inset: 0; overflow: hidden; font-family: "{th["font"]}", sans-serif; background: {th["card_bg"]}; color: {th["card_fg"]}; }}
    #{sid}-logo {{ position: absolute; left: {x}px; top: {top - round(230 * s)}px; height: {round(120 * s)}px; border-radius: {round(28 * s)}px; }}
    #{sid}-kick {{ position: absolute; left: {x}px; top: {top - round(60 * s)}px; font-weight: 700; font-size: {round(34 * s)}px; color: {th["accent"]}; letter-spacing: 0.02em; }}
    #{sid}-t {{ position: absolute; left: {x}px; top: {top}px; width: {W - 2 * x}px; font-weight: 900; font-size: {tsize}px; line-height: 1.02; letter-spacing: -0.035em; }}
    #{sid}-t .w {{ display: inline-block; }}
    #{sid}-c {{ position: absolute; left: {x}px; top: {top + round(tsize * 1.02 * _lines(sc["title"], W - 2 * x, tsize)) + round(50 * s)}px; width: {W - 2 * x}px; font-weight: 500; font-size: {round(40 * s)}px; line-height: 1.38; color: {th["card_muted"]}; }}'''
    body = []
    js = []
    if logo:
        body.append(f'    <img id="{sid}-logo" class="clip" src="{logo}" data-start="0" data-duration="{dur}" alt="" />')
        js.append(f'tl.fromTo("#{sid}-logo", {{ opacity: 0, scale: 0.8 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "back.out(1.6)" }}, 0.1);')
    if kicker:
        body.append(f'    <div id="{sid}-kick" class="clip" data-start="0" data-duration="{dur}">{esc(kicker)}</div>')
        js.append(f'tl.fromTo("#{sid}-kick", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "power2.out" }}, 0.3);')
    body.append(f'    <h1 id="{sid}-t" class="clip" data-start="0" data-duration="{dur}">{words(sc["title"])}</h1>')
    js.append(f'tl.fromTo("#{sid}-t .w", {{ opacity: 0, y: 24, filter: "blur(6px)" }}, {{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.2, ease: "power2.out", stagger: 0.08 }}, 0.45);')
    if sc.get("caption") and sc["caption"] != sc["title"]:
        body.append(f'    <p id="{sid}-c" class="clip" data-start="0" data-duration="{dur}">{esc(sc["caption"])}</p>')
        js.append(f'tl.fromTo("#{sid}-c", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "power2.out" }}, 0.8);')
    return _wrap(sid, W, H, css, "\n".join(body), js, dur)


def _lines(text, width, size):
    """A rough line count for a heading, to place the line under it."""
    chars = max(int(width / (size * 0.52)), 1)
    n, cur = 1, 0
    for w in str(text or "").split():
        if cur and cur + 1 + len(w) > chars:
            n, cur = n + 1, len(w)
        else:
            cur += (1 if cur else 0) + len(w)
    return n


def device(sc, dur, W, H, th, n, box, enter):
    sid, g = sc["id"], box
    t = _text_box(W, H, g)
    s = min(W, H) / 1080
    tsize = round((76 if t["land"] else 64) * s)
    tlines = _lines(sc["title"], t["w"], tsize)
    num = f'''    #{sid}-n {{ position: absolute; left: {t["x"]}px; top: {t["top"]}px; width: {round(64 * s)}px; height: {round(64 * s)}px; border-radius: {round(32 * s)}px; background: {th["accent"]}; color: #FFFFFF; font-weight: 800; font-size: {round(34 * s)}px; line-height: {round(64 * s)}px; text-align: center; }}'''
    ttop = t["top"] + round(92 * s)
    ctop = ttop + round(tsize * 1.04 * tlines) + round(28 * s)
    css = f'''    #{sid}-root {{ position: absolute; inset: 0; overflow: hidden; font-family: "{th["font"]}", sans-serif; background: {th["bg"]}; color: {th["fg"]}; }}
{num}
    #{sid}-t {{ position: absolute; left: {t["x"]}px; top: {ttop}px; width: {t["w"]}px; font-weight: 900; font-size: {tsize}px; line-height: 1.04; letter-spacing: -0.03em; }}
    #{sid}-t .w {{ display: inline-block; }}
    #{sid}-c {{ position: absolute; left: {t["x"]}px; top: {ctop}px; width: {t["w"]}px; font-weight: 500; font-size: {round(38 * s)}px; line-height: 1.38; color: {th["muted"]}; }}
    #{sid}-panel {{ position: absolute; left: {g["L"]}px; top: {g["T"]}px; width: {g["OW"]}px; height: {g["OH"]}px; border-radius: {g["RO"]}px; overflow: hidden; background: {th["frame"]}; box-shadow: 0 0 0 2px #3A3F45, 0 30px 64px rgba(17, 20, 23, 0.30), 0 8px 18px rgba(17, 20, 23, 0.18); }}
    #{sid}-app {{ position: absolute; left: {g["B"]}px; top: {g["B"]}px; width: {g["SW"]}px; height: {g["SH"]}px; border-radius: {g["RI"]}px; object-fit: cover; }}'''
    body = f'''    <div id="{sid}-n" class="clip" data-start="0" data-duration="{dur}">{n}</div>
    <h1 id="{sid}-t" class="clip" data-start="0" data-duration="{dur}">{words(sc["title"])}</h1>
    <p id="{sid}-c" class="clip" data-start="0" data-duration="{dur}">{esc(sc["caption"])}</p>
    <div id="{sid}-panel"><video id="{sid}-app" class="clip" src="assets/video/{sid}.mp4" data-start="0" data-duration="{dur}" muted playsinline></video></div>'''
    js = []
    if enter:
        js.append(f'tl.fromTo("#{sid}-panel", {{ y: 60, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.4, ease: "expo.out" }}, 0);')
    js.append(f'tl.fromTo("#{sid}-n", {{ opacity: 0, scale: 0.6 }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "back.out(1.8)" }}, 0.05);')
    js.append(f'tl.fromTo("#{sid}-t .w", {{ opacity: 0, y: 20, filter: "blur(6px)" }}, {{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.18, ease: "power2.out", stagger: 0.06 }}, 0.1);')
    js.append(f'tl.fromTo("#{sid}-c", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "power2.out" }}, 0.3);')
    js += _zoom(sid, sc.get("zoom"), "panel")
    return _wrap(sid, W, H, css, body, js, dur)


def _zoom(sid, z, target):
    """zoom: {at, origin, scale, hold}: push in on a detail, hold, and come back out."""
    if not z:
        return []
    at, o, sc, hold = float(z.get("at", 1)), z.get("origin", "50% 50%"), float(z.get("scale", 1.6)), float(z.get("hold", 1.5))
    return [f'tl.set("#{sid}-{target}", {{ transformOrigin: "{o}" }}, 0);',
            f'tl.to("#{sid}-{target}", {{ scale: {sc}, duration: 0.45, ease: "power2.inOut" }}, {at});',
            f'tl.to("#{sid}-{target}", {{ scale: 1, duration: 0.4, ease: "power2.inOut" }}, {at + 0.45 + hold});']


def _lower_third(sid, sc, dur, W, H, th):
    s = min(W, H) / 1080
    x = round(W * 0.06)
    css = f'''    #{sid}-shade {{ position: absolute; left: 0; right: 0; bottom: 0; height: {round(H * 0.45)}px; background: linear-gradient(to top, rgba(0,0,0,0.72), rgba(0,0,0,0)); }}
    #{sid}-t {{ position: absolute; left: {x}px; bottom: {round(H * 0.08) + round(60 * s)}px; width: {W - 2 * x}px; font-weight: 900; font-size: {round(68 * s)}px; line-height: 1.04; letter-spacing: -0.03em; color: #FFFFFF; }}
    #{sid}-t .w {{ display: inline-block; }}
    #{sid}-c {{ position: absolute; left: {x}px; bottom: {round(H * 0.08)}px; width: {W - 2 * x}px; font-weight: 500; font-size: {round(34 * s)}px; color: #E6E8EA; }}'''
    body = f'''    <div id="{sid}-shade" class="clip" data-start="0" data-duration="{dur}"></div>'''
    js = []
    if sc["title"]:
        body += f'\n    <h1 id="{sid}-t" class="clip" data-start="0" data-duration="{dur}">{words(sc["title"])}</h1>'
        js.append(f'tl.fromTo("#{sid}-t .w", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.2, ease: "power2.out", stagger: 0.06 }}, 0.2);')
    if sc.get("caption") and sc.get("show_caption", False):
        body += f'\n    <p id="{sid}-c" class="clip" data-start="0" data-duration="{dur}">{esc(sc["caption"])}</p>'
        js.append(f'tl.fromTo("#{sid}-c", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, 0.5);')
    return css, body, js


def video(sc, dur, W, H, th):
    sid = sc["id"]
    css, lt, js = _lower_third(sid, sc, dur, W, H, th)
    css = f'''    #{sid}-root {{ position: absolute; inset: 0; overflow: hidden; font-family: "{th["font"]}", sans-serif; background: #000; }}
    #{sid}-v {{ position: absolute; inset: 0; width: {W}px; height: {H}px; object-fit: cover; }}
''' + css
    body = f'''    <video id="{sid}-v" class="clip" src="assets/video/{sid}.mp4" data-start="0" data-duration="{dur}" muted playsinline></video>
{lt}'''
    js = _zoom(sid, sc.get("zoom"), "v") + js
    return _wrap(sid, W, H, css, body, js, dur)


def image(sc, dur, W, H, th, src):
    sid = sc["id"]
    css, lt, js = _lower_third(sid, sc, dur, W, H, th)
    kb = sc.get("kenburns", {}) or {}
    z0, z1 = float(kb.get("from", 1.0)), float(kb.get("to", 1.12))
    o = kb.get("origin", "50% 50%")
    css = f'''    #{sid}-root {{ position: absolute; inset: 0; overflow: hidden; font-family: "{th["font"]}", sans-serif; background: #000; }}
    #{sid}-img {{ position: absolute; inset: 0; width: {W}px; height: {H}px; object-fit: {sc.get("fit", "cover")}; }}
''' + css
    body = f'''    <img id="{sid}-img" class="clip" src="{src}" data-start="0" data-duration="{dur}" alt="" />
{lt}'''
    js = [f'tl.set("#{sid}-img", {{ transformOrigin: "{o}" }}, 0);',
          f'tl.fromTo("#{sid}-img", {{ scale: {z0} }}, {{ scale: {z1}, duration: {dur}, ease: "none" }}, 0);'] + js
    return _wrap(sid, W, H, css, body, js, dur)


def endcard(sc, dur, W, H, th, logo, cta):
    sid = sc["id"]
    s = min(W, H) / 1080
    cy = H // 2
    css = f'''    #{sid}-root {{ position: absolute; inset: 0; overflow: hidden; font-family: "{th["font"]}", sans-serif; background: {th["card_bg"]}; color: {th["card_fg"]}; }}
    #{sid}-logo {{ position: absolute; left: 50%; top: {cy - round(300 * s)}px; height: {round(200 * s)}px; transform: translateX(-50%); }}
    #{sid}-line {{ position: absolute; left: {round(W * 0.06)}px; right: {round(W * 0.06)}px; top: {cy - round(40 * s)}px; text-align: center; font-weight: 900; font-size: {round(76 * s)}px; line-height: 1.05; letter-spacing: -0.03em; }}
    #{sid}-line .w {{ display: inline-block; }}
    #{sid}-cta {{ position: absolute; left: 0; right: 0; top: {cy + round(110 * s)}px; text-align: center; font-weight: 700; font-size: {round(48 * s)}px; color: {th["accent"]}; }}'''
    body, js = [], []
    if logo:
        body.append(f'    <img id="{sid}-logo" class="clip" src="{logo}" data-start="0" data-duration="{dur}" alt="" />')
        js.append(f'tl.fromTo("#{sid}-logo", {{ opacity: 0, scale: 0.85 }}, {{ opacity: 1, scale: 1, duration: 0.6, ease: "back.out(1.4)" }}, 0);')
    body.append(f'    <div id="{sid}-line" class="clip" data-start="0" data-duration="{dur}">{words(sc["title"] or sc["say"])}</div>')
    js.append(f'tl.fromTo("#{sid}-line .w", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power2.out", stagger: 0.07 }}, 0.5);')
    if cta:
        body.append(f'    <div id="{sid}-cta" class="clip" data-start="0" data-duration="{dur}">{esc(cta)}</div>')
        js.append(f'tl.fromTo("#{sid}-cta", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "power2.out" }}, 1.1);')
    return _wrap(sid, W, H, css, "\n".join(body), js, dur)


def index(scenes, total, W, H, bg, title, has_audio):
    hosts = "\n".join(
        f'      <div id="{n}" class="clip" data-composition-id="{n}" data-composition-src="compositions/{n}.html"\n'
        f'        data-start="{s:.3f}" data-duration="{d:.3f}" data-track-index="0" data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>'
        for n, s, d in scenes)
    audio = (f'\n      <audio id="mix" src="assets/audio/mix.wav" data-start="0" data-duration="{total}" data-volume="1" data-track-index="2"></audio>'
             if has_audio else "")
    return f'''<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <title>{esc(title)}</title>
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: {bg}; }}
      #main {{ position: relative; width: {W}px; height: {H}px; }}
    </style>
  </head>
  <body>
    <div id="main" data-composition-id="main" data-start="0" data-duration="{total}" data-width="{W}" data-height="{H}">
      <!-- Generated by vgen. Edit the spec, not this file. -->
{hosts}{audio}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
'''
