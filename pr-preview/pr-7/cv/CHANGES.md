# CV source reconstruction — Dec 29, 2026

Sources: 2018 snapshot (`cv.tex`, `mandel.bib`, `strings_long.bib`,
`strings_short.bib` from the Jun 5, 2018 email to Viet Anh), published CV PDF
dated Feb 15, 2024 (`/tmp/cv.pdf`), and `pubs_bib.html` from the website repo
(BibTeX as of 2024, with abstracts). Semantic Scholar API returned 429 and
OpenAlex's shared budget was exhausted, so 2024–2026 publications were
verified via Crossref, arXiv, NSF PAR, PMC, dblp, and publisher pages instead.

## mandel.bib (68 → 99 entries)

- Rebuilt from the 86 entries in `pubs_bib.html` (keys, fields, abstracts, pdf
  links preserved). Venue names that `aux2bib` had expanded were
  re-stringified (`icassp`, `interspeech`, `waspaa`, `ismir`, `taslp`,
  `nips`, `spcomm`, `pieee`, `jasa`, `jnmr`, `jmlr`, `tomccap`, `eusipco`,
  `globalsip`, `asru`, `cvprw`, `vldb`, `sapa`, plus new strings below).
- `CobanEtAl2023` (weather monitoring): removed "To appear", added
  pp. 1306–1310, DOI 10.1109/ICASSP48485.2024.10445999, arXiv:2309.16867 and
  its abstract (was empty). Source: Crossref / NSF PAR 10561552.
- 8 entries only in the 2018 snapshot kept at the end under a comment
  (under-review preprints later superseded: GrezesEtAl2018,
  SyedAndMandel2018, NiEtAl2017; patents/misc: mandel2015noise,
  poliner2010methods, athineos2007method, athineos2008method, athineos07).
  None are `\nocite`d.

### New 2024–2025 entries (all with abstracts)

1. `KaifoshEtAl2025` — "A generic non-invasive neuromotor interface for
   human-computer interaction", Nature 645(8081):702–711, 2025.
   DOI 10.1038/s41586-025-09255-w. Author field is Kaifosh, Reardon &
   {CTRL-labs at Reality Labs} with a note that Michael is a consortium
   author (246 authors in Crossref; his name is in the consortium list).
   Abstract from PMC12443603.
2. `SivakumarEtAl2024` — emg2qwerty, NeurIPS 2024 Datasets & Benchmarks,
   vol. 37, pp. 91373–91389, arXiv:2410.20081, code link added.
   Sources: NeurIPS proceedings / arXiv.
3. `KavakiAndMandel2025` — "Audio Sparse-Transformer for Speech
   Classification", ICASSP 2025, pp. 1–5,
   DOI 10.1109/ICASSP49660.2025.10890475. Sources: Crossref/dblp; abstract
   via ICASSP 2025 paper listing.
4. `LiuEtAl2025` — "An Evaluation of Interleaved Instruction Tuning on
   Semantic Reasoning Performance in an Audio MLLM", NeurIPS 2025 Multimodal
   Algorithmic Reasoning Workshop, arXiv:2511.02234. Sources: arXiv, NSF PAR
   10657701 (gives the workshop venue/date Dec 7, 2025). Filed under "Other".
5. `CobanMandelDevaney2024` — "What do MLLMs hear?…", NeurIPS 2024 Audio
   Imagination Workshop, arXiv:2406.04615. Sources: arXiv, NSF PAR 10561553,
   OpenReview. Filed under "Other".

No 2026 publications found (dblp author page, Crossref, arXiv and web search
all checked Dec 29, 2026; latest dblp record is the ICASSP 2025 paper).

## strings_long.bib / strings_short.bib

Added: `nature`, `neurips`, `slt`, `dcase`, `speechprosody`, `ashapersp`,
`psychomusicology`, `mmsj` (long + short forms).

## cv.tex

Updated to match the Feb 2024 PDF, then 2024–2026 additions:

- Current position: Research Scientist, Reality Labs at Meta (was Facebook
  Reality Labs in the PDF) + Adjunct Faculty, CUNY Graduate Center CS PhD
  (kept from PDF).
- Research interests: added sEMG line at top (from PDF).
- Academic positions: Brooklyn College Associate 2018–2023 / Assistant
  2015–2018; Graduate Center Linguistics 2016–2023, CS 2015–2023.
- Work experience: Reality Labs at Meta 2020–present, CTRL-Labs Visiting
  Scientist 2018–2019, HearUNow Consultant 2017 added.
- Funding: NSF OPP-1839185 (Navigating the New Arctic, $535,581) added.
- Awards: Top 10% NIPS 2018 reviewer added.
- Publications: nocite lists rebuilt in PDF order (Books/Chapters/Theses 7,
  Journal 12→13 with Nature, Conference 50→52, Other 17→19). Note the PDF
  puts the PhD thesis before the Bertin-Mahieux chapter, opposite of
  pubs_bib.html; followed the PDF.
- Teaching: CS program first (2019 Spring added), Linguistics 2020 Spring
  added, Brooklyn College 3620 (2019/2020 Spring) and 7610X 2018 Fall added.
- Students section replaced by "Theses supervised" (PhD/Masters/Bachelors)
  and "Students supervised" (PhD/MA/BS by year), transcribed from the PDF.
  Added Enis Berk Çoban's PhD thesis (Jun 2025, "Low-Resource Ecoacoustic
  Audio Classification", advisor Michael; source: CUNY dissertation PDF).
- Invited talks: regrouped by talk title as in the PDF, including 2018–2024
  talks (latest: Johns Hopkins CLSP, Jan 26, 2024). Grouping anomalies in
  the PDF were preserved (e.g. Google 2015 Mar 18 under the
  analysis-by-synthesis title).
- Service: split into Dept./College/Univ./Field as in the PDF (CHiME,
  WiMIR, IEEE TC chair/vice-chair, DCASE program chair, etc.). Added two
  Computer Speech & Language guest editorships verified on ScienceDirect:
  Multi-Speaker/Multi-Microphone/Multi-Modal Distant Speech Recognition
  (collection updated Oct 28, 2025) and Speech Processing with Wearable and
  Multimodal Technologies (CFP Jul 2026, submission deadline Dec 1, 2026).
  The older 2022 CSL special issue (Separation, Recognition, and
  Diarization of Conversational Speech) was NOT in the 2024 PDF and was not
  added — see questions.
- Other contributions: program committees (AAAI 2020 senior PC, ISMIR 2019,
  MLSLP 2018 added), journal/conference review years updated to the PDF.
- Date line: currvita prints `\cvplace{Brooklyn}` plus the compile date at
  the end (PDF shows "Brooklyn, February 15, 2024"), so recompiling now
  yields December 2026 automatically. Nothing hardcoded.

## Questions / uncertain — needs Michael's input

1. Invited talks after Jan 2024 (e.g. ICASSP 2026 keynote/session chairing,
   Meta industry workshop talks, Neural Band demos) — none added; which
   belong on the CV, with dates/titles?
2. Service/reviewing/PC memberships 2024–2026 beyond the two CSL special
   issues; also whether the 2022 CSL special issue should be listed, and the
   correct year ranges for the two newer ones (guessed 2025 / 2026–Pres.).
3. "Pres." service entries carried from the 2024 PDF (BC CIS Undergraduate
   Outcomes Assessment chair, Undergraduate Admissions chair, Deputy EO,
   CUNY grant review, CHiME Steering Committee) — still current?
4. Students supervised after 2023 (Hassan Salami Kavaki's status/thesis,
   Jiawei Liu, others) and whether Çoban's thesis date should be Jun or
   Sep 2025 (dissertation approved Jun 2025, filed 9-2025).
5. A 2026 manuscript "Discrete Sparse Audio Tokenization" (Kavaki & Mandel)
   surfaced in search results as an ICASSP 2027 workshop-proposal upload —
   not added; add once it has a venue.
6. Patents: 2018 bib has patent entries but the Patent bibunit is commented
   out (as in 2018); any Meta patents to add (e.g. the 2026 handwriting
   patent application US 2026/0194976)?
7. Adjunct Faculty CUNY line and association memberships — still current?
8. KavakiAndMandel2025 pages are "1–5" per Crossref/dblp (IEEE placeholder
   pagination); replace if the proceedings give real page numbers.

## Pre-2024 completeness check (Dec 29, 2026)
Semantic Scholar (main+fragment profiles; main profile heavily contaminated with namesakes) + Crossref; dblp/OpenAlex unreachable, Scholar via derivatives only. Three real pre-2024 papers were missing and have been added with abstracts:
- Ni et al. 2017, "Confused or not Confused?", ACM BCB, pp. 241-246, doi:10.1145/3107411.3107513 (Conference)
- Ni & Mandel 2020, "CUNY Speech Diarization System for the CHiME-6 Challenge", CHiME workshop, pp. 55-57, doi:10.21437/CHiME.2020-12 (Other)
- Jiang, Mandel & Nandi 2013, "GestureQuery", PVLDB 6(12):1342-1345, doi:10.14778/2536274.2536311 (Journal; no abstract available)
Fixes: TrinhEtAl2022 author spelling Viet Anh + pages/DOI; law09 title "music tagging" (not annotation). Left as-is pending Michael: nandi14 year 2014 vs PVLDB Dec 2013; bertin-mahieux09 year 2010 vs 2011; WatanabeEtAl2020 4-author arXiv vs 21-author published; borderline MIREX/lab submissions 2005-2010 not added.
Duplicate key NiEtAl2017 (2018 under-review entry in superseded section) renamed NiEtAl2018underreview.
Compiled Dec 29, 2026: pdflatex + bibtex bu1-bu4, 17 pages, no undefined citations. pubs HTML regenerated with bibtex2html via cv/make_pubs.sh (adapted from bib2html.sh for bibunits aux files).
