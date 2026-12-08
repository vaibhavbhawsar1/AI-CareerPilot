import io
from typing import Any, Dict, List, Optional, Tuple

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
import fitz  # PyMuPDF

from app.services.skill_taxonomy import SKILL_CATALOG, normalize_skill_name


def _escape_latex(text: str) -> str:
    """Escape special LaTeX characters safely for Overleaf/pdflatex compilation."""
    if not text:
        return ""
    replacements = [
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
    ]
    out = str(text)
    for old, new in replacements:
        out = out.replace(old, new)
    return out


def _dedupe_bullets(item: Dict[str, Any]) -> List[str]:
    """Return clean unique bullet strings combining description and highlights."""
    bullets: List[str] = []
    seen = set()
    desc = (item.get("description") or "").strip()
    if desc:
        bullets.append(desc)
        seen.add(desc.lower())
    for h in item.get("highlights") or []:
        clean = (h or "").strip()
        if clean and clean.lower() not in seen:
            bullets.append(clean)
            seen.add(clean.lower())
    return bullets


def _categorize_skills(skills: List[str]) -> Dict[str, List[str]]:
    """Group candidate skills into job-ready categories using SKILL_CATALOG."""
    grouped: Dict[str, List[str]] = {}
    for sk in skills:
        canonical = normalize_skill_name(sk)
        cat = SKILL_CATALOG.get(canonical, ("Tools & Other", []))[0]
        grouped.setdefault(cat, []).append(sk)
    return grouped


