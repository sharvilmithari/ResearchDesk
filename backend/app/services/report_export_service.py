"""ResearchDesk report formats built from the same cited evidence."""
import json
from pathlib import Path
import re

from fpdf import FPDF, XPos, YPos

from app.config.settings import get_settings
from app.schemas.agent import CompetitiveIntelligenceReport
from app.utils.security import validate_public_url


def public_report(report: CompetitiveIntelligenceReport) -> dict:
    return report.model_dump(exclude={
        "run_id": True, "mode": True, "iterations_used": True, "verification": True,
        "citations": {"__all__": {"provider"}},
        "sentiment_breakdown": {"model_used"},
    })


def render_report_json(report: CompetitiveIntelligenceReport) -> str:
    return json.dumps(public_report(report), indent=2, ensure_ascii=False)


def _sections(report: CompetitiveIntelligenceReport):
    source_numbers = {citation.url: index for index, citation in enumerate(report.citations, 1)}

    def cite(urls):
        return " ".join(f"[{source_numbers[url]}]" for url in urls if url in source_numbers)

    yield "Research objective", [report.research_objective]
    yield "Overview", [f"{report.executive_summary} {cite(report.summary_source_urls)}"]
    for key, heading in (("overview", "Key findings"), ("market", "Market insights"), ("risk", "Risks and challenges")):
        yield heading, [f"{item.title} — {item.text} {cite(item.source_urls)}"
                        for item in report.findings if item.category == key] or ["Insufficient evidence."]
    sector = [f"{item.sector + ': ' if item.sector else ''}{item.title} — {item.text} {cite(item.source_urls)}"
              for item in report.findings if item.category == "sector"]
    if sector or report.target_type in {"company", "brand"}:
        yield "Sector performance", sector or ["Sector performance could not be verified from the available sources."]
    sentiment = report.sentiment_breakdown
    if sentiment.total_analyzed:
        sample = [f"Sample of {sentiment.total_analyzed} analysed items. This sample cannot estimate market-wide opinion.",
                  f"Positive {sentiment.positive_pct}% · Neutral {sentiment.neutral_pct}% · Negative {sentiment.negative_pct}%"]
        for label, entries in (("Positive feedback", sentiment.praised_features),
                               ("Negative feedback", sentiment.recurring_complaints),
                               ("Potential unmet needs", sentiment.customer_needs)):
            sample.extend(f"{label} — {entry} {cite([sentiment.theme_sources.get(entry)])}" for entry in entries)
        for theme in sentiment.themes:
            label = {"praise": "Recurring praise", "complaint": "Recurring complaint", "need": "Potential unmet need"}[theme.label]
            sample.append(f"{label} — {theme.text} {cite(theme.source_urls)}")
        yield "Customer insights", sample
    else:
        yield "Customer insights", ["Insufficient evidence."]
    competitors = []
    for item in report.competitors:
        entries = [f"{item.name} {cite(item.source_urls)}", item.positioning,
                   f"Audience: {item.target_audience}", f"Pricing: {item.pricing}"]
        for label, values in (("Offerings", item.product_features), ("Strengths", item.strengths),
                              ("Weaknesses", item.weaknesses)):
            if values:
                entries.append(f"{label}: {', '.join(values)}")
        competitors.append(" · ".join(entries))
    yield "Competitors", competitors or ["Insufficient evidence."]
    yield "Recent news", [
        f"{item['title']} · {item.get('source') or 'Publisher unavailable'} · "
        f"{item.get('published_date') or 'Publication date unavailable'} {cite([item.get('url')])}"
        + (f" — {item['summary']}" if item.get("summary") and item["summary"] != item["title"] else "")
        for item in report.recent_developments
    ] or ["Insufficient evidence."]
    yield "Opportunities", [f"Hypothesis — {item.title}. {item.rationale} {cite(item.supporting_urls)}"
                            for item in report.market_opportunities] or ["Insufficient evidence."]
    if report.evidence_limitations:
        yield "Evidence limitations", report.evidence_limitations


def safe_link(url: str) -> str | None:
    try:
        return validate_public_url(url)
    except ValueError:
        return None


def markdown_text(text: str) -> str:
    return re.sub(r"([\\<>*_`|\[\]~])", r"\\\1", " ".join(text.split()))


def render_report_markdown(report: CompetitiveIntelligenceReport) -> str:
    lines = [f"# ResearchDesk — {markdown_text(report.target_name)}",
             f"Generated {report.generated_at_utc[:10]}", ""]
    for title, entries in _sections(report):
        lines.extend([f"## {title}", ""])
        for entry in entries:
            text = markdown_text(entry)
            # Link only citation markers generated at the end of a finding.
            text = re.sub(r"\\\[(\d+)\\\](?=(?: \\\[\d+\\\])*$)", r"[\1](#source-\1)", text)
            lines.append(f"- {text}")
        lines.append("")
    lines.extend(["## Sources", ""])
    for index, item in enumerate(report.citations, 1):
        link = safe_link(item.url)
        label = markdown_text(item.title)
        source = f"[{label}](<{link}>)" if link else label
        lines.append(f'<a id="source-{index}"></a> {index}. {source} · {markdown_text(item.source)}'
                     f' · Published {markdown_text(item.published_date or "Not available")}'
                     f' · Retrieved {markdown_text(item.retrieval_timestamp or "Not available")}')
    return "\n".join(lines) + "\n"


def render_report_pdf(report: CompetitiveIntelligenceReport) -> bytes:
    pdf = FPDF()
    pdf.set_title(f"ResearchDesk — {report.target_name}")
    pdf.set_author("ResearchDesk")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()
    font = get_settings().pdf_font_path
    unicode_font = bool(font and Path(font).is_file())
    if unicode_font:
        pdf.add_font("Report", fname=font)

    def write(text: str, size: int = 10, heading: bool = False, link: str = ""):
        pdf.set_font("Report" if unicode_font else "Helvetica", "" if unicode_font or not heading else "B", size)
        pdf.set_x(pdf.l_margin)
        text = text if unicode_font else text.replace("—", "-").encode("latin-1", "replace").decode("latin-1")
        pdf.multi_cell(pdf.epw, 6, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT, link=link)

    write("ResearchDesk", 12, True)
    write(report.target_name, 22, True)
    write(f"Generated {report.generated_at_utc[:10]}", 10)
    for title, entries in _sections(report):
        pdf.ln(3)
        write(title, 13, True)
        for entry in entries:
            write(entry)
    pdf.ln(3)
    write("Sources", 13, True)
    for index, item in enumerate(report.citations, 1):
        write(f"[{index}] {item.title} · {item.source}", link=safe_link(item.url) or "")
        write(f"Published {item.published_date or 'Not available'} · Retrieved {item.retrieval_timestamp or 'Not available'}", 9)
    return bytes(pdf.output())
