#!/usr/bin/env python3
"""Planning des vidéos TikTok + légendes. Usage : python3 planning.py [--render]"""
import json, os, sys, subprocess
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
KIT = os.path.join(ROOT, "tiktok-kit")
AVENT_DEBUT = "2026-12-01"

PLAN = [  # date, slug, num
    ("2026-10-18", "La-Nuit-de-l-Ankou", 1), ("2026-10-19", "Tempete-sur-Belle-Ile", 1),
    ("2026-10-20", "La-Nuit-de-l-Ankou", 2), ("2026-10-21", "Vendanges-tardives", 1),
    ("2026-10-22", "La-Nuit-de-l-Ankou", 3), ("2026-10-23", "Les-Santons-de-Minuit", 1),
    ("2026-10-24", "La-Nuit-de-l-Ankou", 4), ("2026-10-25", "Tempete-sur-Belle-Ile", 2),
    ("2026-10-26", "La-Nuit-de-l-Ankou", 5), ("2026-10-27", "Vendanges-tardives", 2),
    # 2e vague : bouton « Sur Amazon : Maël Kerjean » (pas de lien en bio possible)
    ("2026-10-28", "La-Nuit-de-l-Ankou", 6), ("2026-10-29", "Les-Santons-de-Minuit", 2),
    ("2026-10-30", "La-Nuit-de-l-Ankou", 7), ("2026-10-31", "La-Nuit-de-l-Ankou", 8),
    ("2026-11-01", "Tempete-sur-Belle-Ile", 3), ("2026-11-02", "Le-Train-des-Neiges", 1),
    ("2026-11-03", "Les-Santons-de-Minuit", 3), ("2026-11-04", "Vendanges-tardives", 3),
    ("2026-11-05", "Le-Train-des-Neiges", 2), ("2026-11-06", "Tempete-sur-Belle-Ile", 4),
    ("2026-11-07", "Les-Santons-de-Minuit", 4),
    # vague 2 prolongée (format mini-histoire, sans changement)
    ("2026-11-08", "Le-Train-des-Neiges", 3), ("2026-11-09", "Les-Santons-de-Minuit", 5),
    ("2026-11-10", "Le-Train-des-Neiges", 4),
    # vague 3 : format court (≤ 30 s) + qualité (voix traitée, musique stéréo, effets, loupe de Rose)
    ("2026-11-12", "Le-Train-des-Neiges", 5), ("2026-11-13", "Les-Santons-de-Minuit", 6),
    ("2026-11-14", "Tempete-sur-Belle-Ile", 5), ("2026-11-15", "Le-Train-des-Neiges", 6),
    ("2026-11-16", "Les-Santons-de-Minuit", 7), ("2026-11-17", "Vendanges-tardives", 4),
    # vague 3 prolongée (même format, en attendant la décision de la vague 4)
    ("2026-11-18", "Les-Santons-de-Minuit", 8),
    # vague 4 : retour au format de la vague 2 + ouverture « Toi, tu trouves le coupable avant Rose ? »
    ("2026-11-19", "Tempete-sur-Belle-Ile", 6), ("2026-11-20", "Les-Santons-de-Minuit", 9),
    ("2026-11-21", "Vendanges-tardives", 5), ("2026-11-22", "Les-Santons-de-Minuit", 10),
    ("2026-11-23", "Tempete-sur-Belle-Ile", 7), ("2026-11-24", "Vendanges-tardives", 6),
    # vague 5 : format vague 4 + nouvelle voix de conteuse (Chatterbox, choix « A » du 22/11)
    ("2026-11-25", "Tempete-sur-Belle-Ile", 8), ("2026-11-26", "La-Nuit-de-l-Ankou", 9),
    ("2026-11-27", "Vendanges-tardives", 7), ("2026-11-28", "Tempete-sur-Belle-Ile", 9),
    ("2026-11-29", "La-Nuit-de-l-Ankou", 10), ("2026-11-30", "Vendanges-tardives", 8),
] + [  # calendrier de l'Avent en direct : 1 énigme du Train des Neiges par jour (7 à 24 : à extraire du PDF du livre)
    (f"2026-12-{j:02d}", "Le-Train-des-Neiges", j) for j in range(1, 25)
]
TAGS = {"La-Nuit-de-l-Ankou": "#legendebretonne #bretagne #mystere", "Tempete-sur-Belle-Ile": "#bretagne #belleile",
        "Vendanges-tardives": "#alsace #vendanges", "Les-Santons-de-Minuit": "#provence #noel",
        "Le-Train-des-Neiges": "#calendrierdelavent #noel"}
