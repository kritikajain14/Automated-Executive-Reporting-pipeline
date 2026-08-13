const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, ImageRun,
  Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  AlignmentType, PageOrientation
} = require("docx");

const kpis = JSON.parse(fs.readFileSync("output/kpi_summary.json"));
const narrative = fs.readFileSync("output/narrative.txt", "utf-8").trim();
const chart = fs.readFileSync("output/revenue_trend.png");

const NAVY = "1F2937";
const ACCENT = "B03030";
const GREY = "6B7280";

function hr() {
  return new Paragraph({
    border: { bottom: { color: "D1D5DB", space: 1, style: BorderStyle.SINGLE, size: 6 } },
    spacing: { after: 200 },
  });
}

function kpiTable() {
  const header = ["Region", "Latest Week Rev.", "Trailing 4-Wk Avg", "% vs Trailing Avg"];
  const widths = [2400, 2400, 2400, 2400];

  const makeCell = (text, opts = {}) => new TableCell({
    width: { size: opts.width || 2400, type: WidthType.DXA },
    shading: opts.header ? { type: ShadingType.CLEAR, fill: NAVY } : undefined,
    children: [new Paragraph({
      alignment: opts.header ? AlignmentType.CENTER : AlignmentType.LEFT,
      children: [new TextRun({
        text,
        bold: opts.header || opts.bold,
        color: opts.header ? "FFFFFF" : (opts.color || "111827"),
        size: 20,
      })],
    })],
  });

  const rows = [
    new TableRow({ children: header.map((h, i) => makeCell(h, { header: true, width: widths[i] })) }),
    ...kpis.region_performance.map(r => new TableRow({
      children: [
        makeCell(r.region, { bold: true, width: widths[0] }),
        makeCell(`$${r.latest_week_revenue.toLocaleString()}`, { width: widths[1] }),
        makeCell(`$${r.trailing_4wk_avg.toLocaleString()}`, { width: widths[2] }),
        makeCell(`${r.pct_vs_trailing_avg > 0 ? "+" : ""}${r.pct_vs_trailing_avg}%`, {
          width: widths[3],
          color: r.pct_vs_trailing_avg < 0 ? "B03030" : "1E7A3D",
          bold: true,
        }),
      ],
    })),
  ];

  return new Table({
    columnWidths: widths,
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA },
    rows,
  });
}

const doc = new Document({
  sections: [{
    properties: { page: { size: { width: 12240, height: 15840 } } }, // US Letter
    children: [
      new Paragraph({
        children: [new TextRun({ text: "NovaWell", bold: true, size: 20, color: GREY })],
      }),
      new Paragraph({
        spacing: { after: 60 },
        children: [new TextRun({
          text: "Weekly Executive Report",
          bold: true, size: 44, color: NAVY,
        })],
      }),
      new Paragraph({
        spacing: { after: 240 },
        children: [new TextRun({
          text: `Week ${kpis.report_week}  |  Generated automatically from SQL KPI extraction + Gemini-written narrative`,
          italics: true, size: 20, color: GREY,
        })],
      }),
      hr(),

      new Paragraph({
        heading: HeadingLevel.HEADING_1,
        spacing: { before: 120, after: 120 },
        children: [new TextRun({ text: "Executive Summary", bold: true, color: NAVY })],
      }),
      new Paragraph({
        spacing: { after: 240, line: 300 },
        children: [new TextRun({ text: narrative, size: 22 })],
      }),

      new Paragraph({
        heading: HeadingLevel.HEADING_1,
        spacing: { before: 120, after: 120 },
        children: [new TextRun({ text: "Revenue Trend by Region", bold: true, color: NAVY })],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { after: 240 },
        children: [new ImageRun({ type: "png", data: chart, transformation: { width: 560, height: 311 } })],
      }),

      new Paragraph({
        heading: HeadingLevel.HEADING_1,
        spacing: { before: 120, after: 120 },
        children: [new TextRun({ text: "Region Performance vs. Trailing 4-Week Average", bold: true, color: NAVY })],
      }),
      kpiTable(),

      new Paragraph({
        spacing: { before: 320 },
        children: [new TextRun({
          text: "Pipeline: raw sales export -> SQL KPI queries -> Gemini API narrative generation -> this report. Regenerated weekly with no manual analysis.",
          italics: true, size: 18, color: GREY,
        })],
      }),
    ],
  }],
});

Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync("output/NovaWell_Weekly_Executive_Report.docx", buf);
  console.log("Report written.");
});
