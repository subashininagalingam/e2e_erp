"""ReportLab PDF rendering for fee invoices, receipts, EMI receipts and credit notes."""
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from core.branding import brand_rl
from core.models import OrganizationSettings
from core.utils import inr_format

RED = colors.HexColor("#C8102E")
GREEN = colors.HexColor("#1B9E5A")
GREY = colors.HexColor("#5B6470")
LIGHT = colors.HexColor("#F2F4F7")

TITLES = {
    "FEE_INVOICE": "FEE INVOICE",
    "RECEIPT": "PAYMENT RECEIPT",
    "EMI_RECEIPT": "EMI PAYMENT RECEIPT",
    "CREDIT_NOTE": "CREDIT NOTE / REFUND",
}


def money(v):
    return f"Rs. {inr_format(v)}"


def _watermark(text):
    def draw(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica-Bold", 80)
        canvas.setFillColor(colors.Color(0.85, 0.85, 0.85, alpha=0.35))
        canvas.translate(A4[0] / 2, A4[1] / 2)
        canvas.rotate(35)
        canvas.drawCentredString(0, 0, text)
        canvas.restoreState()
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(GREY)
        canvas.drawCentredString(A4[0] / 2, 10 * mm, "This is a computer-generated document.")
        canvas.restoreState()

    return draw


def render_pdf(invoice):
    org = OrganizationSettings.load()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=18 * mm,
                            title=f"{TITLES[invoice.doc_type]} {invoice.number or 'DRAFT'}", author=org.org_name)
    ss = getSampleStyleSheet()
    small = ParagraphStyle("small", parent=ss["Normal"], fontSize=8.5, textColor=GREY, leading=11)
    body = ParagraphStyle("body", parent=ss["Normal"], fontSize=9.5, leading=13)
    bold = ParagraphStyle("bold", parent=body, fontName="Helvetica-Bold")
    brand = ParagraphStyle("brand", parent=ss["Title"], fontSize=17, textColor=RED, alignment=0, spaceAfter=0, leading=20)
    title = ParagraphStyle("title", parent=ss["Title"], fontSize=15, textColor=colors.HexColor("#1b1f27"), alignment=0)
    right = ParagraphStyle("right", parent=body, alignment=2)

    contact = [org.address.replace("\n", "<br/>")] if org.address else []
    contact.append(f"Email: {org.official_email}" + (f" | Phone: {org.phone}" if org.phone else ""))
    if org.website:
        contact.append(f"Web: {org.website}")
    if org.registration_note:
        contact.append(org.registration_note)
    if org.tax_enabled and org.tax_registration_number:
        contact.append(f"{org.tax_label} No: {org.tax_registration_number}")

    story = []
    header = Table([[Paragraph(brand_rl(org.org_name), brand), Paragraph("<br/>".join(contact), ParagraphStyle("c", parent=small, alignment=2))]],
                   colWidths=[95 * mm, 83 * mm])
    header.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, 0), 1.5, GREEN), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story += [header, Spacer(1, 6 * mm), Paragraph(TITLES[invoice.doc_type] + (" (REVISED)" if invoice.revision else ""), title), Spacer(1, 2 * mm)]

    adm = invoice.admission
    meta_rows = [
        [Paragraph("Document No", small), Paragraph(invoice.number or "DRAFT - not issued", bold),
         Paragraph("Issue date", small), Paragraph(f"{invoice.issue_date:%d %b %Y}" if invoice.issue_date else "-", bold)],
        [Paragraph("Student ID", small), Paragraph(adm.student.student_id, bold),
         Paragraph("Due date", small), Paragraph(f"{invoice.due_date:%d %b %Y}" if invoice.due_date else "-", bold)],
    ]
    meta = Table(meta_rows, colWidths=[28 * mm, 62 * mm, 28 * mm, 60 * mm])
    meta.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 4)]))
    story += [meta, Spacer(1, 4 * mm)]

    bill = [Paragraph("<b>Billed to</b>", small), Paragraph(invoice.bill_to_name, bold), Paragraph(invoice.bill_to_email, body)]
    if invoice.bill_to_mobile:
        bill.append(Paragraph(f"Mobile: {invoice.bill_to_mobile}", body))
    course = [Paragraph("<b>Course</b>", small), Paragraph(adm.course_name or adm.course.name, bold)]
    if adm.batch_name:
        course.append(Paragraph(f"Batch: {adm.batch_name}", body))
    two = Table([[bill, course]], colWidths=[89 * mm, 89 * mm])
    two.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story += [two, Spacer(1, 5 * mm)]

    rows = [["#", "Description", "Amount"]]
    for i, item in enumerate(invoice.items.all(), 1):
        rows.append([str(i), Paragraph(item.description, body), money(item.amount)])
    items = Table(rows, colWidths=[10 * mm, 126 * mm, 42 * mm])
    items.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1b1f27")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("ALIGN", (2, 0), (2, -1), "RIGHT"), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D0D5DD")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story += [items, Spacer(1, 3 * mm)]

    sums = [["Subtotal", money(invoice.subtotal)]]
    if invoice.discount:
        sums.append(["Discount", f"- {money(invoice.discount)}"])
    if invoice.tax_percent:
        sums.append([f"{invoice.tax_label or 'Tax'} ({invoice.tax_percent}%)", money(invoice.tax_amount)])
    sums.append(["Total", money(invoice.total)])
    if invoice.doc_type == "FEE_INVOICE":
        sums.append(["Amount received to date", money(invoice.amount_received)])
        sums.append(["Outstanding balance", money(invoice.balance)])
    elif invoice.doc_type in ("RECEIPT", "EMI_RECEIPT"):
        sums.append(["Amount received (verified)", money(invoice.amount_received)])
        sums.append(["Remaining balance on admission", money(invoice.balance)])
    totals = Table(sums, colWidths=[118 * mm, 60 * mm], hAlign="RIGHT")
    last = len(sums) - 1
    totals.setStyle(TableStyle([
        ("ALIGN", (1, 0), (1, -1), "RIGHT"), ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"), ("LINEABOVE", (0, 0), (-1, 0), 0.6, GREY),
        ("FONTNAME", (0, last), (-1, last), "Helvetica-Bold"), ("TEXTCOLOR", (0, last), (-1, last), RED),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story += [totals, Spacer(1, 5 * mm)]

    pay = [["Payment method", invoice.payment_method or "-"], ["Payment reference", invoice.payment_reference or "-"],
           ["Payment status", invoice.payment_status_text or "-"]]
    pt = Table(pay, colWidths=[40 * mm, 138 * mm])
    pt.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 9), ("TEXTCOLOR", (0, 0), (0, -1), GREY), ("BOTTOMPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, -1), 2)]))
    story += [pt]
    if invoice.notes:
        story += [Spacer(1, 3 * mm), Paragraph("<b>Notes</b>", small), Paragraph(invoice.notes.replace("\n", "<br/>"), body)]
    if invoice.terms:
        story += [Spacer(1, 4 * mm), Paragraph("<b>Terms &amp; Conditions</b>", small), Paragraph(invoice.terms.replace("\n", "<br/>"), small)]
    sign = Table([["", Paragraph(f"<b>{org.signatory_name}</b><br/>{org.signatory_title}<br/>Authorized Signatory", right)]], colWidths=[100 * mm, 78 * mm])
    sign.setStyle(TableStyle([("LINEABOVE", (1, 0), (1, 0), 0.6, GREY), ("TOPPADDING", (0, 0), (-1, -1), 18)]))
    story += [Spacer(1, 8 * mm), sign]

    mark = "DRAFT" if invoice.status == "DRAFT" else ("CANCELLED" if invoice.status == "CANCELLED" else "")
    cb = _watermark(mark)
    doc.build(story, onFirstPage=cb, onLaterPages=cb)
    return buf.getvalue()