from __future__ import annotations


from pathlib import Path

import numpy as np

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


NAVY = colors.HexColor("#12233f")
BLUE = colors.HexColor("#2056a8")

PURPLE = colors.HexColor("#6d3fc0")


INK = colors.HexColor("#253858")
MUTED = colors.HexColor("#59697a")

PALE = colors.HexColor("#f7f9fc")


def _fonts():
    candidates = [
        ("PortfolioSans", "C:/Windows/Fonts/arial.ttf"),
        ("PortfolioSans-Bold", "C:/Windows/Fonts/arialbd.ttf"),
    ]
    for name, path in candidates:
        if Path(path).exists() and name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, path))
    return "PortfolioSans" if "PortfolioSans" in pdfmetrics.getRegisteredFontNames() else "Helvetica"


FONT = _fonts()
BOLD = "PortfolioSans-Bold" if "PortfolioSans-Bold" in pdfmetrics.getRegisteredFontNames() else "Helvetica-Bold"


def styles():
    s = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("TitleX", parent=s["Title"], fontName=BOLD, fontSize=25, leading=30, textColor=NAVY, alignment=TA_LEFT, spaceAfter=12),
        "subtitle": ParagraphStyle("Subtitle", parent=s["Normal"], fontName=FONT, fontSize=11, leading=16, textColor=MUTED, spaceAfter=18),
        "h1": ParagraphStyle("H1X", parent=s["Heading1"], fontName=BOLD, fontSize=17, leading=21, textColor=NAVY, spaceBefore=8, spaceAfter=10),
        "h2": ParagraphStyle("H2X", parent=s["Heading2"], fontName=BOLD, fontSize=12.5, leading=16, textColor=BLUE, spaceBefore=7, spaceAfter=6),
        "body": ParagraphStyle("BodyX", parent=s["BodyText"], fontName=FONT, fontSize=9.2, leading=13.2, textColor=INK, alignment=TA_JUSTIFY, spaceAfter=7),
        "small": ParagraphStyle("SmallX", parent=s["BodyText"], fontName=FONT, fontSize=7.7, leading=10.4, textColor=MUTED, spaceAfter=4),
        "caption": ParagraphStyle("CaptionX", parent=s["BodyText"], fontName=FONT, fontSize=7.6, leading=10, textColor=MUTED, alignment=TA_CENTER, spaceBefore=4, spaceAfter=9),
        "abstract": ParagraphStyle("AbstractX", parent=s["BodyText"], fontName=FONT, fontSize=9, leading=13.2, textColor=INK, backColor=PALE, borderColor=colors.HexColor("#d8e1eb"), borderWidth=.6, borderPadding=10, spaceAfter=14),
        "callout": ParagraphStyle("CalloutX", parent=s["BodyText"], fontName=FONT, fontSize=9, leading=13, textColor=NAVY, backColor=colors.HexColor("#eef6ff"), borderColor=colors.HexColor("#b9d6f5"), borderWidth=.7, borderPadding=9, spaceAfter=10),
        "ref": ParagraphStyle("RefX", parent=s["BodyText"], fontName=FONT, fontSize=7.3, leading=9.3, textColor=INK, leftIndent=10, firstLineIndent=-10, spaceAfter=3),
    }


ST = styles()


def P(text, kind="body"):
    return Paragraph(text, ST[kind])


