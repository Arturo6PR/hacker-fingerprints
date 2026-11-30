import fs from "node:fs/promises";
import path from "node:path";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const ROOT = "/workspace/scratch/c9a04b2b6a57";
const DRAFT = path.join(ROOT, ".presentation-draft");
const OUT = path.join(ROOT, "part_a", "presentation");
const FONT = "DejaVu Sans";
const C = {
  ink: "#202A33",
  body: "#35424D",
  muted: "#65717C",
  accent: "#3B5B78",
  line: "#D4D9DE",
  wash: "#F2F4F6",
  white: "#FFFFFF",
};
await fs.mkdir(DRAFT, { recursive: true });
await fs.mkdir(OUT, { recursive: true });
const p = Presentation.create({ slideSize: { width: 1280, height: 720 } });

function text(slide, name, value, position, style = {}) {
  const shape = slide.shapes.add({
    name, geometry: "textbox", position, fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  shape.text = value;
  shape.text.style = {
    typeface: FONT, fontSize: "16pt", color: C.body,
    verticalAlignment: "top", wrap: "square", insets: 0, ...style,
  };
  return shape;
}
function rule(slide, name, x, y, w, color = C.line, thickness = 1) {
  return slide.shapes.add({
    name, geometry: "line", position: { left: x, top: y, width: w, height: 0 },
    fill: "none", line: { style: "solid", fill: color, width: thickness },
  });
}
function heading(slide, title, subtitle, number) {
  slide.background.fill = C.white;
  text(slide, "slide-title", title, { left: 70, top: 38, width: 1138, height: 50 },
    { fontSize: "31pt", bold: true, color: C.ink, verticalAlignment: "middle" });
  text(slide, "slide-subtitle", subtitle, { left: 72, top: 93, width: 1120, height: 30 },
    { fontSize: "16pt", color: C.muted, verticalAlignment: "middle" });
  rule(slide, "header-rule", 72, 139, 1136, C.line, 1.2);
  text(slide, "footer", `Part A  |  ${number} / 3`, { left: 1050, top: 678, width: 158, height: 20 },
    { fontSize: "10pt", color: C.muted, alignment: "right", verticalAlignment: "middle" });
}
function sectionLabel(slide, name, value, x, y, w) {
  text(slide, name, value, { left: x, top: y, width: w, height: 28 },
    { fontSize: "17pt", bold: true, color: C.ink, verticalAlignment: "middle" });
}
function styleCell(table, row, col, { header = false, align = col === 0 ? "left" : "center", size = "13pt" } = {}) {
  const cell = table.getCell(row, col);
  cell.fill = header ? C.wash : C.white;
  cell.text.style = {
    typeface: FONT, fontSize: size, color: header ? C.ink : C.body,
    bold: header, alignment: align, verticalAlignment: "middle",
    insets: { left: 10, right: 10, top: 4, bottom: 4 },
  };
}

// Slide 1: source, input checks, and relationship processing.
{
  const s = p.slides.add();
  heading(s, "Part A: Preparing the ATT&CK data", "Source snapshots, record cleaning, and relationship checks", 1);
  sectionLabel(s, "source-heading", "Data source", 74, 164, 500);
  text(s, "source-copy",
    "We used seven MITRE Enterprise ATT&CK STIX JSON releases: v8.2, v10.1, v12.1, v14.1, v16.1, v18.1, and v20.0. Each release is parsed on its own.",
    { left: 74, top: 201, width: 510, height: 100 }, { fontSize: "14.5pt", lineSpacing: 1.05 });
  text(s, "checksum-heading", "Download check", { left: 74, top: 327, width: 500, height: 26 },
    { fontSize: "15pt", bold: true, color: C.ink });
  text(s, "checksum-copy",
    "download_data.py checks each file against its recorded SHA-256 hash before saving it. Cached files are checked again; a mismatch stops the run.",
    { left: 74, top: 360, width: 510, height: 76 }, { fontSize: "13.5pt", lineSpacing: 1.05 });
  text(s, "scope-note",
    "A checksum checks file integrity. It does not show that ATT&CK documents every real-world action.",
    { left: 74, top: 460, width: 510, height: 52 }, { fontSize: "12.5pt", color: C.muted, italic: true });

  sectionLabel(s, "processing-heading", "Processing in prepare_data.py", 646, 164, 560);
  const steps = [
    ["1", "Check the bundle", "Require a STIX bundle with an objects list."],
    ["2", "Keep active records", "Exclude revoked or deprecated groups, techniques, and campaigns; map STIX IDs to ATT&CK IDs."],
    ["3", "Resolve relationships", "Keep active group uses-technique links only when both active endpoints exist."],
    ["4", "Audit and export", "Count excluded or repeated links, then write release-specific group, technique, and link tables."],
  ];
  let y = 207;
  for (const [n, title, desc] of steps) {
    text(s, `step-${n}-number`, `${n}.`, { left: 648, top: y, width: 32, height: 26 },
      { fontSize: "15pt", bold: true, color: C.accent });
    text(s, `step-${n}-title`, title, { left: 686, top: y, width: 500, height: 26 },
      { fontSize: "15pt", bold: true, color: C.ink });
    text(s, `step-${n}-description`, desc, { left: 686, top: y + 28, width: 500, height: 48 },
      { fontSize: "13.5pt", color: C.body, lineSpacing: 1.04 });
    y += 96;
  }
  rule(s, "slide1-bottom-rule", 74, 612, 1132, C.line, 1);
  text(s, "slide1-bottom-note",
    "The output is a release-by-release record of ATT&CK documentation, not a complete record of group activity.",
    { left: 74, top: 626, width: 1050, height: 32 }, { fontSize: "14pt", color: C.muted, verticalAlignment: "middle" });
  s.speakerNotes.text = `Part A begins with seven versioned MITRE Enterprise ATT&CK STIX JSON bundles, from v8.2 through v20.0. The download script verifies each snapshot against its recorded SHA-256 hash, including cached files. This checks that the file matches the expected release snapshot; it does not validate the completeness of ATT&CK's reporting.\n\nThe preparation script first checks that the file has the expected STIX bundle structure. It keeps active intrusion sets, attack patterns, and campaigns, excluding records marked revoked or deprecated. ATT&CK's readable identifiers, such as G0007 and T1059.001, are extracted from the external references, while the STIX IDs are used to resolve the links.\n\nFor a group profile, the relationship must be an active uses link from an intrusion set to an attack pattern, and both endpoints must be active objects in that same release. The audit counts inactive group-use links and links with missing or inactive endpoints. Repeated group-technique pairs are reduced to one pair in the exported link table. The release-specific tables are later combined by complete_part_a.py.\n\nThe result describes what each ATT&CK release documented. It should not be presented as a complete account of every action a threat group took.`;
}

// Slide 2: feature definition, example, parent-level version, and campaign outputs.
{
  const s = p.slides.add();
  heading(s, "Turning relationships into profiles", "The matrix uses a group as a row and an ATT&CK technique as a feature", 2);
  sectionLabel(s, "example-heading", "Example from v20.0: APT28 (G0007)", 74, 166, 650);
  const table = s.tables.add({
    rows: 2, columns: 4, left: 74, top: 205, width: 650, height: 92,
    columnTracks: [
      { mode: "fr", value: 2.25 }, { mode: "fr", value: 1 },
      { mode: "fr", value: 1.35 }, { mode: "fr", value: 1 },
    ],
    values: [["Threat group", "T1059", "T1059.001", "T1003"], ["APT28 (G0007)", "0", "1", "1"]],
  });
  table.borders.assign({ style: "solid", fill: C.line, width: 1 });
  for (let c = 0; c < 4; c++) {
    styleCell(table, 0, c, { header: true, size: "13pt" });
    styleCell(table, 1, c, { size: c === 0 ? "14pt" : "16pt" });
  }
  text(s, "feature-caption",
    "T1059 = Command and Scripting Interpreter; T1059.001 = PowerShell; T1003 = OS Credential Dumping.",
    { left: 74, top: 310, width: 650, height: 48 }, { fontSize: "12.5pt", color: C.muted });

  sectionLabel(s, "binary-heading", "How to read 1 and 0", 74, 381, 650);
  text(s, "binary-copy",
    "A 1 means a qualifying active group–technique link is present in that release. A 0 means no qualifying link was found after our filters. It does not prove the group never used the technique.",
    { left: 74, top: 418, width: 650, height: 92 }, { fontSize: "15pt", lineSpacing: 1.08 });

  rule(s, "right-divider", 770, 170, 0, C.line, 1);
  s.shapes.add({ name: "right-divider-vertical", geometry: "line",
    position: { left: 770, top: 170, width: 0, height: 365 }, fill: "none",
    line: { style: "solid", fill: C.line, width: 1 } });
  sectionLabel(s, "parent-heading", "Parent-level version", 812, 166, 390);
  text(s, "parent-copy",
    "The detailed matrix keeps T1059.001 separate from T1059. In the parent-level matrix, the child maps to T1059. If a group has a link to the parent or any child, it gets one T1059 feature. The detailed link table still retains the original technique ID.",
    { left: 812, top: 205, width: 390, height: 150 }, { fontSize: "14pt", lineSpacing: 1.05 });
  sectionLabel(s, "campaign-heading", "Campaign data", 812, 390, 390);
  text(s, "campaign-copy",
    "Campaign technique and group-attribution links are parsed too. The current CLI does not write campaign CSVs, so a saved handoff still needs an export step.",
    { left: 812, top: 429, width: 390, height: 105 }, { fontSize: "13pt", lineSpacing: 1.04 });
  text(s, "row-feature-note",
    "Parent and child refer to ATT&CK techniques. The matrix rows remain threat groups.",
    { left: 74, top: 550, width: 1128, height: 40 }, { fontSize: "14pt", bold: true, color: C.accent, verticalAlignment: "middle" });
  rule(s, "slide2-bottom-rule", 74, 612, 1132, C.line, 1);
  text(s, "slide2-bottom-note",
    "Detailed profiles are primary; parent-level profiles are a sensitivity check.",
    { left: 74, top: 626, width: 1050, height: 32 }, { fontSize: "14pt", color: C.muted, verticalAlignment: "middle" });
  s.speakerNotes.text = `Each row in the group matrix represents an active ATT&CK intrusion set, which the project treats as a threat group. Each feature column is a technique or sub-technique that appears in at least one qualifying group link. The detailed v20.0 row shown here is APT28: T1059 is zero, while T1059.001 (PowerShell) and T1003 (OS Credential Dumping) are one.\n\nA one means the release contains an active group uses-technique relationship after filtering and endpoint checks. A zero means no qualifying link was found. ATT&CK is a curated knowledge base, so this zero is about documentation in that release, not verified non-use.\n\nWe also prepared a parent-level matrix as a sensitivity version. The feature ID before the period is used for a sub-technique, so T1059.001 maps to T1059. Each group's profile is stored as a set; if more than one detailed link maps to the same parent, it contributes only one parent feature. The detailed links table preserves the original child IDs for traceability. The group rows do not become a parent-child hierarchy.\n\nThe parser identifies campaign-to-technique uses and campaign-to-group attributed-to relationships. These are separate from the threat-group matrix. The current CLI does not write those campaign structures to CSV, so a saved campaign handoff still needs an export step if the team's later analysis requires it.`;
}

// Slide 3: the actual per-release audit and end-to-end checks / handoff.
{
  const s = p.slides.add();
  heading(s, "Release audit and handoff to analysis", "Counts summarize the prepared detailed group profiles in each snapshot", 3);
  const audit = s.tables.add({
    rows: 8, columns: 6, left: 74, top: 164, width: 1132, height: 300,
    columnTracks: [
      { mode: "fr", value: 0.9 }, { mode: "fr", value: 1.05 },
      { mode: "fr", value: 1.35 }, { mode: "fr", value: 1.2 },
      { mode: "fr", value: 1.55 }, { mode: "fr", value: 0.8 },
    ],
    values: [
      ["Release", "Active groups", "Active technique records", "Linked features", "Unique detailed links", "Duplicates"],
      ["8.2", "110", "530", "287", "1,898", "0"],
      ["10.1", "129", "566", "351", "2,680", "0"],
      ["12.1", "134", "594", "388", "3,040", "0"],
      ["14.1", "142", "625", "405", "3,232", "0"],
      ["16.1", "160", "656", "437", "3,769", "0"],
      ["18.1", "172", "691", "488", "4,362", "0"],
      ["20.0", "178", "706", "515", "4,815", "0"],
    ],
  });
  audit.borders.assign({ style: "solid", fill: C.line, width: 1 });
  for (let r = 0; r < 8; r++) {
    for (let c = 0; c < 6; c++) styleCell(audit, r, c, { header: r === 0, size: r === 0 ? "12pt" : "13pt" });
  }
  sectionLabel(s, "validation-heading", "Validation and exceptions", 74, 488, 520);
  text(s, "validation-copy",
    "Per-release links have zero duplicate pairs. Combined tables recheck duplicates and endpoints; matrix memberships are checked against the links. In v20.0, no links have missing or inactive endpoints. Four active groups have empty profiles and remain in the output.",
    { left: 74, top: 524, width: 530, height: 95 }, { fontSize: "12.5pt", lineSpacing: 1.02 });
  sectionLabel(s, "outputs-heading", "Files handed to the team", 646, 488, 560);
  text(s, "outputs-copy",
    "Release tables and combined group, technique, and link files, plus detailed and parent-level matrices. The v20.0 median is 19 links per group. Campaign links are parsed but not exported by the current CLI.",
    { left: 646, top: 524, width: 560, height: 90 }, { fontSize: "12.5pt", lineSpacing: 1.02 });
  text(s, "interpretation-note",
    "Counts describe documentation, not increased group activity. Source: MITRE Enterprise ATT&CK STIX.",
    { left: 74, top: 638, width: 970, height: 22 }, { fontSize: "10.5pt", color: C.muted, verticalAlignment: "middle" });
  s.speakerNotes.text = `This table shows the release audit for the detailed matrix. The active groups rise from 110 in v8.2 to 178 in v20.0. In v20.0 there are 706 active technique records, but 515 linked features: only the techniques that occur in at least one group link become matrix columns. The 4,815 value is the count of unique detailed group-technique pairs. Duplicate pairs are zero in all seven exported link tables.\n\nFour v20.0 groups have no qualifying links. We keep them as empty profiles for auditability. They may need special handling in analyses that require a nonempty vector, and any downstream denominator should be reported.\n\nThe pipeline counts but excludes inactive group-use links and links with missing or inactive endpoints. In v20.0 both counts are zero. Earlier releases have nonzero counts, which are preserved in release_audit.csv. The combined export script checks each release for duplicate pairs and for links whose group or technique is absent from the corresponding release table. The prepared matrix values are compared with the links.\n\nThe current saved handoff includes release-specific tables, combined groups.csv, techniques.csv, links.csv, and detailed and parent-level matrices. Campaign relationships are recognized in the parser but are not written as CSV files by the current CLI. The v20.0 median is 19 distinct detailed links per active group. The release counts should not be interpreted as proof that threat groups used more techniques over time; MITRE's documentation and curation changed across these snapshots.\n\nSources: MITRE Enterprise ATT&CK STIX data and release index, https://github.com/mitre-attack/attack-stix-data/blob/master/index.md. Background: Strom et al. (2020), MITRE ATT&CK: Design and Philosophy, https://attack.mitre.org/docs/ATTACK_Design_and_Philosophy_March_2020.pdf.`;
}

for (const [i, slide] of p.slides.items.entries()) {
  const image = await p.export({ slide, format: "png", scale: 1.5 });
  await fs.writeFile(path.join(DRAFT, `slide-${i + 1}.png`), new Uint8Array(await image.arrayBuffer()));
}
const candidate = path.join(DRAFT, "part-a-candidate.pptx");
await (await PresentationFile.exportPptx(p)).save(candidate);
console.log(JSON.stringify({ candidate, slides: p.slides.items.length, out: OUT }));
