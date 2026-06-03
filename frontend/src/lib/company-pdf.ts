import { jsPDF } from "jspdf";

import type { CompanyProfileView } from "@/lib/brvm-data";
import type { PackPrefs } from "@/lib/pack-prefs";
import { LEVEL_LABELS, STYLE_LABELS } from "@/lib/pack-prefs";

const MARGIN = 14;
const LINE = 6;

export function downloadCompanyPdf(company: CompanyProfileView, prefs: PackPrefs) {
  const doc = new jsPDF({ unit: "mm", format: "a4" });
  const pageWidth = doc.internal.pageSize.getWidth();
  const contentWidth = pageWidth - MARGIN * 2;
  let y = MARGIN;

  doc.setFillColor(15, 23, 42);
  doc.rect(0, 0, pageWidth, 28, "F");
  doc.setTextColor(245, 240, 230);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(18);
  doc.text(`BRVM Insight - ${company.ticker}`, MARGIN, 12);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(10);
  doc.text(company.fullName ?? company.name, MARGIN, 19);
  doc.text(`${company.sector} - ${company.country}`, MARGIN, 24);
  y = 38;

  doc.setTextColor(20, 20, 20);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(12);
  doc.text(`Verdict : ${company.recommendation ?? "Analyse en attente"}  |  Score ${company.score ?? "n/a"}/100`, MARGIN, y);
  y += LINE + 2;

  y = section(doc, "Resume de l'agent", company.summary, y, contentWidth);
  y = section(doc, "Apercu de l'analyse", company.markdownPreview, y, contentWidth);

  y = ensureSpace(doc, y, 30);
  heading(doc, "Indicateurs cles", y);
  y += LINE + 1;
  doc.setFont("helvetica", "normal");
  doc.setFontSize(10);
  const stats: Array<[string, string]> = [
    ["Cours", company.price !== null ? `${company.price.toLocaleString("fr-FR")} FCFA` : "n/a"],
    ["Variation", company.priceChange !== null ? `${company.priceChange > 0 ? "+" : ""}${company.priceChange}%` : "n/a"],
    ["Confiance", company.confidence !== null ? `${Math.round(company.confidence * 100)}%` : "n/a"],
    ["Source", company.sourceDomain],
  ];
  stats.forEach(([key, value]) => {
    doc.setTextColor(110, 110, 110);
    doc.text(key, MARGIN, y);
    doc.setTextColor(20, 20, 20);
    doc.text(value, MARGIN + 50, y);
    y += LINE - 1;
  });
  y += 2;

  y = bulletSection(doc, "Facteurs positifs", company.positiveFactors, y, contentWidth);
  y = bulletSection(doc, "Risques", company.risks, y, contentWidth);
  y = bulletSection(doc, "Limitations", company.limitations, y, contentWidth);

  const pageHeight = doc.internal.pageSize.getHeight();
  doc.setDrawColor(220);
  doc.line(MARGIN, pageHeight - 18, pageWidth - MARGIN, pageHeight - 18);
  doc.setFontSize(8);
  doc.setTextColor(120);
  doc.text(`Niveau ${LEVEL_LABELS[prefs.level]} - Style ${STYLE_LABELS[prefs.style]} - Genere le ${new Date().toLocaleDateString("fr-FR")}`, MARGIN, pageHeight - 12);
  doc.text("BRVM Insight - aide a la decision, pas un conseil d'investissement personnalise.", MARGIN, pageHeight - 7);

  doc.save(`BRVM-Insight-${company.ticker}.pdf`);
}

function section(doc: jsPDF, title: string, body: string, y: number, width: number): number {
  y = ensureSpace(doc, y, 20);
  heading(doc, title, y);
  y += LINE + 1;
  doc.setFont("helvetica", "normal");
  doc.setFontSize(10);
  doc.setTextColor(40, 40, 40);
  const lines = doc.splitTextToSize(body, width) as string[];
  lines.forEach((line) => {
    y = ensureSpace(doc, y, 8);
    doc.text(line, MARGIN, y);
    y += LINE - 1;
  });
  return y + 3;
}

function bulletSection(doc: jsPDF, title: string, items: string[], y: number, width: number): number {
  if (!items.length) return y;
  y = ensureSpace(doc, y, 16);
  heading(doc, title, y);
  y += LINE + 1;
  doc.setFont("helvetica", "normal");
  doc.setFontSize(10);
  doc.setTextColor(40, 40, 40);
  items.forEach((item) => {
    const lines = doc.splitTextToSize(`- ${item}`, width - 4) as string[];
    lines.forEach((line, index) => {
      y = ensureSpace(doc, y, 8);
      doc.text(line, MARGIN + (index === 0 ? 0 : 4), y);
      y += LINE - 1;
    });
  });
  return y + 3;
}

function heading(doc: jsPDF, text: string, y: number) {
  doc.setFont("helvetica", "bold");
  doc.setFontSize(12);
  doc.setTextColor(15, 23, 42);
  doc.text(text, MARGIN, y);
}

function ensureSpace(doc: jsPDF, y: number, needed: number): number {
  const pageHeight = doc.internal.pageSize.getHeight();
  if (y + needed > pageHeight - 22) {
    doc.addPage();
    return MARGIN;
  }
  return y;
}