class ResearchDoc(BaseDocTemplate):
    def __init__(self, filename, title, **kw):
        super().__init__(filename, pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=20*mm, bottomMargin=18*mm, **kw)
        self.paper_title = title
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="normal")
        self.addPageTemplates(PageTemplate(id="paper", frames=frame, onPage=self._page))

    def _page(self, canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#d9e2ec"))
        canvas.line(self.leftMargin, A4[1]-13*mm, A4[0]-self.rightMargin, A4[1]-13*mm)
        canvas.setFont(FONT, 7)
        canvas.setFillColor(MUTED)
        canvas.drawString(self.leftMargin, A4[1]-10*mm, self.paper_title[:85])
        canvas.drawRightString(A4[0]-self.rightMargin, 10*mm, f"{doc.page}")
        canvas.restoreState()


class FlowDiagram(Flowable):
    def __init__(self, labels, width=470, height=105, color=BLUE):
        super().__init__()
        self.labels, self.width, self.height, self.color = labels, width, height, color

    def draw(self):
        c = self.canv
        n = len(self.labels)
        gap = 17
        bw = (self.width-gap*(n-1))/n
        y, bh = 28, 56
        for i, label in enumerate(self.labels):
            x = i*(bw+gap)
            c.setFillColor(colors.HexColor("#eef4fb") if i%2==0 else colors.HexColor("#edf8f4"))
            c.setStrokeColor(self.color)
            c.roundRect(x, y, bw, bh, 7, fill=1, stroke=1)
            c.setFillColor(NAVY)
            c.setFont(BOLD, 8)
            words = label.split()
            lines = []
            while words:
                line = words.pop(0)
                while words and c.stringWidth(line+" "+words[0], BOLD, 8) < bw-12:
                    line += " "+words.pop(0)
                lines.append(line)
            for j,line in enumerate(lines[:3]):
                c.drawCentredString(x+bw/2, y+bh/2+7-j*11, line)
            if i < n-1:
                c.setStrokeColor(MUTED)
                c.setFillColor(MUTED)
                ax = x+bw+3
                c.line(ax, y+bh/2, ax+gap-7, y+bh/2)
                p = c.beginPath(); p.moveTo(ax+gap-7,y+bh/2); p.lineTo(ax+gap-12,y+bh/2+3); p.lineTo(ax+gap-12,y+bh/2-3); p.close()
                c.drawPath(p, fill=1, stroke=0)


class LineChart(Flowable):
    def __init__(self, series, labels=None, width=470, height=210, title=""):
        super().__init__()
        self.series = [(name, np.asarray(vals,dtype=float), color) for name,vals,color in series]
        self.labels, self.width, self.height, self.title = labels, width, height, title

    def draw(self):
        c=self.canv; ml,mb,mr,mt=45,32,15,30
        vals=np.concatenate([v[np.isfinite(v)] for _,v,_ in self.series])
        lo,hi=float(vals.min()),float(vals.max())
        if hi<=lo: hi=lo+1
        c.setFillColor(PALE); c.roundRect(0,0,self.width,self.height,6,fill=1,stroke=0)
        c.setFillColor(NAVY); c.setFont(BOLD,10); c.drawString(10,self.height-17,self.title)
        for q in range(5):
            y=mb+q*(self.height-mb-mt)/4
            c.setStrokeColor(colors.HexColor("#dfe7ef")); c.line(ml,y,self.width-mr,y)
            val=lo+q*(hi-lo)/4
            c.setFillColor(MUTED); c.setFont(FONT,6.5); c.drawRightString(ml-5,y-2,f"{val:.3f}")
        maxn=max(len(v) for _,v,_ in self.series)
        for name,v,col in self.series:
            c.setStrokeColor(col); c.setLineWidth(1.5)
            path=c.beginPath()
            for i,val in enumerate(v):
                x=ml+i*(self.width-ml-mr)/max(1,len(v)-1)
                y=mb+(val-lo)*(self.height-mb-mt)/(hi-lo)
                (path.moveTo if i==0 else path.lineTo)(x,y)
            c.drawPath(path,fill=0,stroke=1)
        x=self.width-150
        for j,(name,_,col) in enumerate(self.series):
            y=self.height-15-j*11
            c.setStrokeColor(col); c.setLineWidth(2); c.line(x,y,x+14,y)
            c.setFillColor(INK); c.setFont(FONT,6.5); c.drawString(x+18,y-2,name)


def _table(data, widths=None, header=True, font=7.6):
    t=Table(data,colWidths=widths,repeatRows=1 if header else 0,hAlign="LEFT")
    cmds=[("FONTNAME",(0,0),(-1,-1),FONT),("FONTSIZE",(0,0),(-1,-1),font),("TEXTCOLOR",(0,0),(-1,-1),INK),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#dce3eb")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,PALE]),("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]
    if header: cmds += [("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),colors.white),("FONTNAME",(0,0),(-1,0),BOLD)]
    t.setStyle(TableStyle(cmds)); return t


def _title_story(title, subtitle, abstract):
    return [Spacer(1,12*mm),P(title,"title"),P(subtitle,"subtitle"),P("<b>Abstract.</b> "+abstract,"abstract"),P("Research artifact | Generated 29 September 2026 | Reproducible evidence package","small"),Spacer(1,4*mm),FlowDiagram(["Retained inputs","Point-in-time transformation","Model or estimator","Held-out diagnostics","Evidence and paper"]),P("Figure 1. Evidence lineage used throughout the project.","caption"),PageBreak()]


def _section(title, body):
    return [P(title,"h1"),P(body)]


def _refs(items):
    out=[P("References","h1")]
    out += [P(f"[{i+1}] {x}","ref") for i,x in enumerate(items)]
    return out


def _artifact_appendix(project, compute, claim_file, data_note):
    return [
        PageBreak(),
        P("Artifact and reproducibility appendix", "h1"),
        P(f"<b>Artifact.</b> {project}. The root command regenerates processed data, numerical results, figures, and the paper from retained inputs."),
        _table([
            ["Item", "Disclosure"],
            ["Compute", compute],
            ["Determinism", "Seed 20260929; chronological ordering; no randomized train/test shuffle"],
            ["Primary evidence", claim_file],
            ["Data boundary", data_note],
            ["Verification", "Unit tests, feasibility checks, source hashes, PDF render inspection"],
        ], [105, 360]),
        Spacer(1, 8),
        P("Reproducibility checklist", "h2"),
        P("The estimand, assumptions, hyperparameters, data split, baselines, evaluation metrics, compute path, uncertainty analysis, and limitations are stated. All preprocessing and figure-generating code is included. Results should be independently reproduced before submission."),
        P("Responsible-use statement", "h2"),
        P("This work is educational financial research, not investment advice. The study does not support automated deployment without independent model validation, licensed market data, execution modeling, monitoring, and governance."),
    ]


def _build_event(root: Path, m: dict):
    path=root/"04_event_driven_backtester"/"output"/"pdf"/"fomc_event_study_paper.pdf"
    doc=ResearchDoc(str(path),"FOMC Event-Driven Backtester")
    s=_title_story("Event-Driven Backtester","FOMC announcement returns, placebo inference, and multiple-testing control",f"We study {m['sample']['event_count']} scheduled FOMC policy-decision dates between {m['sample']['start']} and {m['sample']['end']}. SPY close-to-close returns are measured over 1, 2, and 5 trading days, with bootstrap intervals, matched-day randomization, and Holm-adjusted p-values.")
    s += _section("1. Motivation and estimand","Event studies organize market behavior around information arrivals. The estimand here is the average close-to-close SPY return from the event-date close to a future close. Because policy statements are typically released before the close, this window omits part of the announcement-day move and must not be described as the full market reaction.")
    s += [P("Causal boundary","callout"),P(m['identification']),FlowDiagram(["Official calendar","Trading-day alignment","Forward return windows","Bootstrap and placebo","Multiplicity-aware report"]),P("Figure 1. Event study evidence pipeline.","caption"),PageBreak()]
    s += [P("2. Event calendar and alignment","h1"),P("The stored event file transcribes scheduled decision dates from the Federal Reserve's meeting calendars for 2018-2025, including the emergency March 2020 decisions. Each calendar date maps to the first market session on or after the event date. The raw and aligned dates are retained side by side."),P("Window definitions","h2"),_table([["Horizon","Return","Risk companion"],["1 trading day","S(t+1)/S(t)-1","Minimum path return through t+1"],["2 trading days","S(t+2)/S(t)-1","Minimum path return through t+2"],["5 trading days","S(t+5)/S(t)-1","Minimum path return through t+5"]],[130,180,150]),P("Overlapping events","h2"),P("FOMC meetings are widely spaced, so forward windows do not overlap each other. They can overlap unrelated macro or earnings news; this is a limitation, not something daily prices can solve."),PageBreak()]
    rows=[["Horizon","N","Mean","Median","Hit rate","MAE","95% bootstrap CI","Holm p"]]
    for h in [1,2,5]:
        z=m['horizons'][str(h)]; rows.append([f"{h}d",str(z['n']),f"{z['mean']:.2%}",f"{z['median']:.2%}",f"{z['hit_rate']:.1%}",f"{z['mean_max_adverse_excursion']:.2%}",f"[{z['bootstrap_ci95'][0]:.2%}, {z['bootstrap_ci95'][1]:.2%}]",f"{z['holm_adjusted_p']:.3f}"])
    s += [P("3. Results","h1"),_table(rows,[40,28,48,48,50,48,115,47],font=6.5),Spacer(1,8),P("The bootstrap interval estimates uncertainty in the event-sample mean. The matched-day randomization compares the absolute event mean with means from non-event trading days; Holm adjustment controls family-wise error across the three pre-specified horizons."),PageBreak()]
    means=[m['horizons'][str(h)]['mean']*100 for h in [1,2,5]]
    lo=[m['horizons'][str(h)]['bootstrap_ci95'][0]*100 for h in [1,2,5]]
    hi=[m['horizons'][str(h)]['bootstrap_ci95'][1]*100 for h in [1,2,5]]
    s += [P("4. Visual evidence","h1"),LineChart([("Mean return (%)",means,PURPLE),("CI lower",lo,colors.HexColor('#94a3b8')),("CI upper",hi,colors.HexColor('#64748b'))],title="Event-window means and bootstrap bounds"),P("Figure 2. Values correspond to 1-, 2-, and 5-trading-day horizons in order.","caption"),P("Statistical versus economic significance","h2"),P("A small p-value would not establish a tradable strategy because the entry price, announcement timing, slippage, and ex ante event selection matter. Conversely, a wide interval is substantive evidence that the sample is too small for a precise claim."),PageBreak()]
    s += [P("5. Backtester architecture","h1"),P("The framework separates event objects, market-data alignment, signal generation, and performance measurement. That separation prevents a common error: embedding calendar assumptions inside trading logic and then silently changing them during analysis."),_table([["Layer","Responsibility","Audit output"],["Calendar","Event identity and scheduled date","Raw CSV"],["Alignment","Map to tradable session","Calendar vs market date"],["Window engine","Forward returns and adverse excursion","Event-level table"],["Inference","Bootstrap, placebo, Holm correction","Metrics JSON"],["Reporting","Tables, figures, limitations","PDF and SVG"]],[85,200,175]),P("Extensions","h2"),P("With intraday data, estimate pre/post announcement windows and separate statement from press-conference effects. With expectations data, condition on policy surprises rather than the mere occurrence of a meeting."),PageBreak()]
    s += [P("6. Threats to validity and conclusion","h1"),P("The sample is small, daily closes miss the immediate reaction, event dates are anticipated, and macro news can confound the window. Emergency meetings differ from scheduled meetings. The placebo design matches neither volatility nor macro state exactly. These limitations cap the strength of the conclusion."),P("Defensible conclusion","callout"),P("The artifact demonstrates a statistically disciplined event-study workflow. It does not claim that FOMC days offer persistent excess returns. Its strongest portfolio signal is research hygiene: explicit event provenance, alignment rules, uncertainty, placebo inference, and multiplicity control."),PageBreak()]
    robust=m.get('robustness',[])
    if robust:
        s += [P("7. Robustness and subsample stability","h1"),_table([["Horizon","Winsorized mean","Ex emergency","2018-21","2022-25","Sign-test p"]]+[[f"{x['horizon']}d",f"{x['winsorized_mean']:.2%}",f"{x['mean_excluding_emergency_2020']:.2%}",f"{x['mean_2018_2021']:.2%}",f"{x['mean_2022_2025']:.2%}",f"{x['sign_test_p']:.3f}"] for x in robust],[55,85,85,75,75,70],font=6.8),Spacer(1,8),P("Winsorization limits the influence of extreme observations; excluding emergency decisions checks event heterogeneity; the split sample exposes instability across policy eras; and the exact sign test avoids a normal-return assumption. These are robustness checks, not additional opportunities to search for significance."),P("Falsification criterion","h2"),P("The null interpretation would be rejected only by a pre-registered intraday surprise design that remains significant after transaction costs, alternative windows, macro controls, and family-wise multiplicity correction.")]
    s += _artifact_appendix("FOMC event study", "CPU only; approximately 10 seconds for 5,000 bootstrap and 3,000 placebo draws per horizon", "metrics.json, robustness.csv, and event_returns.csv", "Official calendar dates with public daily SPY prices; intraday causal claims are out of scope.")
    s += _refs(["Board of Governors of the Federal Reserve System. FOMC meeting calendars and historical materials. Accessed 2026-09-29.","MacKinlay, A.C. (1997). Event Studies in Economics and Finance. Journal of Economic Literature 35(1).","Benjamini, Y. and Hochberg, Y. (1995). Controlling the False Discovery Rate. Journal of the Royal Statistical Society B 57(1).","QuantStart. Event-Driven Backtesting with Python, Part I."])
    doc.build(s)