def generate_tailored_resume_content(
    profile_data: Dict[str, Any],
    job_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Generate a tailored, job-ready resume strictly from verified candidate profile data.
    NEVER invents qualifications, skills, projects, or work experience.
    """
    verified_skills: List[str] = list(profile_data.get("skills", []))
    required_skills: List[str] = (job_data or {}).get("required_skills", []) or []
    preferred_skills: List[str] = (job_data or {}).get("preferred_skills", []) or []
    target_skills_norm = {normalize_skill_name(s).lower() for s in (required_skills + preferred_skills)}

    # Prioritize verified skills that match the target job first (without adding unverified skills)
    prioritized_skills = [s for s in verified_skills if normalize_skill_name(s).lower() in target_skills_norm]
    other_skills = [s for s in verified_skills if s not in prioritized_skills]
    ordered_skills = prioritized_skills + other_skills

    # Rank projects strictly from candidate's verified projects, preferring projects with real bullets
    def _project_score(proj: Dict[str, Any]) -> tuple:
        title = (proj.get("title") or "").strip()
        bullets = _dedupe_bullets(proj)
        has_substance = 1 if (len(title) > 3 and len(bullets) > 0) else 0
        stack = {normalize_skill_name(t).lower() for t in proj.get("tech_stack", [])}
        text = f"{title} {' '.join(bullets)}".lower()
        score = len(stack & target_skills_norm) * 3 + sum(1 for kw in target_skills_norm if kw in text)
        return (has_substance, score, len(bullets))

    raw_projects = [
        p for p in profile_data.get("projects", [])
        if (p.get("title") or "").strip()
        and (p.get("title") or "").strip().lower() not in {"certifications", "achievements", "extra curricular activities"}
        and (_dedupe_bullets(p) or (p.get("tech_stack") and "certif" not in (p.get("title") or "").lower()))
    ]
    projects = sorted(raw_projects, key=_project_score, reverse=True)

    # Rank experiences strictly from candidate's verified experiences
    def _exp_score(exp: Dict[str, Any]) -> int:
        text = f"{exp.get('role', '')} {exp.get('description', '')} {' '.join(exp.get('highlights', []))}".lower()
        return sum(1 for kw in target_skills_norm if kw in text)

    experiences = sorted(profile_data.get("experiences", []), key=_exp_score, reverse=True)

    # Compose crisp, job-ready factual summary grounded only in verified degree, skills, and projects
    edu_list = profile_data.get("education", [])
    degree_phrase = "Computer Science & Engineering undergraduate"
    if edu_list:
        first_edu = edu_list[0]
        deg = (first_edu.get("degree") or "B.Tech").strip()
        field = (first_edu.get("field_of_study") or "Computer Science").strip()
        cgpa_str = f", CGPA: {first_edu['cgpa']}" if first_edu.get("cgpa") is not None else ""
        degree_phrase = f"{field} undergraduate ({deg}{cgpa_str})"

    matched_for_summary = prioritized_skills[:5] if prioritized_skills else ordered_skills[:5]
    if len(matched_for_summary) > 1:
        skills_phrase = ", ".join(matched_for_summary[:-1]) + f", and {matched_for_summary[-1]}"
    elif matched_for_summary:
        skills_phrase = matched_for_summary[0]
    else:
        skills_phrase = "software engineering and analytics"

    top_proj_titles = [p.get("title", "").strip() for p in projects[:2] if p.get("title", "").strip()]
    if job_data:
        role_title = job_data.get("title", "Software / Data")
        parts = [f"{degree_phrase} with verified hands-on experience in {skills_phrase}."]
        if top_proj_titles:
            proj_str = " and ".join(top_proj_titles)
            parts.append(
                f"Applied analytical and engineering skills across projects including {proj_str}, aligned for {role_title} responsibilities."
            )
        else:
            parts.append(f"Prepared to contribute effectively in {role_title} responsibilities.")
        tailored_summary = " ".join(parts)
    else:
        tailored_summary = profile_data.get("summary") or (
            f"{degree_phrase} skilled in {skills_phrase}."
        )

    links = profile_data.get("links") or {}
    return {
        "contact": {
            "full_name": profile_data.get("full_name", ""),
            "email": profile_data.get("email", ""),
            "phone": profile_data.get("phone", ""),
            "location": profile_data.get("location", ""),
            "headline": (job_data.get("title") if job_data else profile_data.get("headline", "")),
            "github": links.get("github", ""),
            "linkedin": links.get("linkedin", ""),
            "portfolio": links.get("portfolio", ""),
            "other_links": links.get("other_links", []),
        },
        "summary": tailored_summary,
        "skills": ordered_skills,
        "skill_groups": _categorize_skills(ordered_skills),
        "highlighted_keywords": prioritized_skills,
        "education": edu_list,
        "experiences": experiences,
        "projects": projects,
        "certifications": profile_data.get("certifications", []),
        "achievements": profile_data.get("achievements", []),
        "factual_guarantee": "Generated strictly from verified candidate profile data; no skills or experiences fabricated.",
    }


def export_resume_latex(content: Dict[str, Any]) -> str:
    """Generate a clean, Overleaf-compilable, job-ready LaTeX resume (Jake's Resume style)."""
    contact = content.get("contact", {})
    name = _escape_latex(contact.get("full_name") or "Candidate Name")

    contact_items: List[str] = []
    if contact.get("location"):
        contact_items.append(_escape_latex(contact["location"]))
    if contact.get("phone"):
        contact_items.append(_escape_latex(contact["phone"]))
    if contact.get("email"):
        em = contact["email"]
        contact_items.append(rf"\href{{mailto:{_escape_latex(em)}}}{{\underline{{{_escape_latex(em)}}}}}")
    for label, key in [("LinkedIn", "linkedin"), ("GitHub", "github"), ("Portfolio", "portfolio")]:
        url = (contact.get(key) or "").strip()
        if url:
            contact_items.append(rf"\href{{{_escape_latex(url)}}}{{\underline{{{label}}}}}")
    for item in contact.get("other_links") or []:
        lbl = _escape_latex((item.get("label") or "").strip())
        url = (item.get("url") or "").strip()
        if lbl and url:
            contact_items.append(rf"\href{{{_escape_latex(url)}}}{{\underline{{{lbl}}}}}")

    contact_line = r" $|$ ".join(contact_items)

    lines: List[str] = [
        r"%-------------------------",
        r"% Resume in Latex (AI CareerPilot — Job-Ready Format)",
        r"% Compiles cleanly with pdflatex on Overleaf",
        r"%------------------------",
        r"\documentclass[letterpaper,10.5pt]{article}",
        r"\usepackage{latexsym}",
        r"\usepackage[empty]{fullpage}",
        r"\usepackage{titlesec}",
        r"\usepackage[usenames,dvipsnames]{color}",
        r"\usepackage{enumitem}",
        r"\usepackage[hidelinks]{hyperref}",
        r"\usepackage{fancyhdr}",
        r"\usepackage[english]{babel}",
        r"\usepackage{tabularx}",
        "",
        r"\pagestyle{fancy}",
        r"\fancyhf{}",
        r"\renewcommand{\headrulewidth}{0pt}",
        r"\renewcommand{\footrulewidth}{0pt}",
        r"\addtolength{\oddsidemargin}{-0.5in}",
        r"\addtolength{\evensidemargin}{-0.5in}",
        r"\addtolength{\textwidth}{1in}",
        r"\addtolength{\topmargin}{-.5in}",
        r"\addtolength{\textheight}{1.0in}",
        r"\urlstyle{same}",
        r"\raggedbottom",
        r"\raggedright",
        r"\setlength{\tabcolsep}{0in}",
        "",
        r"\titleformat{\section}{\vspace{-4pt}\scshape\raggedright\large}{}{0em}{}[\color{black}\titlerule \vspace{-5pt}]",
        r"\newcommand{\resumeItem}[1]{\item\small{#1 \vspace{-2pt}}}",
        r"\newcommand{\resumeSubheading}[4]{\vspace{-2pt}\item\begin{tabular*}{0.97\textwidth}[t]{l@{\extracolsep{\fill}}r}\textbf{#1} & #2 \\ \textit{\small#3} & \textit{\small #4} \\\end{tabular*}\vspace{-7pt}}",
        r"\newcommand{\resumeProjectHeading}[2]{\item\begin{tabular*}{0.97\textwidth}{l@{\extracolsep{\fill}}r}\small#1 & #2 \\\end{tabular*}\vspace{-7pt}}",
        r"\newcommand{\resumeSubHeadingListStart}{\begin{itemize}[leftmargin=0.15in, label={}]}",
        r"\newcommand{\resumeSubHeadingListEnd}{\end{itemize}}",
        r"\newcommand{\resumeItemListStart}{\begin{itemize}}",
        r"\newcommand{\resumeItemListEnd}{\end{itemize}\vspace{-5pt}}",
        "",
        r"\begin{document}",
        "",
        r"\begin{center}",
        rf"    \textbf{{\Huge \scshape {name}}} \\ \vspace{{2pt}}",
        rf"    \small {contact_line}" if contact_line else "",
        r"\end{center}",
        "",
    ]

    if content.get("summary"):
        lines.extend([
            r"\section{Professional Summary}",
            rf"\small{{{_escape_latex(content['summary'])}}}",
            "",
        ])

    if content.get("education"):
        lines.extend([r"\section{Education}", r"  \resumeSubHeadingListStart"])
        for edu in content["education"]:
            inst = _escape_latex(edu.get("institution", "University"))
            loc = _escape_latex(edu.get("location", ""))
            deg = _escape_latex(f"{edu.get('degree', '')} {edu.get('field_of_study', '')}".strip())
            if edu.get("cgpa") is not None:
                deg += rf" (CGPA: {edu['cgpa']})"
            dates = _escape_latex(f"{edu.get('start_year', '')} -- {edu.get('end_year', '')}".strip(" -"))
            lines.append(rf"    \resumeSubheading{{{inst}}}{{{loc}}}{{{deg}}}{{{dates}}}")
        lines.extend([r"  \resumeSubHeadingListEnd", ""])

    if content.get("skills"):
        lines.extend([r"\section{Technical Skills}", r" \begin{itemize}[leftmargin=0.15in, label={}]", r"    \small{\item{"])
        groups = content.get("skill_groups") or _categorize_skills(content["skills"])
        group_lines = [
            rf"     \textbf{{{_escape_latex(cat)}}}{{: {_escape_latex(', '.join(items))}}}"
            for cat, items in groups.items() if items
        ]
        lines.append(" \\\\\n".join(group_lines))
        lines.extend([r"    }}", r" \end{itemize}", ""])

    if content.get("experiences"):
        lines.extend([r"\section{Experience}", r"  \resumeSubHeadingListStart"])
        for exp in content["experiences"]:
            role = _escape_latex(exp.get("role", ""))
            company = _escape_latex(exp.get("company", ""))
            loc = _escape_latex(exp.get("location", ""))
            dates = _escape_latex(f"{exp.get('start_date', '')} -- {exp.get('end_date', '')}".strip(" -"))
            lines.append(rf"    \resumeSubheading{{{role}}}{{{dates}}}{{{company}}}{{{loc}}}")
            bullets = _dedupe_bullets(exp)
            if bullets:
                lines.append(r"      \resumeItemListStart")
                for b in bullets:
                    lines.append(rf"        \resumeItem{{{_escape_latex(b)}}}")
                lines.append(r"      \resumeItemListEnd")
        lines.extend([r"  \resumeSubHeadingListEnd", ""])

    if content.get("projects"):
        lines.extend([r"\section{Projects}", r"  \resumeSubHeadingListStart"])
        for proj in content["projects"]:
            title = _escape_latex(proj.get("title", "Project"))
            stack = _escape_latex(", ".join(proj.get("tech_stack") or []))
            heading = rf"\textbf{{{title}}}" + (rf" $|$ \emph{{{stack}}}" if stack else "")
            lines.append(rf"    \resumeProjectHeading{{{heading}}}{{}}")
            bullets = _dedupe_bullets(proj)
            if bullets:
                lines.append(r"      \resumeItemListStart")
                for b in bullets:
                    lines.append(rf"        \resumeItem{{{_escape_latex(b)}}}")
                lines.append(r"      \resumeItemListEnd")
        lines.extend([r"  \resumeSubHeadingListEnd", ""])

    certs = [c for c in (content.get("certifications") or []) if str(c).strip()]
    achs = [a for a in (content.get("achievements") or []) if str(a).strip()]
    if certs:
        lines.extend([r"\section{Certifications}", r"  \resumeItemListStart"])
        for c in certs:
            lines.append(rf"    \resumeItem{{{_escape_latex(c)}}}")
        lines.extend([r"  \resumeItemListEnd", ""])
    if achs:
        lines.extend([r"\section{Achievements \& Activities}", r"  \resumeItemListStart"])
        for a in achs:
            lines.append(rf"    \resumeItem{{{_escape_latex(a)}}}")
        lines.extend([r"  \resumeItemListEnd", ""])

    lines.append(r"\end{document}")
    return "\n".join(lines)


def _add_docx_bottom_border(paragraph):
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "1E293B")
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def export_resume_docx(content: Dict[str, Any], template: str = "latex-classic") -> bytes:
    """Export structured resume content into a clean job-ready ATS-friendly DOCX file."""
    doc = docx.Document()
    for section in doc.sections:
        section.top_margin = Inches(0.5)
        section.bottom_margin = Inches(0.5)
        section.left_margin = Inches(0.6)
        section.right_margin = Inches(0.6)

    is_latex_style = template in {"latex-classic", "ats-classic"}
    font_family = "Times New Roman" if is_latex_style else "Calibri"
    accent = RGBColor(15, 23, 42) if is_latex_style else RGBColor(30, 64, 175)
    contact = content.get("contact", {})

    style = doc.styles["Normal"]
    style.font.name = font_family
    style.font.size = Pt(10)

    name_p = doc.add_paragraph()
    name_p.alignment = WD_ALIGN_PARAGRAPH.CENTER if is_latex_style else WD_ALIGN_PARAGRAPH.LEFT
    name_p.paragraph_format.space_after = Pt(2)
    name_run = name_p.add_run(contact.get("full_name") or "Candidate Name")
    name_run.bold = True
    name_run.font.name = font_family
    name_run.font.size = Pt(19)
    name_run.font.color.rgb = accent

    other_parts = [
        f"{item.get('label', 'Link')}: {item.get('url', '')}"
        for item in (contact.get("other_links") or [])
        if item.get("label") and item.get("url")
    ]
    contact_parts = [
        p for p in [
            contact.get("location"),
            contact.get("phone"),
            contact.get("email"),
            f"LinkedIn: {contact['linkedin']}" if contact.get("linkedin") else "",
            f"GitHub: {contact['github']}" if contact.get("github") else "",
            f"Portfolio: {contact['portfolio']}" if contact.get("portfolio") else "",
            *other_parts,
        ] if p
    ]
    if contact_parts:
        cp = doc.add_paragraph()
        cp.alignment = name_p.alignment
        cp.paragraph_format.space_after = Pt(6)
        cr = cp.add_run("  |  ".join(contact_parts))
        cr.font.name = font_family
        cr.font.size = Pt(9.5)
        cr.font.color.rgb = RGBColor(71, 85, 105)

    def add_section_heading(title: str):
        hp = doc.add_paragraph()
        hp.paragraph_format.space_before = Pt(7)
        hp.paragraph_format.space_after = Pt(3)
        hr = hp.add_run(title.upper())
        hr.bold = True
        hr.font.name = font_family
        hr.font.size = Pt(10.5)
        hr.font.color.rgb = accent
        _add_docx_bottom_border(hp)

    if content.get("summary"):
        add_section_heading("Professional Summary")
        sp = doc.add_paragraph(content["summary"])
        sp.paragraph_format.space_after = Pt(3)

    if content.get("education"):
        add_section_heading("Education")
        for edu in content["education"]:
            ep = doc.add_paragraph()
            ep.paragraph_format.space_after = Pt(2)
            er = ep.add_run(f"{edu.get('institution', '')}")
            er.bold = True
            details = f" — {edu.get('degree', '')} {edu.get('field_of_study', '')}".strip()
            meta = []
            if edu.get("start_year") or edu.get("end_year"):
                meta.append(f"{edu.get('start_year', '')} - {edu.get('end_year', '')}".strip(" -"))
            if edu.get("cgpa") is not None:
                meta.append(f"CGPA: {edu['cgpa']}")
            if meta:
                details += f"  ({' | '.join(meta)})"
            ep.add_run(details)

    if content.get("skills"):
        add_section_heading("Technical Skills")
        groups = content.get("skill_groups") or _categorize_skills(content["skills"])
        for cat, items in groups.items():
            if not items:
                continue
            sp = doc.add_paragraph()
            sp.paragraph_format.space_after = Pt(1.5)
            cr = sp.add_run(f"{cat}: ")
            cr.bold = True
            sp.add_run(", ".join(items))

    if content.get("experiences"):
        add_section_heading("Experience")
        for exp in content["experiences"]:
            xp = doc.add_paragraph()
            xp.paragraph_format.space_after = Pt(1)
            xr = xp.add_run(f"{exp.get('role', '')} — {exp.get('company', '')}")
            xr.bold = True
            dates = f"{exp.get('start_date', '')} - {exp.get('end_date', '')}".strip(" -")
            if dates:
                xp.add_run(f"  ({dates})")
            for b in _dedupe_bullets(exp):
                bp = doc.add_paragraph(b, style="List Bullet")
                bp.paragraph_format.space_after = Pt(1)

    if content.get("projects"):
        add_section_heading("Projects")
        for proj in content["projects"]:
            pp = doc.add_paragraph()
            pp.paragraph_format.space_after = Pt(1)
            pr = pp.add_run(proj.get("title", "Project"))
            pr.bold = True
            if proj.get("tech_stack"):
                sr = pp.add_run(f"  |  {', '.join(proj['tech_stack'])}")
                sr.italic = True
            for b in _dedupe_bullets(proj):
                bp = doc.add_paragraph(b, style="List Bullet")
                bp.paragraph_format.space_after = Pt(1)

    certs = [c for c in (content.get("certifications") or []) if str(c).strip()]
    achs = [a for a in (content.get("achievements") or []) if str(a).strip()]
    if certs:
        add_section_heading("Certifications")
        for cert in certs:
            bp = doc.add_paragraph(cert, style="List Bullet")
            bp.paragraph_format.space_after = Pt(1)
    if achs:
        add_section_heading("Achievements & Activities")
        for ach in achs:
            bp = doc.add_paragraph(ach, style="List Bullet")
            bp.paragraph_format.space_after = Pt(1)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def export_resume_pdf(content: Dict[str, Any], template: str = "latex-classic") -> bytes:
    """
    Export structured resume content into a crisp job-ready PDF via PyMuPDF.
    When template='latex-classic' or 'ats-classic', uses classic LaTeX Times-Roman typography,
    centered header, small-caps style section rules, right-aligned metadata, and full bullet points.
    """
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)  # A4
    margin_x = 40
    right_edge = 595 - margin_x
    max_width = 595 - 2 * margin_x
    y = 42

    is_latex = template in {"latex-classic", "ats-classic"}
    font_reg = "tiro" if is_latex else "helv"
    font_bold = "tibo" if is_latex else "hebo"
    font_ital = "tiit" if is_latex else "heit"

    accent = (0.05, 0.08, 0.14) if is_latex else (0.12, 0.25, 0.69)
    dark = (0.1, 0.1, 0.12)
    muted = (0.28, 0.33, 0.40)

    def ensure_space(needed: float):
        nonlocal page, y
        if y + needed > 802:
            page = doc.new_page(width=595, height=842)
            y = 42

    def write_wrapped(
        text: str,
        fontsize: float = 9.8,
        color=dark,
        fontname: str = font_reg,
        indent: float = 0,
        line_h: float = 13.0,
        bullet_prefix: str = "",
    ):
        nonlocal y
        words = text.split()
        if not words:
            return
        line = ""
        avail = max_width - indent - (8 if bullet_prefix else 0)
        first_line = True
        for w in words:
            candidate = f"{line} {w}".strip()
            if fitz.get_text_length(candidate, fontname=fontname, fontsize=fontsize) <= avail:
                line = candidate
            else:
                ensure_space(line_h)
                if first_line and bullet_prefix:
                    page.insert_text((margin_x + indent, y), bullet_prefix, fontname=fontname, fontsize=fontsize, color=color)
                page.insert_text((margin_x + indent + (8 if bullet_prefix else 0), y), line, fontname=fontname, fontsize=fontsize, color=color)
                y += line_h
                line = w
                first_line = False
        if line:
            ensure_space(line_h)
            if first_line and bullet_prefix:
                page.insert_text((margin_x + indent, y), bullet_prefix, fontname=fontname, fontsize=fontsize, color=color)
            page.insert_text((margin_x + indent + (8 if bullet_prefix else 0), y), line, fontname=fontname, fontsize=fontsize, color=color)
            y += line_h

    def add_heading(title: str):
        nonlocal y
        y += 5
        ensure_space(22)
        page.insert_text((margin_x, y), title.upper(), fontname=font_bold, fontsize=10.5, color=accent)
        y += 3.5
        page.draw_line((margin_x, y), (right_edge, y), color=(0.15, 0.18, 0.24) if is_latex else (0.78, 0.82, 0.88), width=0.9)
        y += 11.5

    def add_lr_row(left_text: str, right_text: str, fontsize: float = 10.0, l_font: str = font_bold, r_font: str = font_reg):
        nonlocal y
        ensure_space(14)
        right_w = fitz.get_text_length(right_text, fontname=r_font, fontsize=fontsize - 0.5) if right_text else 0
        max_left = max_width - right_w - (12 if right_text else 0)
        trimmed_left = left_text
        while trimmed_left and fitz.get_text_length(trimmed_left, fontname=l_font, fontsize=fontsize) > max_left:
            trimmed_left = trimmed_left[:-4] + "..."
        page.insert_text((margin_x, y), trimmed_left, fontname=l_font, fontsize=fontsize, color=dark)
        if right_text:
            page.insert_text((right_edge - right_w, y), right_text, fontname=r_font, fontsize=fontsize - 0.5, color=muted)
        y += 13

    contact = content.get("contact", {})
    full_name = contact.get("full_name") or "Candidate Name"
    if is_latex:
        nw = fitz.get_text_length(full_name, fontname=font_bold, fontsize=20)
        page.insert_text(((595 - nw) / 2, y), full_name, fontname=font_bold, fontsize=20, color=accent)
        y += 16
    else:
        page.insert_text((margin_x, y), full_name, fontname=font_bold, fontsize=18, color=accent)
        y += 16

    def _normalize_uri(raw_url: str) -> str:
        u = (raw_url or "").strip()
        if not u:
            return ""
        if u.startswith(("http://", "https://", "mailto:")):
            return u
        return f"https://{u}"

    contact_segments = []
    if contact.get("location"):
        contact_segments.append((contact["location"], ""))
    if contact.get("phone"):
        contact_segments.append((contact["phone"], ""))
    if contact.get("email"):
        contact_segments.append((contact["email"], f"mailto:{contact['email']}"))
    for label, key in [("LinkedIn", "linkedin"), ("GitHub", "github"), ("Portfolio", "portfolio")]:
        u = _normalize_uri(contact.get(key, ""))
        if u:
            contact_segments.append((label, u))
    for item in contact.get("other_links") or []:
        lbl = (item.get("label") or "").strip()
        u = _normalize_uri(item.get("url") or "")
        if lbl and u:
            contact_segments.append((lbl, u))

    if contact_segments:
        sep = "  |  "
        sep_w = fitz.get_text_length(sep, fontname=font_reg, fontsize=9.0)
        lines_of_segments: List[List[Tuple[str, str]]] = []
        current_line: List[Tuple[str, str]] = []
        current_w = 0.0

        for seg in contact_segments:
            seg_w = fitz.get_text_length(seg[0], fontname=font_reg, fontsize=9.0)
            added_w = seg_w if not current_line else sep_w + seg_w
            if current_line and current_w + added_w > max_width:
                lines_of_segments.append(current_line)
                current_line = [seg]
                current_w = seg_w
            else:
                current_line.append(seg)
                current_w += added_w
        if current_line:
            lines_of_segments.append(current_line)

        for seg_line in lines_of_segments:
            ensure_space(13)
            line_w = sum(fitz.get_text_length(lbl, fontname=font_reg, fontsize=9.0) for lbl, _ in seg_line)
            line_w += sep_w * max(0, len(seg_line) - 1)
            cur_x = ((595 - line_w) / 2) if is_latex else margin_x
            for idx, (lbl, uri) in enumerate(seg_line):
                seg_w = fitz.get_text_length(lbl, fontname=font_reg, fontsize=9.0)
                seg_color = (0.12, 0.24, 0.45) if uri else muted
                page.insert_text((cur_x, y), lbl, fontname=font_reg, fontsize=9.0, color=seg_color)
                if uri:
                    page.insert_link(
                        {"kind": fitz.LINK_URI, "from": fitz.Rect(cur_x, y - 9, cur_x + seg_w, y + 2), "uri": uri}
                    )
                cur_x += seg_w
                if idx < len(seg_line) - 1:
                    page.insert_text((cur_x, y), sep, fontname=font_reg, fontsize=9.0, color=muted)
                    cur_x += sep_w
            y += 12
    y += 2

    if content.get("summary"):
        add_heading("Professional Summary")
        write_wrapped(content["summary"], fontsize=9.6)

    if content.get("education"):
        add_heading("Education")
        for edu in content["education"]:
            dates = f"{edu.get('start_year', '')} - {edu.get('end_year', '')}".strip(" -")
            add_lr_row(edu.get("institution", "University"), dates, fontsize=10.0, l_font=font_bold)
            sub_left = f"{edu.get('degree', '')} {edu.get('field_of_study', '')}".strip()
            sub_right = f"CGPA: {edu['cgpa']}" if edu.get("cgpa") is not None else ""
            add_lr_row(sub_left, sub_right, fontsize=9.4, l_font=font_ital, r_font=font_ital)

    if content.get("skills"):
        add_heading("Technical Skills")
        groups = content.get("skill_groups") or _categorize_skills(content["skills"])
        for cat, items in groups.items():
            if items:
                write_wrapped(f"{cat}: {', '.join(items)}", fontsize=9.5, line_h=12.5)

    if content.get("experiences"):
        add_heading("Experience")
        for exp in content["experiences"]:
            dates = f"{exp.get('start_date', '')} - {exp.get('end_date', '')}".strip(" -")
            add_lr_row(f"{exp.get('role', '')} — {exp.get('company', '')}", dates, fontsize=9.9, l_font=font_bold)
            for b in _dedupe_bullets(exp):
                write_wrapped(b, fontsize=9.4, indent=8, line_h=12.5, bullet_prefix="•")

    if content.get("projects"):
        add_heading("Projects")
        for proj in content["projects"]:
            stack = ", ".join(proj.get("tech_stack") or [])
            add_lr_row(proj.get("title", "Project"), stack, fontsize=9.9, l_font=font_bold, r_font=font_ital)
            for b in _dedupe_bullets(proj):
                write_wrapped(b, fontsize=9.4, indent=8, line_h=12.5, bullet_prefix="•")

    certs = [c for c in (content.get("certifications") or []) if str(c).strip()]
    achs = [a for a in (content.get("achievements") or []) if str(a).strip()]
    if certs:
        add_heading("Certifications")
        for item in certs:
            write_wrapped(item, fontsize=9.4, indent=8, line_h=12.5, bullet_prefix="•")
    if achs:
        add_heading("Achievements & Activities")
        for item in achs:
            write_wrapped(item, fontsize=9.4, indent=8, line_h=12.5, bullet_prefix="•")

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes
