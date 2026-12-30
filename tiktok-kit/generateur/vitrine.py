#!/usr/bin/env python3
"""Vague 7 « le livre d'abord » : vidéo vitrine d'un livre, SANS VOIX (texte + musique).

Structure : accroche cadeau + couverture (0-2,5 s) → on feuillette 4-5 pages intérieures avec une
légende courte → fin : couverture + phrase cadeau + « Cherche … sur Amazon ». Bandeau permanent en
bas : titre exact + « sur Amazon · Maël Kerjean ». Aucune énigme à résoudre, aucun prix.

Usage : python3 vitrine.py <clé> <sortie.mp4>   (clés : voir VIDEOS)
"""
import os, sys, math, wave, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from video_enigme import W, H, FPS, F, GOLD, WHITE, ease
import tiktok_video as T

LIV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "livres")
SR = T.SR
NAVY, NAVY2, CREAM = (9, 14, 40), (20, 30, 70), (250, 246, 236)

LIVRES = {
    "t6": dict(titre="La Fève d'or", dossier="t6", fond=(NAVY, NAVY2), accent=GOLD, motif="couronne"),
    "t7": dict(titre="Le Cœur volé de Saint-Valentin", dossier="t7", fond=((38, 8, 30), (92, 18, 52)), accent=(255, 150, 170), motif="coeur"),
}

# clé -> accroche (2 lignes max), pages [(fichier, légende)], phrase de fin
VIDEOS = {
    "t6_meurtre": dict(livre="t6",
        accroche="Cette année, la fève cache un meurtre.",
        pages=[("page-008.png", "Une lettre qui lance l'enquête"),
               ("page-009.png", "Douze suspects à interroger"),
               ("page-016.png", "Le plan du faubourg Saint-Antoine"),
               ("page-060.png", "Des messages codés à déchiffrer"),
               ("page-003.png", "Et la page « Qui a eu la fève ? »")],
        fin="Le livre-jeu à ouvrir avec la galette des rois"),
    "t7_pov": dict(livre="t7",
        accroche="POV : tu offres une enquête à résoudre à deux.",
        pages=[("page-003.png", "Une page de dédicace pour l'offrir"),
               (("page-032.png", "page-033.png"), "Chacun son dossier d'indices"),
               ("page-016.png", "Le village de Saint-Valentin"),
               ("page-027.png", "Un billet doux à décrypter"),
               ("page-009.png", "Douze suspects, un seul coupable")],
        fin="L'idée cadeau Saint-Valentin si ta moitié adore les enquêtes"),
    "t7_fleurs": dict(livre="t7",
        accroche="Cette année, offre-lui une enquête, pas des fleurs.",
        pages=[("page-003.png", "Une dédicace à écrire avant de l'offrir"),
               (("page-032.png", "page-033.png"), "Toi d'un côté, ta moitié de l'autre"),
               ("page-104.png", "Des messages codés à déchiffrer ensemble"),
               ("page-015.png", "Un tableau pour suivre l'enquête à deux"),
               ("page-027.png", "Et un cœur volé à retrouver")],
        fin="Un cadeau de Saint-Valentin qui se partage"),
    "t7_village": dict(livre="t7",
        accroche="Il existe un village qui s'appelle Saint-Valentin. On y a volé un cœur.",
        pages=[("page-016.png", "Le village des amoureux, dans l'Indre"),
               ("page-027.png", "Un billet doux qui n'aurait jamais dû être lu"),
               ("page-009.png", "Douze suspects à interroger"),
               (("page-032.png", "page-033.png"), "Deux dossiers d'indices, un par joueur"),
               ("page-003.png", "Une page « Pour toi » à remplir")],
        fin="Une enquête à résoudre à deux pour la Saint-Valentin"),
    "t6_famille": dict(livre="t6",
        accroche="L'activité parfaite pour la galette de dimanche.",
        pages=[("page-003.png", "On note d'abord qui a eu la fève"),
               ("page-008.png", "Puis on ouvre la lettre de Gwenaëlle"),
               ("page-016.png", "On explore le faubourg Saint-Antoine"),
               ("page-020.png", "On lit les SMS des témoins"),
               ("page-180.png", "Et la recette de la galette en bonus")],
        fin="Seul, à deux ou en famille, pendant tout le mois de janvier"),
}


def L(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def lignes(d, txt, font, maxw):
    out, cur = [], ""
    for w in txt.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw or not cur: cur = t
        else: out.append(cur); cur = w
    return out + [cur]


def texte_centre(d, txt, font, y, fill, maxw=900, stroke=0, interligne=1.12):
    for li in lignes(d, txt, font, maxw):
        d.text((W / 2 - d.textlength(li, font=font) / 2, y), li, font=font, fill=fill,
               stroke_width=stroke, stroke_fill=(0, 0, 0))
        y += int(font.size * interligne)
    return y


def fond(c1, c2, motif="couronne", accent=GOLD):
    im = Image.new("RGBA", (W, H)); a = np.linspace(0, 1, H)[:, None, None]
    arr = (np.array(c1)[None, None] * (1 - a) + np.array(c2)[None, None] * a).repeat(W, 1)
    im = Image.fromarray(arr.astype("uint8"), "RGB").convert("RGBA"); d = ImageDraw.Draw(im)
    rng = np.random.default_rng(3)
    for _ in range(90):
        x, y, r = rng.uniform(0, W), rng.uniform(0, H * 0.8), rng.uniform(1, 3)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(rng.uniform(60, 180))))
    # guirlande (rappel de la couverture) : couronnes ou cœurs
    for k in range(9):
        x = 60 + k * 120; y = 70 + 18 * math.sin(k * 0.9)
        if motif == "coeur":
            d.ellipse((x - 16, y - 12, x, y + 4), fill=accent); d.ellipse((x, y - 12, x + 16, y + 4), fill=accent)
            d.polygon([(x - 16, y - 3), (x + 16, y - 3), (x, y + 18)], fill=accent)
        else:
            d.polygon([(x - 18, y + 14), (x - 18, y - 6), (x - 9, y + 4), (x, y - 12), (x + 9, y + 4), (x + 18, y - 6), (x + 18, y + 14)], fill=accent)
    d.line([(0, 60)] + [(60 + k * 120, 56 + 18 * math.sin(k * 0.9)) for k in range(9)] + [(W, 60)], fill=(200, 170, 90), width=2)
    return im