livres = {l["slug"]: l for l in json.load(open(os.path.join(KIT, "enigmes.json")))}

def enigme(slug, num): return next(e for e in livres[slug]["enigmes"] if e["num"] == num)

def items():
    out, prev = [], None
    for date, slug, num in PLAN:
        if not any(x["num"] == num for x in livres[slug]["enigmes"]):
            continue   # énigme pas encore dans enigmes.json (Train des Neiges 7 à 24 : PDF du livre attendu)
        e, l = enigme(slug, num), livres[slug]
        n = 24 if "Neiges" in l["livre"] else 40
        if date >= AVENT_DEBUT and "Neiges" in l["livre"]:   # calendrier de l'Avent en direct : jour = numéro de l'énigme
            noms = sorted(e["solution"])
            lines = [f"🎄 Calendrier de l'Avent · Jour {num}/24",
                     f"🔍 {e['titre']} : qui se trouvait {e['question_lieu'][1]} ?",
                     f"Tape {', '.join('ABCDE'[:len(noms) - 1])} ou {'ABCDE'[len(noms) - 1]} en commentaire 👇 ("
                     + " · ".join(f"{a} : {b}" for a, b in zip("ABCDE", noms)) + ")",
                     "Abonne-toi pour la suite demain : réponse au début de la prochaine vidéo."]
            if num > 1:
                pe = enigme(slug, num - 1)
                lines.append(f"✅ Jour {num - 1} (« {pe['titre']} ») : c'était {pe['coupable']} !")
            lines.append(f"📖 Les 24 énigmes et l'enquête complète dans « {l['livre']} » (sur Amazon : Maël Kerjean)")
            lines.append(f"#calendrierdelavent #enigme #trouvelecoupable #enquete #cassetete #livrejeu #booktokfrance #noel #mystere")
            fn = f"tiktok-videos/{date}_avent_jour{num:02d}.mp4"
            out.append(dict(date=date, slug=slug, num=num, file=fn, caption="\n".join(lines), coupable=e["coupable"], avent=True))
            prev = (slug, num); continue
        lines = [f"🔍 {e['titre']} : qui se trouvait {e['question_lieu'][1]} ?",
                 "Ton suspect en commentaire 👇 Réponse demain sur le compte."]
        if prev:
            pe = enigme(*prev)
            lines.append(f"✅ Réponse d'hier (« {pe['titre']} ») : {pe['coupable']} !")
        avent = "🎄 Calendrier de l'Avent : " if "Neiges" in l["livre"] else "📖 "
        lines.append(f"{avent}{n} énigmes comme celle-ci dans « {l['livre']} » (sur Amazon : Maël Kerjean)")
        lines.append(f"#enigme #trouvelecoupable #enquete #cassetete #livrejeu #booktokfrance {TAGS[slug]}")
        fn = f"tiktok-videos/{date}_{slug}_{num:02d}.mp4"
        out.append(dict(date=date, slug=slug, num=num, file=fn, caption="\n".join(lines), coupable=e["coupable"]))
        prev = (slug, num)
    return out

if __name__ == "__main__":
    its = items()
    json.dump(its, open(os.path.join(ROOT, "tiktok-videos", "planning.json"), "w"), ensure_ascii=False, indent=1)
    since = next((a.split("=")[1] for a in sys.argv if a.startswith("--from=")), "0000")
    its = [it for it in its if it["date"] >= since]
    if "--render" in sys.argv:
        gen = os.path.join(os.path.dirname(os.path.abspath(__file__)), "video_enigme.py")
        def run(it): return subprocess.run(["python3", gen, it["slug"], str(it["num"]), os.path.join(ROOT, it["file"])], capture_output=True, text=True).stdout.strip()
        with ThreadPoolExecutor(4) as ex:
            for r in ex.map(run, its): print(r)
