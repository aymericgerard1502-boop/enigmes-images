#!/usr/bin/env python3
"""Vidéo de révélation : réponse d'une énigme publiée la veille (clôture du calendrier de l'Avent).

Usage : python3 revelation.py <slug> <num> <sortie.mp4> [--moteur=chatter]
Le raisonnement parlé est écrit à la main dans RAISONS (une étape par réplique).
"""
import os, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import video_enigme as V
import story_video as S
import tiktok_video as T
from video_enigme import W, H, FPS, F, GOLD, RED, WHITE, MUTED, LX, RX, ease, paste_alpha

SR = T.SR

# clé -> (badge, étapes du raisonnement [(texte parlé, texte affiché)], phrase de clôture)
RAISONS = {
    ("Le-Train-des-Neiges", 24): dict(
        badge="CALENDRIER DE L'AVENT · RÉPONSE DU JOUR 24",
        etapes=[
            ("Clara était dans le grand salon. Et Bertille n'était pas à côté d'elle : ni la cuisine, ni l'escalier.",
             "Clara : grand salon. Bertille pas à côté : ni cuisine, ni escalier."),
            ("Si Bertille était au vestiaire, Constance, Tatiana et Ulysse se partageaient la bibliothèque, la cuisine et l'escalier.",
             "Si Bertille était au vestiaire… Constance, Tatiana et Ulysse : bibliothèque, cuisine, escalier."),
            ("Tatiana n'était pas dans la bibliothèque. Alors Constance ou Ulysse y était, juste à côté de l'autre. Impossible !",
             "Tatiana pas dans la bibliothèque → Constance ou Ulysse y est, à côté de l'autre. Impossible !"),
        ],
        cloture="Merci d'avoir joué jusqu'au bout avec Rose et Sardine. ⏸ Les vingt-quatre énigmes t'attendent dans Le Train des Neiges.",
    ),
}


def badge_layer(text, y=300):
    lay = T.L(); d = ImageDraw.Draw(lay); f = F("Carlito-Bold.ttf", 40)
    while d.textlength(text, font=f) > W - 260: f = F("Carlito-Bold.ttf", f.size - 2)
    bw = d.textlength(text, font=f) + 60; bx = (W - bw) / 2 - 40
    d.rounded_rectangle((bx, y, bx + bw, y + 70), 35, fill=RED); d.text((bx + 30, y + 35), text, font=f, fill=WHITE, anchor="lm")
    return lay


def hook_layer(badge, q, names, cols):
    lay = badge_layer(badge); d = ImageDraw.Draw(lay)
    y = T.draw_rich(d, [["LA", GOLD], ["RÉPONSE", GOLD], ["!", WHITE]], F("Caladea-Bold.ttf", 140), 420, width=900, stroke=8)
    y = T.draw_rich(d, [[w, WHITE] for w in q.split()], F("Carlito-Bold.ttf", 68), y + 30, width=860, stroke=7)
    n = len(names); r, gap, nfs = {3: (92, 270, 52), 4: (78, 225, 46), 5: (64, 182, 38)}[n]
    cx0 = W / 2 - 40 - gap * (n - 1) / 2; cy = y + 80 + r
    for k, nm in enumerate(names):
        cx = cx0 + k * gap
        d.ellipse((cx - r - 8, cy - r - 8, cx + r + 8, cy + r + 8), fill=WHITE)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=cols[k])
        bf = F("Caladea-Bold.ttf", int(r * 1.2)); ch = "?"
        d.text((cx - d.textlength(ch, font=bf) / 2, cy - bf.size * 0.62), ch, font=bf, fill=T.BLACK)
        nf = F("Carlito-Bold.ttf", nfs)
        d.text((cx - d.textlength(nm, font=nf) / 2, cy + r + 22), nm, font=nf, fill=WHITE, stroke_width=6, stroke_fill=T.BLACK)
    return lay


def step_layer(i, n, text, colored, y):
    lay = T.L(); d = ImageDraw.Draw(lay); f = F("Carlito-Bold.ttf", 42); t = f"ÉTAPE {i + 1}/{n}"
    bw = d.textlength(t, font=f) + 56; bx = (W - bw) / 2 - 40
    d.rounded_rectangle((bx, y, bx + bw, y + 68), 34, fill=GOLD); d.text((bx + 28, y + 11), t, font=f, fill=T.BLACK)
    T.draw_rich(d, T.segments(text, colored), F("Carlito-Bold.ttf", 70), y + 110, width=840, stroke=0, spacing=1.2)
    return lay


