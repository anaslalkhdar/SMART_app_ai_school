"""Génère le rapport d'audit LLMography du projet smart_app_pi_lakhdar (PDF)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

OUT_DIR = Path(__file__).resolve().parent
PDF_PATH = OUT_DIR / "Audit_LLMography_smart_app_pi_lakhdar.pdf"
CHART_PATH = OUT_DIR / "kpi_chart.png"

PRIMARY = colors.HexColor("#1F3A68")
ACCENT = colors.HexColor("#E8EEF7")
LABEL_COLOR = colors.HexColor("#C77700")

KPIS = [
    ("Prompt Quality Score", 48),
    ("Human Direction Score", 72),
    ("Human Initiative Score", 80),
    ("Human Oversight Score", 50),
    ("Source Validation Score", 55),
    ("Auditability Score", 78),
    ("Final Output Traceability", 68),
]

KPI_EXPLANATIONS = {
    "Prompt Quality Score": "Objectifs fonctionnels clairs et captures d'écran d'erreurs utiles, mais "
    "beaucoup de prompts très courts ou ambigus (« fix », « 1 », « LANCE LE », « le ai repond apartir "
    "du pdf quand on a fait »), sans critères d'acceptation.",
    "Human Direction Score": "L'humain fixe chaque objectif, enchaîne les itérations et rejette les "
    "résultats insuffisants (« ça marche pas », « ne donne pas toutes les informations »). Les choix "
    "techniques (Supabase local, Qdrant, Ollama, Whisper) sont laissés à l'IA.",
    "Human Initiative Score": "Toutes les fonctionnalités viennent de l'humain : mot de passe oublié, "
    "page de réinitialisation, chatbot à partir du PDF, duplication RIJALI, audio et photo, audit.",
    "Human Oversight Score": "Validation par tests manuels dans l'interface et signalements avec captures. "
    "Questions critiques pertinentes (IA locale ? entraînée ? répond du PDF ?). Aucune revue de code "
    "ni test automatisé demandé.",
    "Source Validation Score": "Source unique et identifiée (Brochure-EMSI.pdf). Une hallucination "
    "(accréditation « MIT ») a été détectée puis corrigée. Le corpus n'a pas été relu page par page "
    "contre le PDF et il n'existe pas de jeu de questions de référence.",
    "Auditability Score": "Transcription complète disponible, fichiers et chemins cités, décisions "
    "expliquées dans les réponses. Les appels d'outils ne figurent pas dans l'export.",
    "Final Output Traceability": "Chaque fichier modifié peut être relié à une demande, mais le projet "
    "n'est pas sous Git : aucun commit ne date ni n'isole les contributions.",
}

TIMELINE = [
    ("03/11/2026", "Mot de passe oublié connecté à Gmail, page de réinitialisation dans l'app, "
     "envoi répété de l'email."),
    ("17/11/2026", "Implémentation du plan « Lab EMSI Chatbot (RAG texte) » : FastAPI, Qdrant, Ollama."),
    ("23/11/2026", "Correction inscription / connexion (DNS Supabase cloud vers Supabase local), "
     "analyse complète du PDF EMSI et ingestion RAG."),
    ("Fin 11/2026", "Réponses incomplètes corrigées (recherche multi-requêtes, sections FAQ), "
     "duplication du projet LAKHDAR vers RIJALI, lancements."),
    ("21/12/2026", "Ajout de la fonctionnalité audio (Whisper local) et photo (modèle vision "
     "qwen2.5vl), correction de la compatibilité PyAV, arrêt des serveurs."),
    ("21-22/12/2026", "Questions de compréhension (IA locale, entraînement, RAG), corrigé des "
     "questions de contrôle, audit LLMography."),
]

CONTRIBUTION = [
    ["Dimension", "Humain", "IA (assistant de code)"],
    ["Idées et objectifs", "Toutes les fonctionnalités", "Propositions d'amélioration"],
    ["Architecture", "Contraintes implicites", "Choix complets (RAG, Supabase local, Ollama, Whisper)"],
    ["Code", "Aucune ligne écrite visible", "~100 % (Flutter, FastAPI, scripts)"],
    ["Débogage", "Signalement + captures d'écran", "Diagnostic et correction"],
    ["Données", "PDF source fourni", "Extraction, structuration, ingestion"],
    ["Validation", "Tests manuels dans l'UI", "Tests HTTP, flutter analyze"],
    ["Documentation", "Questions de contrôle fournies", "Explications et corrigés"],
]


def build_chart() -> None:
    names = [k for k, _ in KPIS][::-1]
    values = [v for _, v in KPIS][::-1]
    bar_colors = ["#2E7D32" if v > 80 else "#1F3A68" if v > 60 else "#C77700" if v > 40 else "#C62828"
                  for v in values]
    fig, ax = plt.subplots(figsize=(8, 3.8), dpi=160)
    bars = ax.barh(names, values, color=bar_colors)
    ax.set_xlim(0, 100)
    for x in (20, 40, 60, 80):
        ax.axvline(x, color="#DDDDDD", lw=0.8, zorder=0)
    for bar, value in zip(bars, values):
        ax.text(value + 1.5, bar.get_y() + bar.get_height() / 2, f"{value}/100",
                va="center", fontsize=9)
    ax.set_xlabel("Score (0-20 très faible, 21-40 faible, 41-60 modéré, 61-80 bon, 81-100 fort)",
                  fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=9)
    fig.tight_layout()
    fig.savefig(CHART_PATH)
    plt.close(fig)


def styled_table(data, col_widths, header=True):
    table = Table(data, colWidths=col_widths, repeatRows=1 if header else 0)
    style = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8C4D6")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ACCENT]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        style += [
            ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]
    table.setStyle(TableStyle(style))
    return table


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawString(2 * cm, 1.2 * cm, "Audit LLMography - smart_app_pi_lakhdar")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf() -> None:
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=styles["Heading1"], textColor=PRIMARY, fontSize=16, spaceAfter=8)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], textColor=PRIMARY, fontSize=12.5,
                        spaceBefore=10, spaceAfter=6)
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9.5, leading=13.5)
    cell = ParagraphStyle("cell", parent=body, fontSize=8.8, leading=11.5)
    title = ParagraphStyle("title", parent=styles["Title"], textColor=PRIMARY, fontSize=22,
                           alignment=TA_CENTER, spaceAfter=4)
    subtitle = ParagraphStyle("subtitle", parent=body, alignment=TA_CENTER, textColor=colors.grey,
                              fontSize=10.5)
    label_style = ParagraphStyle("label", parent=body, alignment=TA_CENTER, fontSize=40,
                                 leading=46, textColor=LABEL_COLOR, fontName="Helvetica-Bold")
    label_text = ParagraphStyle("labeltext", parent=body, alignment=TA_CENTER, fontSize=13,
                                leading=17, fontName="Helvetica-Bold", textColor=PRIMARY)

    def p(text, style=cell):
        return Paragraph(text, style)

    story = [
        Paragraph("Rapport d'audit LLMography", title),
        Paragraph("Projet <b>smart_app_pi_lakhdar</b> - Application Flutter + Supabase + Chatbot RAG EMSI",
                  subtitle),
        Paragraph("Trace analysée : conversation Humain-IA (assistant de code) du 03/11/2026 au 22/12/2026",
                  subtitle),
        Spacer(1, 0.6 * cm),
    ]

    label_box = Table(
        [[Paragraph("C", label_style)],
         [Paragraph("Co-produit Humain-IA", label_text)],
         [p("Caractérisation précise : <b>initié et dirigé par l'humain, exécuté par l'IA</b> "
            "(tendance D pour la production du code).", ParagraphStyle("c", parent=cell,
                                                                         alignment=TA_CENTER))]],
        colWidths=[12 * cm],
    )
    label_box.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 1.5, LABEL_COLOR),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF6E5")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [Paragraph("Label LLMography recommandé", h2), label_box, Spacer(1, 0.4 * cm)]

    story.append(Paragraph("1. Vue d'ensemble de la conversation", h1))
    overview = [
        ["Indicateur", "Valeur"],
        ["Type de conversation", p("Développement logiciel, débogage, mise en service, "
                                   "ingénierie de données (RAG), explications techniques")],
        ["Durée", "03/11/2026 - 22/12/2026 (environ 7 semaines, 6 sessions)"],
        ["Prompts humains explicites", "31 (+ ~19 entrées système, horodatages ou pièces jointes)"],
        ["Entrées produites par l'IA", "349 (réponses et étapes d'outils)"],
        ["Artefacts produits", p("App Flutter (auth, reset password, chatbot audio/photo), backend "
                                 "FastAPI RAG, corpus EMSI, configuration Supabase, copie RIJALI")],
        ["Niveau de dépendance à l'IA", "Élevé"],
        ["Risque de confidentialité", "Faible"],
    ]
    story.append(styled_table(overview, [5.2 * cm, 11.3 * cm]))

    story.append(Paragraph("2. Résumé de l'interaction", h2))
    story.append(Paragraph(
        "L'humain a conduit le projet par objectifs successifs et par retours de test : chaque étape "
        "commence par une demande fonctionnelle formulée en langage courant, souvent accompagnée d'une "
        "capture d'écran de l'erreur observée. L'IA a pris en charge l'analyse, l'architecture, "
        "l'écriture de l'intégralité du code, la configuration de l'infrastructure (Docker, Supabase "
        "local, Qdrant, Ollama) et la vérification technique. En fin de parcours, l'humain a posé des "
        "questions critiques sur la nature de l'IA (locale, entraînée, source des réponses), ce qui "
        "montre une volonté de compréhension et de contrôle.", body))

    story.append(Paragraph("3. Chronologie (trajectoire de décision)", h2))
    story.append(styled_table([["Date", "Étape"]] + [[d, p(t)] for d, t in TIMELINE],
                              [2.8 * cm, 13.7 * cm]))

    story.append(Paragraph("4. Tableau de bord des KPI", h1))
    story.append(Image(str(CHART_PATH), width=16.5 * cm, height=7.8 * cm))
    kpi_rows = [["KPI", "Score", "Justification"]]
    kpi_rows += [[p(f"<b>{k}</b>"), f"{v}/100", p(KPI_EXPLANATIONS[k])] for k, v in KPIS]
    kpi_rows += [
        [p("<b>AI Dependency Level</b>"), "Élevé",
         p("L'IA a produit l'essentiel du code et des choix d'architecture ; l'humain n'a pas écrit "
           "de code visible dans la trace.")],
        [p("<b>Privacy Risk Level</b>"), "Faible",
         p("IA locale (Ollama), Supabase local avec clés de démonstration, brochure publique. Seuls "
           "des noms (LAKHDAR, RIJALI) et l'usage de Gmail apparaissent ; aucun secret dans le code.")],
    ]
    story.append(styled_table(kpi_rows, [4.3 * cm, 1.7 * cm, 10.5 * cm]))

    story.append(Paragraph("5. Analyse de la contribution Humain-IA", h1))
    story.append(styled_table([[p(c) for c in row] if i else row for i, row in enumerate(CONTRIBUTION)],
                              [3.6 * cm, 5.4 * cm, 7.5 * cm]))

    story.append(Paragraph("6. Points forts", h2))
    for item in [
        "Initiative humaine forte : toutes les fonctionnalités sont demandées par l'utilisateur.",
        "Boucle de retour efficace : les captures d'écran d'erreurs ont permis des diagnostics rapides.",
        "Exigence de qualité : refus des réponses incomplètes du chatbot, ce qui a amélioré le RAG.",
        "Esprit critique en fin de projet : questions sur l'IA locale, l'entraînement et la source des réponses.",
        "Confidentialité : architecture 100 % locale, aucune donnée envoyée à un LLM cloud par l'application.",
    ]:
        story.append(Paragraph(f"&bull; {item}", body))

    story.append(Paragraph("7. Faiblesses et risques", h2))
    for item in [
        "Prompts souvent trop courts ou ambigus, qui obligent l'IA à deviner l'intention.",
        "Aucune ligne de code écrite ou relue par l'humain dans la trace : risque de maîtrise "
        "insuffisante du projet lors d'une soutenance.",
        "Pas de gestion de versions (Git) : impossible de dater ou d'isoler chaque contribution.",
        "Validation limitée : pas de tests automatisés, pas de jeu de questions de référence pour le chatbot.",
        "Fonctionnalité photo non testée de bout en bout (modèle vision téléchargé à 70 %).",
    ]:
        story.append(Paragraph(f"&bull; {item}", body))

    story.append(Paragraph("8. Interprétation de l'audit", h2))
    story.append(Paragraph(
        "Le profil observé correspond au label <b>C - Co-produit Humain-IA</b> : l'humain apporte "
        "l'intention, le périmètre, les retours de test et la validation fonctionnelle, tandis que "
        "l'IA assure l'exécution technique. Le label B (dirigé par l'humain) n'est pas retenu, car les "
        "décisions d'architecture et la totalité du code proviennent de l'IA. Le label D n'est pas "
        "retenu non plus, car la trajectoire reste pilotée par l'humain du début à la fin et chaque "
        "itération répond à un retour de sa part.", body))

    story.append(Paragraph("9. Recommandations", h2))
    for item in [
        "Formuler des prompts avec contexte, résultat attendu et critère de réussite.",
        "Initialiser un dépôt Git et committer après chaque fonctionnalité.",
        "Relire et expliquer soi-même les fichiers clés (main.dart, chatbot_page.dart, agent.py).",
        "Créer un jeu de 30 à 40 questions de référence sur la brochure pour mesurer la qualité du chatbot.",
        "Terminer le téléchargement de qwen2.5vl:3b et tester l'envoi de photo de bout en bout.",
    ]:
        story.append(Paragraph(f"&bull; {item}", body))

    story.append(KeepTogether([Paragraph("10. Limites de cet audit", h2), Paragraph(
        "Les scores sont des estimations qualitatives fondées sur la trace disponible ; ils ne "
        "constituent ni une preuve d'auteur ni une mesure de l'exactitude du code. Les actions hors "
        "conversation (modifications manuelles, autres outils) ne sont pas visibles. Cet audit a été "
        "réalisé par l'assistant IA ayant lui-même participé à la conversation : une revue par un "
        "évaluateur indépendant ou par la plateforme llmography.ai est recommandée. Référence : "
        "<i>LLMography: Transforming Human-AI Conversations into Traceability, Oversight, and "
        "Auditability Indicators</i>, arXiv:2606.29437.", body)]))

    doc = SimpleDocTemplate(str(PDF_PATH), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                            title="Audit LLMography - smart_app_pi_lakhdar", author="Audit LLMography")
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)


if __name__ == "__main__":
    build_chart()
    build_pdf()
    print(PDF_PATH)
