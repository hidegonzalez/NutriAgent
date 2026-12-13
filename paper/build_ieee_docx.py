"""
Build a publication-ready IEEE 2-column Conference Paper Draft (.docx)
suitable for ICEIB 2027, IEEE ICCE-TW 2027, and ICIEQCIM 2027.
"""

from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def set_two_columns(section, space_twips="360"):
    sectPr = section._sectPr
    cols = sectPr.xpath("./w:cols")
    if cols:
        col_el = cols[0]
    else:
        col_el = OxmlElement("w:cols")
        sectPr.append(col_el)
    col_el.set(qn("w:num"), "2")
    col_el.set(qn("w:space"), space_twips)


def set_cell_shading(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill_hex)
    tcPr.append(shd)


def add_ieee_heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8 if level == 1 else 5)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    if level == 1:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text.upper())
        run.font.name = "Times New Roman"
        run.font.size = Pt(10)
        run.bold = True
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = p.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(10)
        run.italic = True
        run.bold = True
    return p


def add_body(doc, text, bold_prefix=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.08
    if bold_prefix:
        r0 = p.add_run(bold_prefix)
        r0.font.name = "Times New Roman"
        r0.font.size = Pt(9.5)
        r0.bold = True
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(9.5)
    return p


def add_bullet(doc, bold_prefix, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Inches(0.18)
    p.paragraph_format.first_line_indent = Inches(-0.12)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.06
    r0 = p.add_run("• " + bold_prefix)
    r0.font.name = "Times New Roman"
    r0.font.size = Pt(9.5)
    r0.bold = True
    r1 = p.add_run(text)
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(9.5)
    return p


def build_ieee_docx(output_path: Path):
    doc = docx.Document()

    # Page setup: Letter/A4 IEEE conference margins (0.65 in left/right, 0.75 in top/bottom)
    sec0 = doc.sections[0]
    sec0.page_width = Inches(8.27)
    sec0.page_height = Inches(11.69)
    sec0.top_margin = Inches(0.75)
    sec0.bottom_margin = Inches(0.75)
    sec0.left_margin = Inches(0.62)
    sec0.right_margin = Inches(0.62)

    # Single-column Title & Author block
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(6)
    rt = p_title.add_run(
        "NutriAgent: A Deterministic-Guarded Conversational Dietary Decision Agent\n"
        "Integrating Wearable IoT Telemetry, Multimodal Report OCR, and Live Spatial LBS"
    )
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(16)
    rt.bold = True

    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.space_after = Pt(10)
    ra = p_auth.add_run(
        "Chien-Chun Chen (Author Name(s) Placeholder)\n"
        "IoT Applications and Data Analysis, Department of Computer Science / Engineering\n"
        "Target Venues: IEEE ICCE-TW 2027 / ICEIB 2027 / ICIEQCIM 2027\n"
        "Live Demo: https://nutriagent-us.onrender.com  |  GitHub: https://github.com/hidegonzalez/NutriAgent\n"
        "YouTube Demo Video (v2.6): https://youtu.be/sO7iu-Y2WZA"
    )
    ra.font.name = "Times New Roman"
    ra.font.size = Pt(9.5)
    ra.italic = True

    # Switch to 2-column IEEE conference body
    sec1 = doc.add_section(WD_SECTION.CONTINUOUS)
    sec1.top_margin = Inches(0.75)
    sec1.bottom_margin = Inches(0.75)
    sec1.left_margin = Inches(0.62)
    sec1.right_margin = Inches(0.62)
    set_two_columns(sec1)

    # Abstract & Index Terms
    add_body(
        doc,
        "Frequent dining out among working adults in Taiwan coincides with rising rates of hypertension, "
        "pre-diabetes, hyperuricemia, and metabolic syndrome, creating a daily conflict between immediate meal "
        "availability and clinical dietary restrictions. Existing food-logging applications provide retrospective "
        "tracking rather than point-of-decision guidance; ungrounded large language models (LLMs) suffer from "
        "nutritional hallucination and high response variance; and health-aware food recommenders typically treat "
        "clinical health as a soft objective tradable against flavor preferences. This paper presents NutriAgent, "
        "a production-deployed Domain AI Agent unifying wearable Internet of Things (IoT) telemetry, multimodal "
        "health-report and wearable-screenshot optical character recognition (OCR), real-time Location-Based Services "
        "(LBS), deterministic Medical Nutrition Therapy (MNT) hard-constraint gating, and Google Gemini "
        "conversational reasoning. NutriAgent computes damped dynamic energy budgets (damping factor 0.65, 900 kcal "
        "single-meal cap) with cross-sensor plausibility filtering, retrieves category-matched real restaurants via "
        "parallel Google Maps Places API (New) text search with direct single-store navigation links, and enforces "
        "a never-relax clinical and Taiwan FDA (TFDA) 11-category allergen gate prior to contextual ranking and "
        "numerically grounded dialogue generation. Across 45 cohort-activity evaluations on a 23-item Taiwan dining "
        "catalog, NutriAgent achieves 0.00% Clinical Violation Rate (CVR) and 0.00% Allergen Violation Rate (AVR)—"
        "eliminating the 13.33%–33.33% violation rates of nearest-distance, static-calorie, and gate-ablated "
        "baselines—while maintaining a Caloric MAE of 99.10 kcal and 0.47 ms local decision latency. Live cloud "
        "deployment further verifies 11/11 biomarker extraction accuracy on health checkup OCR and 100% step/calorie "
        "parsing on real Google Fit and Mi Fitness screenshots.",
        bold_prefix="Abstract—"
    )

    add_body(
        doc,
        "Domain AI Agent, Wearable IoT, Medical Nutrition Therapy (MNT), Deterministic Safety Guardrails, "
        "Multimodal Vision OCR, Location-Based Services (LBS), Contextual Bandit, Large Language Models.",
        bold_prefix="Index Terms—"
    )

    # Section I
    add_ieee_heading(doc, "I. Introduction", level=1)
    add_body(
        doc,
        "Dining out has become the default dietary pattern for urban adults in Taiwan. A 2025 nationwide survey "
        "of 1,000 working adults aged 22–65 reported that nearly 70% dine out regularly and over 40% eat out daily [18]. "
        "Concurrently, Taiwan's Health Promotion Administration indicates that roughly 3 in 10 adults aged 20 and above "
        "meet criteria for metabolic syndrome [17], echoing the World Health Organization's 2025 estimate of 1.4 billion "
        "adults living with hypertension globally, of whom only slightly over one-fifth achieve control [15]. Every "
        "mealtime, individuals with abnormal checkup biomarkers face a high-stakes conflict between what is physically "
        "accessible nearby and what is clinically permissible."
    )
    add_body(
        doc,
        "Existing digital nutrition tools exhibit three critical limitations: (1) food-logging apps record intake "
        "retrospectively rather than guiding point-of-decision selection; (2) empirical evaluations of commercial "
        "chatbots on Taiwanese ready-to-eat meals revealed systematic sodium underestimation and 20%–70% response "
        "variance [5], while academic multi-objective food recommenders such as MOPI-HFRS [1] and MORL-A2C [2] treat "
        "healthiness as a soft reward term tradable against taste; and (3) wrist-worn trackers exhibit over 30% energy "
        "expenditure error [10], [11], while manual entry of 10+ clinical checkup metrics or complex OAuth setup creates "
        "severe friction for everyday users."
    )
    add_body(doc, "To address these gaps, we design and deploy NutriAgent with four main contributions:")
    add_bullet(doc, "Deterministic Never-Relax Clinical & TFDA-11 Hard Gate: ",
               "Enforces 2025 AHA/ACC hypertension [12], ADA 2026 pre-diabetes [13], 2020 ACR gout [14], LDL-C, "
               "KDIGO CKD, and TFDA 11-category allergen [16] rules before AI scoring, guaranteeing CVR = 0.00% and "
               "AVR = 0.00% and returning ordering modification tips instead of relaxing rules when the safe pool is empty.")
    add_bullet(doc, "Plausibility-Checked Wearable IoT & Multimodal Vision OCR: ",
               "Combines 6 wearable platforms, cross-sensor vehicle-vibration filtering, damped dynamic TDEE (alpha = 0.65, "
               "900 kcal cap), and zero-friction Gemini Vision OCR for both smartwatch screenshots (Google Fit, Mi Fitness) "
               "and paper/digital health checkup reports with physiological bounds sanitization.")
    add_bullet(doc, "Category-Matched Live Spatial LBS & Direct Store Navigation: ",
               "Executes parallel Google Maps Places API (New) text searches with 30-min spatial caching, strict store "
               "blacklisting (rejecting mismatched meat-bun or soy-milk shops), negation-aware natural-language filtering "
               "(e.g., 'no convenience stores'), and direct single-store googleMapsUri navigation.")
    add_bullet(doc, "Numerically Grounded Conversational Agent & Empirical Validation: ",
               "Enforces strict post-generation verification (numbers_in(E) == db_values(R)), online bandit preference "
               "adaptation, and reproducible baseline/ablation benchmarks.")

    # Section II
    add_ieee_heading(doc, "II. Related Work", level=1)
    add_body(
        doc,
        "Health-aware food recommendation systems such as MOPI-HFRS [1], MORL-A2C [2], and KERL [3] combine "
        "multi-objective optimization or knowledge graphs with LLM explanations, yet optimize healthiness as a soft "
        "objective offline without wearable energy budgets or physical GPS constraints. Nutrition LLM benchmarks [4], [9] "
        "and Taiwanese bento-box audits [5] confirm that unconstrained LLMs hallucinate sodium and macronutrient values. "
        "Causal-graph LLM reasoning [7] and offline guarded safe reinforcement learning [8] motivate separating "
        "deterministic clinical shields from neural scoring. In mobile health, contextual bandits [6], [24], [25] enable "
        "rapid online personalization, while wearable validation studies [10], [11], [19] highlight the need for error "
        "damping and platform-resilient telemetry ingestion."
    )

    # Section III
    add_ieee_heading(doc, "III. System Architecture and Methodology", level=1)
    add_ieee_heading(doc, "A. Eight-Stage Orchestration Pipeline", level=2)
    add_body(
        doc,
        "NutriAgent coordinates an eight-stage pipeline in src/agent.py: (1) natural-language intent and negation "
        "parsing; (2) wearable IoT ingestion and plausibility verification; (3) damped dynamic TDEE and macro budgeting; "
        "(4) live spatial LBS retrieval with transport-mode ETA; (5) deterministic MNT and TFDA-11 allergen hard pruning; "
        "(6) user category exclusion and multi-objective contextual ranking with Top-3 store diversity; (7) numerically "
        "grounded clinical explanation synthesis and consistency assertion; and (8) mobile-first conversational delivery "
        "with one-tap Google Maps navigation and online bandit feedback."
    )

    add_ieee_heading(doc, "B. Wearable IoT Plausibility Check and Dynamic TDEE", level=2)
    add_body(
        doc,
        "Resting energy expenditure is calculated via the Mifflin-St Jeor equation [22]: BMR = 10W + 6.25H - 5A + s "
        "(s = +5 for male, -161 for female). A cross-sensor plausibility check flags vehicle-vibration artifacts "
        "(steps > 10,000 while average HR < 75 bpm) and conservatively downscales erroneous step inflation. Dynamic TDEE "
        "applies a 0.65 damping coefficient to active calories and caps single-meal intake at 900 kcal: "
        "TDEE_dyn = BMR + 0.65 * E_active, B_t = min(TDEE_dyn * r_t, 900), where r_t = 0.25 (breakfast) or 0.35 "
        "(lunch/dinner). Beyond OAuth/webhooks for 6 wearable platforms, Gemini Vision screenshot OCR (POST "
        "/api/wearable/screenshot) reads Mi Fitness, Google Fit, and Apple Health screens directly and converts Google Fit "
        "total daily calories (>1,200 kcal) into step-estimated active calories (0.045 * steps) to avoid double-counting BMR."
    )

    add_ieee_heading(doc, "C. Multimodal Health Checkup Report OCR (v2.6)", level=2)
    add_body(
        doc,
        "Via POST /api/health/ocr, users upload paper checkup photos or digital health-record screenshots (compressed "
        "client-side to 1,400 px JPEG). Gemini Multimodal Vision (gemini-3.5-flash-lite with multi-model fallback) "
        "extracts gender, age, height, weight, systolic/diastolic BP (including combined '138/88' strings), fasting "
        "glucose, uric acid, LDL-C, eGFR, and declared allergens. A deterministic sanitizer enforces physiological "
        "bounds (e.g., SBP 70–240, UA 1.0–20.0, eGFR 5–160) and maps Chinese/English allergen aliases into the 12 "
        "standard TFDA keys before auto-populating the UI and lighting up red-flag clinical rule badges."
    )

    add_ieee_heading(doc, "D. Deterministic Clinical & TFDA-11 Hard Gate", level=2)
    add_body(
        doc,
        "Before ranking, every candidate meal is checked against deterministic clinical boundaries: Hypertension "
        "(SBP >= 130 or DBP >= 85 mmHg -> reject sodium > 700 mg or deep-fried [12]); Pre-Diabetes (fasting glucose "
        ">= 100 mg/dL -> reject High-GI or added sugar > 5.0 g [13]); Gout (uric acid >= 7.0 mg/dL -> reject High-purine "
        "[14]); Hyperlipidemia (LDL-C >= 130 mg/dL -> reject saturated fat > 5.0 g or deep-fried); CKD Stage 3+ "
        "(eGFR < 60 -> reject high potassium/phosphorus); and TFDA 11 allergen categories [16] with zero tolerance. "
        "Under the Never-Relax Invariant, an empty safe pool returns status='no_compliant_meal' plus actionable "
        "ordering modification tips (order_tips) rather than relaxing safety rules."
    )

    add_ieee_heading(doc, "E. Live Spatial LBS, Negation Filtering & Contextual Ranking", level=2)
    add_body(
        doc,
        "Outside the local curated catalog, SpatialLBSEngine runs four parallel Google Maps Places API (New) "
        "places:searchText queries (health boxes/sous-vide, shabu-shabu hotpot, Vietnamese pho, poke/salad) with a "
        "Pro-tier X-Goog-FieldMask and 30-min spatial grid cache. A strict store blacklist rejects mismatched shops "
        "(meat-bun shops, soy-milk stalls, fried-chicken chains, bubble-tea shops) before binding verified nutrition "
        "templates to real store names, exact distances, transport-mode ETAs (walking, YouBike, scooter, driving), and "
        "direct googleMapsUri links. Natural-language negation parsing (e.g., 'no convenience stores') persists across "
        "multi-worker Flask cookie sessions. Safe candidates are ranked by Score(m) = 0.50*Q(s_t, a_m) + 0.35*Fit(m, B_t) "
        "- 0.15*min(1, d_m/1.5), with a default Top-3 diversity cap (at most one convenience store). Selecting a meal "
        "logs online bandit feedback and immediately launches Google Maps without redundant re-recommendations. Every "
        "explanation passes verify_explanation_consistency() (numbers_in(E) == db_values(R))."
    )

    # Section IV
    add_ieee_heading(doc, "IV. Implementation and Experimental Evaluation", level=1)
    add_ieee_heading(doc, "A. Production Deployment & Experimental Setup", level=2)
    add_body(
        doc,
        "NutriAgent is implemented in Python/Flask with a mobile-first responsive UI (100dvh, slide-out drawer) and "
        "deployed live on Render (US Oregon) at https://nutriagent-us.onrender.com following OpenSpec v2.6.0, with "
        "19/19 automated unit tests and 4-stage secret-leak pre-flight checks passing. Using experiments.py, we "
        "evaluated four methods across 5 clinical cohorts x 3 wearable IoT activity regimes (N = 45 meal recommendations "
        "per method) on the 23-item Taiwan dining catalog: B1 (Nearest-Distance), B2 (Static 600 kcal Rule), B3 "
        "(Ablation: NutriAgent without Clinical/Allergen Hard Gate), and NutriAgent (v2.6 Full System)."
    )

    # Table I
    p_t1 = doc.add_paragraph()
    p_t1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t1.paragraph_format.space_before = Pt(4)
    p_t1.paragraph_format.space_after = Pt(2)
    rt1 = p_t1.add_run("TABLE I. Baseline and Ablation Comparison (N = 45)")
    rt1.font.name = "Times New Roman"
    rt1.font.size = Pt(8.5)
    rt1.bold = True

    t1 = doc.add_table(rows=5, cols=5)
    t1.style = "Table Grid"
    headers1 = ["Method", "CVR (%)", "AVR (%)", "MAE (kcal)", "Latency (ms)"]
    rows1 = [
        ["B1 (Nearest)", "13.33", "13.33", "225.74", "0.01"],
        ["B2 (Static 600 kcal)", "33.33", "26.67", "140.87", "<0.01"],
        ["B3 (No Hard Gate)", "13.33", "13.33", "91.80", "0.26"],
        ["NutriAgent (v2.6)", "0.00", "0.00", "99.10", "0.47"],
    ]
    for j, h in enumerate(headers1):
        cell = t1.rows[0].cells[j]
        set_cell_shading(cell, "E5E7EB")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        r.font.name = "Times New Roman"
        r.font.size = Pt(8)
        r.bold = True
    for i, row_vals in enumerate(rows1, 1):
        for j, val in enumerate(row_vals):
            cell = t1.rows[i].cells[j]
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j > 0 else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(8)
            if i == 4:
                r.bold = True

    add_body(
        doc,
        "As shown in Table I, B1 yields 13.33% CVR/AVR and high caloric error (225.74 kcal), while B2's static "
        "calorie matching worsens clinical safety (33.33% CVR, 26.67% AVR). Removing the deterministic gate (B3) "
        "still incurs 13.33% clinical and allergen violations. NutriAgent (v2.6) eliminates all violations (0.00% CVR, "
        "0.00% AVR) at a minimal +7.30 kcal MAE trade-off (99.10 kcal, well under the 180 kcal target) and 0.47 ms "
        "local decision latency, with 5-step online bandit sensitivity Delta = 0.40."
    )

    add_ieee_heading(doc, "B. Live Cloud Verification (Multimodal OCR & Google Places LBS)", level=2)
    p_t2 = doc.add_paragraph()
    p_t2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t2.paragraph_format.space_before = Pt(4)
    p_t2.paragraph_format.space_after = Pt(2)
    rt2 = p_t2.add_run("TABLE II. Live Cloud Verification on nutriagent-us.onrender.com")
    rt2.font.name = "Times New Roman"
    rt2.font.size = Pt(8.5)
    rt2.bold = True

    t2 = doc.add_table(rows=6, cols=2)
    t2.style = "Table Grid"
    rows2 = [
        ["Subsystem", "Live Production Verification Result"],
        ["Wearable OCR (Google Fit)", "HTTP 200: 14,489 steps, 652.0 kcal active (BMR de-duplicated), high_active"],
        ["Wearable OCR (Mi Fitness)", "HTTP 200: 10,847 steps, 613.0 kcal active, high_active"],
        ["Health Report OCR", "HTTP 200: 11/11 fields (BP 138/88, AC 108, UA 7.5, LDL 142, eGFR 89, allergens)"],
        ["Live LBS (Zhubei, No Conv.)", "3/3 real matched restaurants (shabu, health box, poke) with direct maps.google.com/?cid=..."],
        ["CI & Security Check", "19/19 unit tests passing; 0 API keys exposed in HTML or Git"],
    ]
    for i, (k, v) in enumerate(rows2):
        for j, txt in enumerate((k, v)):
            cell = t2.rows[i].cells[j]
            if i == 0:
                set_cell_shading(cell, "E5E7EB")
            p = cell.paragraphs[0]
            r = p.add_run(txt)
            r.font.name = "Times New Roman"
            r.font.size = Pt(8)
            if i == 0 or j == 0:
                r.bold = True

    add_ieee_heading(doc, "C. Limitations and Ethics", level=2)
    add_body(
        doc,
        "NutriAgent is a daily dining decision aid and does not substitute for physicians or dietitians. Zero CVR "
        "depends on accurate underlying nutritional records; packaged labels carry statutory tolerances. The 0.65 "
        "damping factor is a conservative prior pending individual calibration. Uploaded OCR images are processed "
        "ephemerally in memory without third-party storage."
    )

    # Section V
    add_ieee_heading(doc, "V. Conclusion and Future Work", level=1)
    add_body(
        doc,
        "We presented NutriAgent, a real-time conversational dietary decision agent uniting deterministic clinical "
        "and TFDA-11 allergen hard gating, plausibility-checked wearable IoT telemetry, multimodal health-report and "
        "wearable-screenshot OCR, and category-matched Google Places single-store navigation. Experiments confirm "
        "0.00% CVR, 0.00% AVR, 99.10 kcal caloric MAE, and 0.47 ms local latency, validated on a live cloud deployment. "
        "Future work will expand the dining catalog to 200+ items across 50 synthetic cohorts, add persistent SQLite "
        "user preference memory, and conduct a longitudinal human-subject trial evaluating adoption and SUS scores."
    )

    # References
    add_ieee_heading(doc, "References", level=1)
    refs = [
        '[1] Z. Zhang et al., "MOPI-HFRS: A multi-objective personalized health-aware food recommendation system with LLM-enhanced interpretation," in Proc. ACM SIGKDD (KDD \'25), 2025, pp. 2860-2871.',
        '[2] A. Vasantlal, J. Zolla, and C. Zhang, "MORL-A2C: Multi-objective reinforcement learning reranker for optimizing healthiness in MOPI-HFRS," arXiv:2606.23603, 2026.',
        '[3] F. Mohbat and M. J. Zaki, "KERL: Knowledge-enhanced personalized recipe recommendation using large language models," in Proc. ACL, 2025.',
        '[4] M. P. Dhaliwal et al., "NutriBench: A dataset for evaluating large language models on nutrition estimation from meal descriptions," in Proc. ICLR, 2025.',
        '[5] C.-F. Hsuan et al., "Comparison of accuracy in the evaluation of nutritional labels on commercial ready-to-eat meal boxes between professional nutritionists and chatbots," Nutrients, vol. 17, no. 19, p. 3044, 2025.',
        '[6] A. A. Lee et al., "A personalized exercise assistant using reinforcement learning (PEARL): Results from a four-arm RCT," arXiv:2508.10060, 2025.',
        '[7] Z. Yang and A. Rahmani, "Personalized causal graph reasoning for LLMs: An implementation for dietary recommendations," arXiv:2503.00134, 2025.',
        '[8] R. Yan et al., "Offline guarded safe reinforcement learning for medical treatment optimization strategies," in Proc. NeurIPS, 2025.',
        '[9] G. M. Bhatambarekar, "Conversational multimodal LLMs for food nutritional information retrieval," M.S. thesis, Virginia Tech, 2025.',
        '[10] F. Germini et al., "Accuracy and acceptability of wrist-wearable activity-tracking devices: Systematic review," J. Med. Internet Res., vol. 24, no. 1, e30791, 2022.',
        '[11] A. Shcherbina et al., "Accuracy in wrist-worn, sensor-based measurements of heart rate and energy expenditure," J. Pers. Med., vol. 7, no. 2, p. 3, 2017.',
        '[12] D. W. Jones et al., "2025 AHA/ACC guideline for the prevention, detection, evaluation and management of high blood pressure in adults," Hypertension / JACC, Aug. 2025.',
        '[13] American Diabetes Association, "Standards of Care in Diabetes—2026," Diabetes Care, vol. 49, Suppl. 1, 2026.',
        '[14] J. D. FitzGerald et al., "2020 American College of Rheumatology guideline for the management of gout," Arthritis Rheumatol., vol. 72, no. 6, pp. 879-895, 2020.',
        '[15] World Health Organization, Global Report on Hypertension 2025. Geneva: WHO, 2025.',
        '[16] Taiwan FDA (MOHW), "Regulations governing food allergen labeling (11 mandatory categories)," 2018.',
        '[17] Health Promotion Administration, MOHW Taiwan, "Nutrition and Health Survey in Taiwan," 2024.',
        '[18] Taiwan Nutrition Foundation et al., "Survey on metabolic awareness and dining-out behavior among working adults (N=1,000)," Nov. 2025.',
        '[19] Android Developers, "Google Fit migration FAQ," 2025.',
        '[20] C. D. Gardner et al., "Effect of low-fat vs low-carbohydrate diet on 12-month weight loss (DIETFITS)," JAMA, vol. 319, no. 7, pp. 667-679, 2018.',
        '[21] K. D. Hall et al., "Quantification of the effect of energy imbalance on bodyweight," The Lancet, vol. 378, no. 9793, pp. 826-837, 2011.',
        '[22] M. D. Mifflin et al., "A new predictive equation for resting energy expenditure in healthy individuals," Am. J. Clin. Nutr., vol. 51, no. 2, pp. 241-247, 1990.',
        '[23] R. H. Thaler and C. R. Sunstein, Nudge. Yale Univ. Press, 2008.',
        '[24] H. Lei, A. Tewari, and S. A. Murphy, "An actor-critic contextual bandit algorithm for personalized mobile health interventions," arXiv:1706.09090, 2017.',
        '[25] R. Svihrova et al., "Designing digital health interventions with causal inference and multi-armed bandits: A review," Front. Digit. Health, 2025.',
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.22)
        p.paragraph_format.first_line_indent = Inches(-0.22)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.02
        r = p.add_run(ref)
        r.font.name = "Times New Roman"
        r.font.size = Pt(8)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    print(f"Generated IEEE 2-column DOCX: {output_path}")


if __name__ == "__main__":
    build_ieee_docx(Path(__file__).resolve().parent / "NutriAgent_IEEE_Conference_Draft.docx")
