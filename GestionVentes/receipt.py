"""
Génération du reçu de vente au format PDF (pour envoi par email au client).

Utilise reportlab pour produire un document PDF propre et lisible.
"""

import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# Nom de la pharmacie (adaptez si besoin)
PHARMACIE_NOM = "GestionPharmacie"
PHARMACIE_INFO = "Pharmacie de référence\nTel: +229 00 00 00 00\ncontact@GestionPharmacie.local"


def _build_styles():
    """Construit et retourne les styles utilisés dans le PDF."""
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'ReceiptTitle',
        parent=styles['Title'],
        fontSize=20,
        leading=24,
        alignment=TA_CENTER,
        spaceAfter=6,
        textColor=colors.HexColor('#1f6feb'),
    )
    subtitle_style = ParagraphStyle(
        'ReceiptSubtitle',
        parent=styles['Normal'],
        fontSize=12,
        leading=16,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#444444'),
        spaceAfter=12,
    )
    info_style = ParagraphStyle(
        'ReceiptInfo',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#333333'),
    )
    header_cell = ParagraphStyle(
        'HeaderCell',
        parent=styles['Normal'],
        fontSize=10,
        leading=12,
        textColor=colors.white,
        fontName='Helvetica-Bold',
        alignment=TA_CENTER,
    )
    body_cell = ParagraphStyle(
        'BodyCell',
        parent=styles['Normal'],
        fontSize=10,
        leading=12,
        alignment=TA_CENTER,
    )
    total_style = ParagraphStyle(
        'TotalStyle',
        parent=styles['Normal'],
        fontSize=12,
        leading=14,
        fontName='Helvetica-Bold',
        alignment=TA_RIGHT,
    )
    footer_style = ParagraphStyle(
        'FooterStyle',
        parent=styles['Normal'],
        fontSize=9,
        leading=12,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#777777'),
    )
    return {
        'title': title_style,
        'subtitle': subtitle_style,
        'info': info_style,
        'header_cell': header_cell,
        'body_cell': body_cell,
        'total': total_style,
        'footer': footer_style,
    }


def generer_recu_pdf(vente, details, client_email=None):
    """
    Génère un reçu de vente PDF en mémoire.

    Paramètres :
        vente        : instance du modèle Vente.
        details      : liste de dicts avec
                       {'medicament', 'quantite', 'prix_unitaire', 'total'}
        client_email : email du client (optionnel, affiché si fourni)

    Retourne un objet bytes contenant le PDF.
    """
    styles = _build_styles()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title=f"Reçu de vente #{vente.id_Vente}",
        author=PHARMACIE_NOM,
    )

    moyen_paiement = dict(vente.MOYEN_PAIEMENT_CHOICES).get(
        vente.moyen_paiement, vente.moyen_paiement
    )
    statut_paiement = dict(vente.STATUT_PAIEMENT_CHOICES).get(
        vente.statut_paiement, vente.statut_paiement
    )
    date_vente = vente.dateVente.strftime("%d/%m/%Y %H:%M") if vente.dateVente else "Non spécifiée"

    # --- Informations du vendeur ---
    vendeur = getattr(vente, 'id_User', None)
    vendeur_nom = ""
    vendeur_identifiant = ""
    if vendeur is not None:
        prenom = (vendeur.first_name or "").strip()
        nom = (vendeur.last_name or "").strip()
        vendeur_nom = f"{prenom} {nom}".strip() or vendeur.username
        vendeur_identifiant = getattr(vendeur, 'username', '') or str(getattr(vendeur, 'id', ''))

    # Identifiant unique du reçu
    identifiant_recu = f"REC-{vente.id_Vente:06d}"

    # --- En-tête ---
    elements = []
    elements.append(Paragraph("Reçu de Vente", styles['title']))
    elements.append(Paragraph(PHARMACIE_NOM, styles['subtitle']))

    # --- Informations vente ---
    info_data = [
        [Paragraph("<b>Identifiant reçu:</b>", styles['info']),
         Paragraph(identifiant_recu, styles['info'])],
        [Paragraph("<b>Numéro de vente:</b>", styles['info']),
         Paragraph(str(vente.id_Vente), styles['info'])],
        [Paragraph("<b>Vendeur:</b>", styles['info']),
         Paragraph(vendeur_nom, styles['info'])],
        [Paragraph("<b>Identifiant vendeur:</b>", styles['info']),
         Paragraph(vendeur_identifiant, styles['info'])],
        [Paragraph("<b>Date:</b>", styles['info']),
         Paragraph(date_vente, styles['info'])],
        [Paragraph("<b>Moyen de paiement:</b>", styles['info']),
         Paragraph(moyen_paiement, styles['info'])],
        [Paragraph("<b>Statut paiement:</b>", styles['info']),
         Paragraph(statut_paiement, styles['info'])],
        [Paragraph("<b>Référence paiement:</b>", styles['info']),
         Paragraph(vente.reference_paiement or "N/A", styles['info'])],
    ]
    if client_email:
        info_data.append([
            Paragraph("<b>Email client:</b>", styles['info']),
            Paragraph(client_email, styles['info']),
        ])

    info_table = Table(info_data, colWidths=[55 * mm, 100 * mm])
    info_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LINEBELOW', (0, -1), (-1, -1), 0.5, colors.HexColor('#cccccc')),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 8 * mm))

    # --- Tableau des articles ---
    header = [
        Paragraph("Médicament", styles['header_cell']),
        Paragraph("Quantité", styles['header_cell']),
        Paragraph("Prix unitaire", styles['header_cell']),
        Paragraph("Total", styles['header_cell']),
    ]
    rows = [header]

    for d in details:
        rows.append([
            Paragraph(str(d.get('medicament', '')), styles['body_cell']),
            Paragraph(str(d.get('quantite', '')), styles['body_cell']),
            Paragraph(f"{float(d.get('prix_unitaire', 0)):.2f}", styles['body_cell']),
            Paragraph(f"{float(d.get('total', 0)):.2f}", styles['body_cell']),
        ])

    # Ligne totale
    rows.append([
        Paragraph("", styles['body_cell']),
        Paragraph("", styles['body_cell']),
        Paragraph("<b>TOTAL</b>", styles['total']),
        Paragraph(f"<b>{float(vente.totalVente):.2f}</b>", styles['total']),
    ])

    table = Table(rows, colWidths=[70 * mm, 30 * mm, 35 * mm, 35 * mm], repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f6feb')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#bbbbbb')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#eef4ff')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 8 * mm))

    # --- Pied de page ---
    elements.append(Paragraph("Merci pour votre achat !", styles['footer']))
    elements.append(Paragraph(PHARMACIE_INFO, styles['footer']))
    elements.append(Paragraph(
        "Ce reçu a été généré automatiquement par GestionPharmacie.",
        styles['footer'],
    ))

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
