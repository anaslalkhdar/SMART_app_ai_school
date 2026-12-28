"""Construit un corpus RAG propre à partir de l'extraction PDF EMSI."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "emsi_brochure_raw.txt"
OUT = ROOT / "data" / "emsi_brochure.txt"


def clean_page(text: str) -> str:
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Lignes trop courtes de pagination / titres répétés seuls
    lines = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            lines.append("")
            continue
        if re.fullmatch(r"\d{1,3}", s):
            continue
        if s.upper() in {
            "LA GRANDE ÉCOLE DES SCIENCES DE L’INGÉNIEUR",
            "LA GRANDE ECOLE DES SCIENCES DE L'INGENIEUR",
            "CANDIDATEZ ICI",
        }:
            continue
        lines.append(s)
    return "\n".join(lines).strip()


def main() -> None:
    raw = RAW.read_text(encoding="utf-8")
    parts = re.split(r"===== PAGE (\d+) =====", raw)
    pages: list[tuple[int, str]] = []
    for i in range(1, len(parts), 2):
        num = int(parts[i])
        body = clean_page(parts[i + 1])
        if body:
            pages.append((num, body))

    sections: list[str] = [
        "# Brochure EMSI — École Marocaine des Sciences de l'Ingénieur",
        "",
        "Source : Brochure-EMSI.pdf (extraction intégrale des 40 pages).",
        "Diplôme : Ingénieur d'État. École d'ingénieur privée n°1 au Maroc, reconnue par l'État.",
        "Réseau : Honoris United Universities. Site : https://www.emsi.ma",
        "",
    ]

    for num, body in pages:
        sections.append(f"## Page {num}")
        sections.append("")
        sections.append(body)
        sections.append("")

    # Synthèse structurée pour améliorer le retrieval FAQ
    sections.extend(
        [
            "## Synthèse structurée (index chatbot)",
            "",
            "### Identité et chiffres clés",
            "- EMSI = Grande école des sciences de l'ingénieur, diplôme d'ingénieur d'État.",
            "- Créée en avril 1986 à Casablanca ; première promotion 1990.",
            "- Reconnue par l'État (mars 2018) ; adhésion Honoris United Universities (janvier 2018).",
            "- Adhésion au réseau CDIO en 2024 ; nouveau campus Casa Anfa en 2025 ; EMSI Fès ouverte en 2023 ; EMSI Tanger en 2019.",
            "- Environ 19 campus au Maroc (Casablanca, Rabat, Marrakech, Tanger, Fès).",
            "- Environ 16 000 élèves ingénieurs en formation ; +21 000 lauréats ; ~150 centres/labos ; ~400 recruteurs partenaires ; 6 centres de carrières.",
            "- 9 lauréats sur 10 embauchés dans les 6 mois.",
            "",
            "### Filières (cycle ingénieur, diplôme d'État)",
            "1. Ingénierie Informatique & Réseaux (IIR) — options en 4e année : IA & Data Science ; Cybersécurité & Réseaux ; Développement Digital & SI.",
            "2. Ingénierie des Automatismes & Informatique Industrielle (IAII).",
            "3. Génie Industriel (GI).",
            "4. Génie Électrique & Systèmes Intelligents (GESI).",
            "5. Génie Civil, Bâtiments & Travaux Publics (GC / GC&BTP).",
            "6. Génie Financier (GF) — options : Actuariat et Finance ; Ingénierie et Corporate Finance.",
            "- Structure typique : 2 années préparatoires + 3 années de cycle ingénieur (selon filière).",
            "- Pour IIR, IAII, GI, GESI : 2 années préparatoires communes puis cycle ingénieur.",
            "- Pour GC et GF : 2 années préparatoires dédiées puis 3 années de cycle ingénieur.",
            "",
            "### IIR — points forts",
            "- Concevoir, développer, sécuriser et déployer des solutions numériques.",
            "- Spécialisations : IA & Data Science, Cybersécurité & Réseaux, Développement Digital & SI.",
            "- Cycle ingénieur commun : C++, Python, Java, .NET, Angular, React, DevOps, cloud, UML, etc.",
            "",
            "### Employabilité",
            "- Forum EMSI-Entreprises (~600 recruteurs).",
            "- Centres de carrières, associations alumni, mentorat, cooptation.",
            "- Plateforme EMSI Community : offres d'emploi, réseau +12 500 membres, parrainage.",
            "- Certificats professionnels ; centre d'examen Pearson Vue ; Honoris 21st Century Skills Certificate.",
            "",
            "### Recherche & innovation",
            "- LPRI Casablanca (IncubTech, Fablab, XR Center, 3DS Center).",
            "- LSIA Tanger (systèmes intelligents, région Tanger-Tétouan-Al Hoceima).",
            "- LAMIGEP Marrakech (maths appliquées, informatique, génie électrique, physique).",
            "- SmartiLab Rabat (IoT, embarqué, IA, cybersécurité, smart grids, énergie).",
            "",
            "### International",
            "- Partenaires : ENSTA Bretagne, CentraleSupélec, 3IL, 2iL, et autres écoles/universités en Europe et Afrique.",
            "- Double diplômes, mobilités, expériences internationales.",
            "",
            "### Contacts campus (extraits brochure)",
            "- Casa Maarif : 217 bd Bir Anzarane — 0522 99 23 23 — info.casa@emsi.ma",
            "- Casa Centre 1 : 105 rue Al Bakri — 0522 54 31 70 — info.casa@emsi.ma",
            "- Casa Centre 2 : 135 rue Al Bakri — 0522 30 49 38 — info.casa@emsi.ma",
            "- Casa Les Orangers : Lotissement Al Khawarismi — 0522 89 42 87 — info.casa@emsi.ma",
            "- Casa Roudani : 380 bd Brahim Roudani — 0522 64 66 00 — info.casa@emsi.ma",
            "- Casa Moulay Youssef : 7 Abou Youssef El Kindy — 0522 64 65 66 — info.casa@emsi.ma",
            "- Casa Anfa : Angle Bd de l'Aéropostale et Bd Oued Oum Rabia — 06 66 88 35 38 — info.casa@emsi.ma",
            "- Rabat Agdal 1 : Imm 52 Av. Omar Ben Khattab — 0537 77 72 77",
            "- Site web : www.emsi.ma",
            "",
            "### FAQ",
            "Q: Qu'est-ce que l'EMSI ?",
            "R: Une école d'ingénieurs privée n°1 au Maroc, reconnue par l'État, délivrant le diplôme d'ingénieur d'État, membre d'Honoris United Universities, avec ~19 campus.",
            "",
            "Q: Quelles sont les filières ?",
            "R: IIR, IAII, Génie Industriel, GESI, Génie Civil & BTP, Génie Financier.",
            "",
            "Q: Quelles options en informatique ?",
            "R: En IIR (choix en 4e année) : IA & Data Science, Cybersécurité & Réseaux, Développement Digital & SI.",
            "",
            "Q: Où sont les campus ?",
            "R: Casablanca (plusieurs sites dont Anfa, Maarif, Centre, Orangers, Roudani, Moulay Youssef), Rabat, Marrakech, Tanger, Fès.",
        ]
    )

    OUT.write_text("\n".join(sections).strip() + "\n", encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes, {len(pages)} pages)")


if __name__ == "__main__":
    main()