def reveal_layer(nom, col, lieu, objet, pop):
    lay = T.L(); d = ImageDraw.Draw(lay)
    T.draw_rich(d, [["C'ÉTAIT", WHITE]], F("Caladea-Bold.ttf", 110), 380, stroke=8)
    r = int(170 * (0.6 + 0.4 * pop)); cx, cy = W / 2 - 40, 760
    d.ellipse((cx - r - 12, cy - r - 12, cx + r + 12, cy + r + 12), fill=GOLD)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    bf = F("Caladea-Bold.ttf", int(r * 1.15))
    d.text((cx - d.textlength(nom[0], font=bf) / 2, cy - bf.size * 0.62), nom[0], font=bf, fill=T.BLACK)
    y = T.draw_rich(d, [[nom.upper() + "\u00a0!", GOLD]], F("Caladea-Bold.ttf", 130), cy + 200, stroke=9)
    T.draw_rich(d, [[w, WHITE] for w in f"{lieu}, avec {objet}".split()], F("Carlito-Bold.ttf", 60), y + 20, width=860, stroke=7)
    return lay


def outro_layer(livre, cover, n_en):
    lay = T.L(); d = ImageDraw.Draw(lay)
    y = V.text_block(d, (LX, 220), "Merci d'avoir joué jusqu'au bout !", F("Caladea-Bold.ttf", 82), GOLD, RX - LX, 1.05, "center")
    cw = 470; ch = int(cover.height * cw / cover.width)
    c = cover.resize((cw, ch), Image.LANCZOS).convert("RGBA")
    x0 = (LX + RX) // 2 - cw // 2; y0 = y + 60
    sh = Image.new("RGBA", (cw + 80, ch + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((40, 50, cw + 40, ch + 50), fill=(0, 0, 0, 150)); sh = sh.filter(ImageFilter.GaussianBlur(18))
    lay.alpha_composite(sh, (x0 - 40, y0 - 40)); lay.alpha_composite(c, (x0, y0))
    y2 = V.text_block(d, (LX, y0 + ch + 50), f"Les {n_en} énigmes dans le livre", F("Caladea-Bold.ttf", 62), WHITE, RX - LX, 1.1, "center")
    bf = F("Carlito-Bold.ttf", 46); t = "Sur Amazon : Maël Kerjean"
    bw, bh = int(d.textlength(t, font=bf)) + 90, 96; bx = (LX + RX) // 2 - bw // 2
    d.rounded_rectangle((bx, y2 + 20, bx + bw, y2 + 20 + bh), 48, fill=RED)
    d.text((bx + (bw - d.textlength(t, font=bf)) / 2, y2 + 41), t, font=bf, fill=WHITE)
    V.text_block(d, (LX, y2 + 140), "@maelkerjean", F("Carlito-Bold.ttf", 40), MUTED, RX - LX, align="center")
    return lay


def build(slug, num, out, moteur="chatter"):
    livre, e = V.load(slug, num); R = RAISONS[(slug, num)]
    cover = Image.open(os.path.join(V.KIT, livre["couverture"])).convert("RGB")
    n_en = 24 if "Neiges" in livre["livre"] else 40
    names = sorted(e["solution"].keys()); cols = T.NAME_COLS[:len(names)]
    colored = [(nm, c) for nm, c in zip(names, cols)] + [(v["lieu"][0], GOLD) for v in e["solution"].values()]
    coup = e["coupable"]; sol = e["solution"][coup]; col = cols[names.index(coup)]
    q = f"Qui se trouvait {e['question_lieu'][1]} ?"
    lines = [("hook", f"Jour {T.NOMBRES[num]} : la réponse ! ⏸ {q}")]
    for i, (dit, _) in enumerate(R["etapes"]): lines.append((f"e{i}", dit))
    lines.append(("reveal", f"C'était donc {coup} ! ⏸ {coup} était {sol['lieu'][1]} avec {sol['objet'][1]}."))
    lines.append(("outro", R["cloture"]))

    import voix_off as VO
    res = VO.voix(lines, moteur=moteur)
    audio = {k: v[0] for k, v in res.items()}; pauses = {k: v[1] for k, v in res.items()}
    Tm, t = {}, 0.0
    for k, _ in lines:
        d = len(audio[k]) / SR + max(pauses.get(k, 0.4), 0.6 if k.startswith("e") else 0.4)
        if k == "hook": d = max(d, 2.6)
        if k == "reveal": d += 0.6
        Tm[k] = (t, t + d); t += d
    dur = t + 1.5

    mix = np.zeros(int((dur + 1) * SR)); env = np.zeros_like(mix)
    for k, _ in lines:
        i = int((Tm[k][0] + 0.08) * SR); a = audio[k]; mix[i:i + len(a)] += a; env[i:i + len(a)] = 1
    mix = T.voix_conteuse(mix)
    kk = int(0.25 * SR); env = np.convolve(env, np.ones(kk) / kk, mode="same")
    mus = T.music(dur + 1); mus = mus / (np.abs(mus).max() + 1e-6)
    mix[: len(mus)] += mus * (0.28 - 0.20 * env[: len(mus)])
    # petit carillon à la révélation
    ti = np.arange(int(1.2 * SR)) / SR; ring = sum(np.sin(2 * np.pi * f * ti) * np.exp(-ti * 3) * a for f, a in [(1046.5, .25), (1318.5, .18), (1568, .14)])
    i = int(Tm["reveal"][0] * SR); mix[i:i + len(ring)] += ring
    mix = mix[: int(dur * SR)]; mix = mix / (np.abs(mix).max() + 1e-6) * 0.95
    wav = out + ".wav"
    with wave.open(wav, "wb") as w:
        st = (np.stack([mix, mix], 1) * 32767).astype("<i2"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())

    sc = S.make_scene(slug); still = sc["static"].copy(); dd = ImageDraw.Draw(still, "RGBA")
    sc["back"](still, dd, 4.0); S.rose(dd, 250, S.GROUND_Y, 0); S.sardine(dd, 560, S.GROUND_Y, 0)
    dim = still.filter(ImageFilter.GaussianBlur(14)); dim.alpha_composite(Image.new("RGBA", (W, H), (10, 8, 26, 205)))
    hook = hook_layer(R["badge"], q, names, cols)
    grid, gy = T.grid_layer(e["plan_grille"], 330)
    steps = [step_layer(i, len(R["etapes"]), aff, colored, gy + 60) for i, (_, aff) in enumerate(R["etapes"])]
    outro = outro_layer(livre, cover, n_en)
    rcache = {}

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "4M", "-bufsize", "8M", "-pix_fmt", "yuv420p",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out]
    import subprocess
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(int(dur * FPS)):
        t = fi / FPS; fr = dim.copy()
        if t < Tm["hook"][1]:
            fr.alpha_composite(hook)
        elif t < Tm["reveal"][0]:
            fr.alpha_composite(grid)
            for i in range(len(steps)):
                a, b = Tm[f"e{i}"]
                if a <= t < b:
                    el = t - a; paste_alpha(fr, steps[i], ease(el / 0.25), (1 - ease(el / 0.25)) * 40)
        elif t < Tm["outro"][0]:
            pop = round(ease(min(1, (t - Tm["reveal"][0]) / 0.35)), 2)
            if pop not in rcache: rcache[pop] = reveal_layer(coup, col, sol["lieu"][1][0].upper() + sol["lieu"][1][1:], sol["objet"][1], pop)
            fr.alpha_composite(rcache[pop])
        else:
            el = t - Tm["outro"][0]; paste_alpha(fr, outro, ease(el / 0.5), (1 - ease(el / 0.5)) * 40)
        p.stdin.write(fr.convert("RGB").tobytes())
    p.stdin.close(); p.wait(); os.remove(wav)
    return dict(duree=round(dur, 1), coupable=coup, timeline={k: (round(a, 1), round(b, 1)) for k, (a, b) in Tm.items()})


if __name__ == "__main__":
    m = next((x.split("=")[1] for x in sys.argv if x.startswith("--moteur=")), "chatter")
    print(build(sys.argv[1], int(sys.argv[2]), sys.argv[3], moteur=m))