def ombre(w, h, flou=22, a=170):
    sh = Image.new("RGBA", (w + 120, h + 120), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((60, 75, w + 60, h + 75), fill=(0, 0, 0, a))
    return sh.filter(ImageFilter.GaussianBlur(flou))


def poser(fr, img, cx, cy, scale=1.0, angle=0.0, alpha=1.0):
    w, h = int(img.width * scale), int(img.height * scale)
    if w < 2 or h < 2 or alpha <= 0: return
    im = img.resize((w, h), Image.LANCZOS)
    sh = ombre(w, h)
    if angle: im = im.rotate(angle, resample=Image.BICUBIC, expand=True); sh = sh.rotate(angle, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
        sh.putalpha(sh.getchannel("A").point(lambda v: int(v * alpha)))
    fr.alpha_composite(sh, (int(cx - sh.width / 2), int(cy - sh.height / 2)))
    fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def bandeau(titre, couleur=GOLD):
    lay = L(); d = ImageDraw.Draw(lay); y0 = H - 440   # au-dessus de la légende TikTok
    f1, f2 = F("Caladea-Bold.ttf", 54), F("Carlito-Bold.ttf", 40)
    t2 = "sur Amazon · Maël Kerjean"
    w = d.textlength(titre, font=f1) + 30 + d.textlength(t2, font=f2)
    if w <= W - 80:
        d.rectangle((0, y0, W, y0 + 120), fill=(0, 0, 0, 175))
        x = W / 2 - w / 2
        d.text((x, y0 + 30), titre, font=f1, fill=couleur); x += d.textlength(titre, font=f1) + 30
        d.text((x, y0 + 42), t2, font=f2, fill=WHITE)
    else:                                   # titre long : deux lignes
        d.rectangle((0, y0 - 40, W, y0 + 140), fill=(0, 0, 0, 175))
        d.text((W / 2 - d.textlength(titre, font=f1) / 2, y0 - 18), titre, font=f1, fill=couleur)
        d.text((W / 2 - d.textlength(t2, font=f2) / 2, y0 + 64), t2, font=f2, fill=WHITE)
    return lay


def puce(txt, y, couleur):
    lay = L(); d = ImageDraw.Draw(lay); f = F("Carlito-Bold.ttf", 52)
    w = d.textlength(txt, font=f) + 70
    while w > W - 80: f = F("Carlito-Bold.ttf", f.size - 2); w = d.textlength(txt, font=f) + 70
    x = W / 2 - w / 2
    d.rounded_rectangle((x, y, x + w, y + 90), 45, fill=couleur)
    d.text((x + 35, y + 45), txt, font=f, fill=(15, 15, 25), anchor="lm")
    return lay


def build(cle, out):
    V = VIDEOS[cle]; B = LIVRES[V["livre"]]; dos = os.path.join(LIV, B["dossier"])
    cover = Image.open(os.path.join(dos, "couverture_face.png")).convert("RGBA")
    cover = cover.resize((700, int(cover.height * 700 / cover.width)), Image.LANCZOS)
    def page(f, larg):
        p = Image.open(os.path.join(dos, f)).convert("RGBA")
        return p.resize((larg, int(p.height * larg / p.width)), Image.LANCZOS)
    pages = []
    for f, leg in V["pages"]:
        if isinstance(f, tuple):            # deux pages côte à côte (ex. les deux dossiers du jeu à deux)
            a, b = page(f[0], 480), page(f[1], 480)
            duo = Image.new("RGBA", (1010, max(a.height, b.height) + 80), (0, 0, 0, 0))
            duo.alpha_composite(a.rotate(3, resample=Image.BICUBIC, expand=True), (0, 20))
            duo.alpha_composite(b.rotate(-3, resample=Image.BICUBIC, expand=True), (500, 30))
            pages.append((duo, leg))
        else:
            pages.append((page(f, 760), leg))
    bg = fond(*B["fond"], motif=B["motif"], accent=B["accent"]); band = bandeau(B["titre"], B["accent"])

    # minutage (s)
    T_ACC, T_PAGE, T_FIN = 2.8, 2.3, 4.2
    t_pages = T_ACC; t_fin = t_pages + T_PAGE * len(pages); dur = t_fin + T_FIN

    # accroche (texte, mot à mot dès l'image 1)
    mots = V["accroche"].split()
    def taille(txt, t0, nmax):            # police réduite jusqu'à tenir en nmax lignes
        d0 = ImageDraw.Draw(L()); t = t0
        while len(lignes(d0, txt, F("Caladea-Bold.ttf", t), 940)) > nmax and t > 56: t -= 4
        return F("Caladea-Bold.ttf", t)
    f_acc = taille(V["accroche"], 104, 3)
    def calque_accroche(n):
        lay = L(); d = ImageDraw.Draw(lay)
        texte_centre(d, " ".join(mots[:n]), f_acc, 170, B["accent"], 940, stroke=6, interligne=1.08)
        return lay
    acc = {n: calque_accroche(n) for n in range(1, len(mots) + 1)}
    t_mot = 1.1 / len(mots)
    puces = [puce(leg, 200, B["accent"]) for _, leg in pages]
    fin = L(); d = ImageDraw.Draw(fin)
    y = texte_centre(d, V["fin"], taille(V["fin"], 76, 2), 165, WHITE, 940, stroke=5)
    finbtn = puce(f"Cherche « {B['titre']} » sur Amazon", 1330, B["accent"])

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", out + ".wav", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out]

    # musique + petits « tournés de page »
    mus = T.music(dur + 1); mus = mus / (np.abs(mus).max() + 1e-6) * 0.6
    rng = np.random.default_rng(1)
    for k in range(len(pages)):
        i = int((t_pages + k * T_PAGE) * SR); n = int(0.28 * SR)
        bruit = rng.normal(0, 1, n) * np.exp(-np.linspace(0, 6, n)) * np.sin(np.linspace(0, np.pi, n))
        bruit = np.convolve(bruit, np.ones(8) / 8, mode="same") * 0.35
        mus[i:i + n] += bruit
    ti = np.arange(int(1.4 * SR)) / SR
    ding = sum(np.sin(2 * np.pi * f * ti) * np.exp(-ti * 3) * a for f, a in [(1046.5, .22), (1318.5, .16), (1568, .12)])
    i = int(t_fin * SR); mus[i:i + len(ding)] += ding
    mus = mus[: int(dur * SR)]; mus = mus / (np.abs(mus).max() + 1e-6) * 0.9
    with wave.open(out + ".wav", "wb") as w:
        st = (np.stack([mus, mus], 1) * 32767).astype("<i2"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())

    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(int(dur * FPS)):
        t = fi / FPS; fr = bg.copy()
        if t < t_pages:                                   # couverture + accroche
            n = min(len(mots), 1 + int(t / t_mot))
            sc = 0.96 + 0.09 * (t / t_pages)
            poser(fr, cover, W / 2, 990, sc, -3 + 2 * t / t_pages)
            fr.alpha_composite(acc[n])
        elif t < t_fin:                                   # on feuillette
            k = int((t - t_pages) / T_PAGE); el = t - t_pages - k * T_PAGE
            if k > 0 and el < 0.35:                       # page précédente qui part à gauche
                e = ease(el / 0.35); pp, _ = pages[k - 1]
                poser(fr, pp, W / 2 - 1150 * e, 960, 1.0, 8 * e)
            pg, _ = pages[k]
            e = ease(el / 0.35)
            poser(fr, pg, W / 2 + 1150 * (1 - e), 960 + 20 * (1 - e), 1.0 + 0.04 * (el / T_PAGE), -6 * (1 - e) + (k % 2 * 2 - 1) * 1.2)
            if el > 0.15:
                pu = puces[k]; a = ease((el - 0.15) / 0.3)
                tmp = pu.copy(); tmp.putalpha(tmp.getchannel("A").point(lambda v: int(v * a))); fr.alpha_composite(tmp)
        else:                                             # fin
            el = t - t_fin; e = ease(el / 0.5)
            poser(fr, cover, W / 2, 840, 0.83 + 0.05 * e, 0)
            fr.alpha_composite(fin); fr.alpha_composite(finbtn)
        fr.alpha_composite(band)
        p.stdin.write(fr.convert("RGB").tobytes())
    p.stdin.close(); p.wait(); os.remove(out + ".wav")
    return dict(duree=round(dur, 1))


if __name__ == "__main__":
    print(build(sys.argv[1], sys.argv[2]))
