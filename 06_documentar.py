"""Etapa 6: gera as figuras, o relatório técnico em PDF e o README com os números dos relatórios."""
import io
import re
from functools import partial

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, ListFlowable, ListItem, NextPageTemplate,
                                PageBreak, PageTemplate, Paragraph, Preformatted, Spacer, Table)
from reportlab.platypus.tableofcontents import TableOfContents

import config as c
from domicilios import conteudo as k

FIG = c.RELATORIOS / "figuras"
PDF = c.RAIZ / "documentos" / "relatorio-tecnico.pdf"
VERDE, TELHA, CINZA, TINTA = "#00897b", "#c8541b", "#8a8f8d", "#17302f"
RAMPA = matplotlib.colors.LinearSegmentedColormap.from_list("rampa", ["#c5e3dc", "#56aca3", "#178781", "#0c3233"])


# ---------- figuras ----------

def salvar(nome):
    plt.savefig(FIG / f"{nome}.png", dpi=170, bbox_inches="tight", facecolor="white")
    plt.close()


def limpar(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(color="#e6e6e6", lw=.6)
    ax.set_axisbelow(True)


def municipios(base):
    d = base[["municipio", "ix", "iy"]]
    _, ax = plt.subplots(figsize=(7, 6.4))
    grupos = (("Treinamento", c.CIDADES_TREINO, "#c9c9c9"), ("Aplicativo", c.CIDADES, VERDE), ("Prova", c.CIDADES_PROVA, TELHA))
    for nome, cods, cor in grupos:
        g = d[d.municipio.isin(cods)]
        ax.scatter(g.ix * .2, g.iy * .2, s=.25, color=cor, lw=0, rasterized=True)
        ax.scatter([], [], s=45, color=cor, marker="s", label=nome)
    nomes = {cod: c.NOMES.get(cod, "") for cod in [*c.CIDADES, *c.CIDADES_PROVA]}
    chave = []
    for n, (cod, nome) in enumerate(sorted(nomes.items(), key=lambda x: x[1]), 1):
        g = d[d.municipio == cod]
        ax.text(g.ix.median() * .2, g.iy.median() * .2, str(n), fontsize=7, ha="center", va="center", color="white", fontweight="bold")
        chave.append(f"{n}  {nome}")
    ax.text(1.04, .98, "\n".join(chave), transform=ax.transAxes, va="top", fontsize=9, linespacing=1.6, color=TINTA)
    ax.set_aspect("equal")
    ax.set_xlabel("Leste, km (UTM 23S)")
    ax.set_ylabel("Norte, km (UTM 23S)")
    ax.ticklabel_format(useOffset=False, style="plain")
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    limpar(ax)
    salvar("municipios")


def fluxo():
    _, ax = plt.subplots(figsize=(8, 4.6))
    ax.set(xlim=(0, 100), ylim=(0, 58))
    ax.axis("off")

    def caixa(x, y, w, h, texto, cor="#e9f1ef", borda=VERDE):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2", fc=cor, ec=borda, lw=1))
        ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", fontsize=8.5, color=TINTA)

    def seta(x0, y0, x1, y1):
        ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>", color=CINZA, lw=1.1, shrinkA=1, shrinkB=1))

    for x, t in ((0, "Mapas de construções\n(satélite, 2016 a 2023)"), (35, "Ligações de energia\n(distribuidoras)"), (70, "Censo 2010\n(setores e endereços)")):
        caixa(x, 47, 30, 10, t, "#f3f3f3", CINZA)
        seta(x + 15, 47, 50 if x == 35 else x + 15, 42)
    caixa(0, 32, 100, 10, "Preparação: tudo na mesma grade de 200 m, com repartição das ligações pelas construções")
    seta(25, 32, 25, 27)
    seta(75, 32, 75, 27)
    caixa(5, 17, 40, 10, "Árvores de decisão\n(88 informações por célula)")
    caixa(55, 17, 40, 10, "Rede neural\n(mapa, postes e informações)")
    seta(25, 17, 42, 10)
    seta(75, 17, 58, 10)
    caixa(30, 0, 40, 10, "Estimativa: média dos dois modelos")
    caixa(80, 0, 20, 10, "Censo 2022:\nmede o erro", "#fdeee6", TELHA)
    seta(80, 5, 70, 5)
    salvar("fluxo")


def dispersao(d):
    g = d.groupby([d.municipio, d.ix // 5, d.iy // 5])[["domicilios", "previsto"]].sum()
    g = g[(g.domicilios > 0) | (g.previsto >= .5)] + 1
    _, ax = plt.subplots(figsize=(5.6, 5))
    m = g.max().max() * 1.2
    ax.plot([1, m], [1, m], color=TELHA, lw=1.2, label="Estimativa igual ao Censo")
    ax.scatter(g.domicilios, g.previsto, s=7, color=VERDE, alpha=.35, lw=0, label="Quadrado de 1 km")
    ax.set(xscale="log", yscale="log", xlim=(1, m), ylim=(1, m), xlabel="Censo 2022 (domicílios + 1, escala logarítmica)", ylabel="Estimativa (domicílios + 1, escala logarítmica)")
    ax.legend(frameon=False, fontsize=9)
    limpar(ax)
    salvar("dispersao")


def mapa(d):
    g = d[d.municipio == 3549904]
    g = g[(g.domicilios >= 1) | (g.previsto >= 1)]
    f, eixos = plt.subplots(1, 2, figsize=(8, 5), sharex=True, sharey=True, layout="constrained")
    for ax, col, t in zip(eixos, ("domicilios", "previsto"), ("Censo 2022", "Estimativa")):
        x = g[g[col] >= 1]
        p = ax.scatter(x.ix * .2, x.iy * .2, c=x[col], s=1.6, marker="s", lw=0, cmap=RAMPA, norm=matplotlib.colors.LogNorm(1, 500))
        ax.set_title(t, fontsize=10)
        ax.set_aspect("equal")
        ax.ticklabel_format(useOffset=False, style="plain")
        ax.set_xlabel("Leste, km")
        limpar(ax)
    eixos[0].set_ylabel("Norte, km")
    b = f.colorbar(p, ax=eixos, shrink=.7, label="Domicílios por célula de 200 m", ticks=[1, 10, 100, 500])
    b.ax.set_yticklabels(["1", "10", "100", "500"])
    b.ax.set_ylim(1, 500)
    salvar("mapa")


def evolucao():
    e = pd.DataFrame(k.ler("evolucao")["cidades"]).T.sort_values("real") * 100
    y = np.arange(len(e))
    _, ax = plt.subplots(figsize=(7, 5.6))
    ax.hlines(y, e.real, e.estimado, color="#cfcfcf", lw=2)
    ax.scatter(e.real, y, s=34, color=TELHA, label="Real, dos Censos", zorder=3)
    ax.scatter(e.estimado, y, s=34, color=VERDE, marker="D", label="Estimada, pelas datas das ligações", zorder=3)
    ax.set_yticks(y, [k.ACENTOS.get(x, x) for x in e.index], fontsize=8)
    ax.set_xlim(0)
    ax.set_xlabel("Parcela dos domicílios de 2022 surgida depois de 2010 (%)")
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    limpar(ax)
    salvar("evolucao")


# ---------- relatório ----------

def fontes():
    arq = {"": "arial.ttf", "-B": "arialbd.ttf", "-I": "ariali.ttf", "-BI": "arialbi.ttf"}
    pasta = c.Path("C:/Windows/Fonts")
    reserva = {"": {}, "-B": {"weight": "bold"}, "-I": {"style": "italic"}, "-BI": {"weight": "bold", "style": "italic"}}
    for s, a in arq.items():        # sem Arial, usa a fonte que acompanha o Matplotlib
        f = pasta / a if (pasta / a).exists() else font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", **reserva[s]))
        pdfmetrics.registerFont(TTFont("Corpo" + s, str(f)))
    pdfmetrics.registerFontFamily("Corpo", normal="Corpo", bold="Corpo-B", italic="Corpo-I", boldItalic="Corpo-BI")


def estilos():
    e = partial(ParagraphStyle, fontName="Corpo", fontSize=12)
    return {"p": e("p", leading=18, alignment=TA_JUSTIFY, firstLineIndent=1.25 * cm, spaceAfter=0),
            "seguido": e("seguido", leading=18, alignment=TA_JUSTIFY),
            "resumo": e("resumo", leading=18, alignment=TA_JUSTIFY, spaceAfter=14),
            "item": e("item", leading=18, alignment=TA_JUSTIFY),
            "h1": e("h1", fontName="Corpo-B", leading=18, spaceAfter=18), "h2": e("h2", leading=18, spaceBefore=18, spaceAfter=18, keepWithNext=1),
            "centro": e("centro", fontName="Corpo-B", leading=18, alignment=TA_CENTER, spaceAfter=18),
            "legenda": e("legenda", fontSize=11, leading=13, alignment=TA_CENTER, spaceBefore=12, spaceAfter=5),
            "fonte": e("fonte", fontSize=10, leading=12, alignment=TA_CENTER, spaceBefore=4, spaceAfter=14),
            "cel": e("cel", fontSize=9.5, leading=11.5), "celn": e("celn", fontSize=9.5, leading=11.5, alignment=TA_CENTER),
            "ref": e("ref", leading=14, spaceAfter=14, uriWasteReduce=.4),
            "capa": e("capa", fontSize=13, leading=20, alignment=TA_CENTER), "titulo": e("titulo", fontName="Corpo-B", fontSize=16, leading=24, alignment=TA_CENTER),
            "nota": e("nota", leading=14, leftIndent=8 * cm, uriWasteReduce=.1), "cod": ParagraphStyle("cod", fontName="Courier", fontSize=10, leading=13, leftIndent=.5 * cm, spaceBefore=6, spaceAfter=10)}


def marca(t):
    """Markdown simples para a marcação do ReportLab."""
    t = t.replace("&", "&amp;").replace("<", "&lt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)
    t = re.sub(r"`(.+?)`", r'<font face="Courier" size="10.5">\1</font>', t)
    return re.sub(r"(https?://[^\s,]+?)(?=\.?(\s|$))", r'<link href="\1">\1</link>', t)


class Relatorio(BaseDocTemplate):
    def afterFlowable(self, f):
        for nivel, texto, chave, tipo in getattr(f, "indice", []):
            self.canv.bookmarkPage(chave)
            if tipo == "TOCEntry":
                self.canv.addOutlineEntry(texto, chave, nivel, closed=nivel == 0)
            self.notify(tipo, (nivel, marca(texto), self.page - 1, chave))      # a capa não é contada


def com_indice(f, nivel, texto, chave, tipo="TOCEntry"):
    f.indice = [(nivel, texto, chave, tipo)]
    return f


def equacao(tex, n, largura):
    buf = io.BytesIO()
    plt.figure(figsize=(.01, .01)).text(0, 0, f"${tex}$", fontsize=13)
    plt.savefig(buf, dpi=300, bbox_inches="tight", pad_inches=.03)
    plt.close()
    w, h = ImageReader(buf).getSize()
    buf.seek(0)
    t = Table([[Image(buf, w * 72 / 300, h * 72 / 300), Paragraph(f"({n})", E["fonte"])]], colWidths=[largura - 1.6 * cm, 1.6 * cm])
    t.setStyle([("ALIGN", (0, 0), (0, 0), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")])
    return t


def tabela(tipo, d, largura):
    def largo(t):
        return pdfmetrics.stringWidth(t, "Corpo-B", 9.5) + 14
    textos = [[str(x) for x in [col, *d[col]]] for col in d]
    minimo = [max(largo(p) for x in t for p in ([x] if len(x) <= 11 else x.split())) for t in textos]
    ideal = [max(m, min(max(map(largo, t)), 190)) for m, t in zip(minimo, textos)]
    folga = largura - sum(minimo)
    extra = [i - m for i, m in zip(ideal, minimo)]
    larguras = [m + folga * (x / sum(extra) if sum(extra) else 1 / len(extra)) for m, x in zip(minimo, extra)]
    linhas = [[Paragraph(f"<b>{marca(str(x))}</b>", E["celn" if j else "cel"]) for j, x in enumerate(d.columns)]]
    linhas += [[Paragraph(marca(str(x)), E["celn" if j and tipo == "tab" else "cel"]) for j, x in enumerate(l)] for l in d.to_numpy()]
    t = Table(linhas, colWidths=larguras, repeatRows=1)
    comum = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    # tabela: laterais abertas, como pede o IBGE; quadro: fechado
    t.setStyle(comum + ([("GRID", (0, 0), (-1, -1), .5, "black")] if tipo == "quadro" else
                        [(r, (0, i), (-1, i), .8, "black") for r, i in (("LINEABOVE", 0), ("LINEBELOW", 0), ("LINEBELOW", -1))]))
    return t


def montar(blocos, largura):
    for b in blocos:
        if b[0] == "h":
            yield com_indice(Paragraph(f"{b[1]} {b[2]}", E["h2"]), 1, f"{b[1]} {b[2]}", f"s{b[1]}")
        elif b[0] == "p":
            yield Paragraph(marca(b[1]), E["seguido" if b[1].startswith("em que") else "p"])
        elif b[0] in ("li", "ol"):
            itens = [ListItem(Paragraph(marca(x), E["item"]), leftIndent=1.9 * cm) for x in b[1]]
            yield ListFlowable(itens, bulletType="a" if b[0] == "ol" else "bullet", bulletFormat="%s)" if b[0] == "ol" else None, start=None if b[0] == "ol" else "–",
                               leftIndent=1.9 * cm, bulletFontName="Corpo", bulletFontSize=12, bulletDedent=.65 * cm)
        elif b[0] == "eq":
            yield Spacer(1, 8)
            yield equacao(b[2], b[1], largura)
            yield Spacer(1, 8)
        elif b[0] == "cod":
            yield Preformatted(b[1], E["cod"])
        else:
            tipo, n = b[0], b[1]
            if tipo == "fig":
                w, h = ImageReader(str(FIG / f"{b[2]}.png")).getSize()
                esc = min(largura / w, 12 * cm / h)
                corpo, titulo, fonte = Image(str(FIG / f"{b[2]}.png"), w * esc, h * esc), b[3], b[4]
            else:
                corpo, titulo, fonte = tabela(tipo, b[3], largura), b[2], b[4]
            texto = f"{k.ROTULO[tipo]} {n} – {titulo}"
            yield KeepTogether([com_indice(Paragraph(texto, E["legenda"]), 0, texto, f"{tipo}{n}", tipo), corpo, Paragraph("Fonte: " + marca(fonte), E["fonte"])])


def relatorio(secoes):
    esq, topo, dir_, base = 3 * cm, 3 * cm, 2 * cm, 2 * cm
    largura = A4[0] - esq - dir_
    quadro = Frame(esq, base, largura, A4[1] - topo - base, 0, 0, 0, 0)

    def numero(canv, doc):
        canv.setFont("Corpo", 10)
        canv.drawRightString(A4[0] - dir_, A4[1] - 2 * cm, str(doc.page - 1))

    doc = Relatorio(str(PDF), pagesize=A4, title=k.TITULO, author=k.AUTOR, subject=k.SUBTITULO, lang="pt-BR", creator="", producer="")
    doc.addPageTemplates([PageTemplate("inicio", quadro), PageTemplate("texto", quadro, onPage=numero)])
    lista = ParagraphStyle("lista", fontName="Corpo", fontSize=12, leading=18, rightIndent=1 * cm, endDots=" .")

    def indice(tipo, niveis):
        t = TableOfContents(notifyKind=tipo, levelStyles=niveis, dotsMinLevel=0, rightColumnWidth=1 * cm)
        return t
    f = [Paragraph(k.AUTOR.upper(), E["capa"]), Spacer(1, 7 * cm), Paragraph(k.TITULO.upper(), E["titulo"]), Paragraph(k.SUBTITULO, E["capa"]),
         Spacer(1, 11 * cm), Paragraph(str(k.ANO), E["capa"]), PageBreak(),
         Paragraph(k.AUTOR.upper(), E["capa"]), Spacer(1, 6 * cm), Paragraph(k.TITULO.upper(), E["titulo"]), Paragraph(k.SUBTITULO, E["capa"]), Spacer(1, 2 * cm),
         Paragraph("Relatório técnico do piloto de estimativa de domicílios com dados públicos. Descreve o problema, os dados, o método, a validação, os resultados e as limitações.", E["nota"]),
         Spacer(1, 1 * cm), Paragraph(marca(f"Aplicativo: {k.APP}"), E["nota"]), Paragraph(marca(f"Código: {k.CODIGO}"), E["nota"]),
         Spacer(1, 4.6 * cm), Paragraph(str(k.ANO), E["capa"]), PageBreak(),
         Paragraph("RESUMO", E["centro"]), Paragraph(marca(k.resumo()), E["resumo"]), Paragraph(f"<b>Palavras-chave:</b> {k.PALAVRAS}", E["seguido"]), PageBreak()]
    for tipo, t in (("fig", "LISTA DE FIGURAS"), ("quadro", "LISTA DE QUADROS"), ("tab", "LISTA DE TABELAS")):
        f += [Paragraph(t, E["centro"]), indice(tipo, [lista]), PageBreak()]
    f += [Paragraph("LISTA DE ABREVIATURAS E SIGLAS", E["centro"]),
          Table([[Paragraph(a, E["seguido"]), Paragraph(b, E["seguido"])] for a, b in k.SIGLAS], colWidths=[2.8 * cm, largura - 2.8 * cm], hAlign="LEFT", style=[("VALIGN", (0, 0), (-1, -1), "TOP")]), PageBreak(),
          Paragraph("SUMÁRIO", E["centro"]),
          indice("TOCEntry", [ParagraphStyle("s1", parent=lista, fontName="Corpo-B"), lista]), NextPageTemplate("texto"), PageBreak()]
    for n, titulo, blocos in secoes:
        t = f"{n} {titulo.upper()}"
        f += [com_indice(Paragraph(t, E["h1"]), 0, t, f"s{n}"), *montar(blocos, largura), PageBreak()]
    f += [com_indice(Paragraph("REFERÊNCIAS", E["centro"]), 0, "REFERÊNCIAS", "refs"), *[Paragraph(marca(x), E["ref"]) for x in k.REFERENCIAS]]
    PDF.parent.mkdir(exist_ok=True)
    doc.multiBuild(f)


def leiame(secoes):
    t = [f"# {k.TITULO}", f"Aplicativo: {k.APP}", f"Relatório técnico em PDF: [documentos/relatorio-tecnico.pdf](documentos/relatorio-tecnico.pdf)",
         "## Resumo", k.resumo(), f"**Palavras-chave:** {k.PALAVRAS}",
         "## Sumário", "\n".join(f"- [{n} {x}](#{n}-{x.lower().replace(' ', '-')})" for n, x, _ in secoes) + "\n- [Referências](#referências)"]
    for n, titulo, blocos in secoes:
        t += [f"## {n} {titulo}", k.markdown(blocos)]
    t += ["## Referências", "\n\n".join(k.REFERENCIAS)]
    (c.RAIZ / "README.md").write_text("\n\n".join(t) + "\n", encoding="utf-8", newline="\n")


def main():
    FIG.mkdir(exist_ok=True)
    plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 9, "axes.edgecolor": "#999999"})
    base = pd.read_parquet(c.BASE, columns=["municipio", "ano", "ix", "iy", "domicilios", "cobertura", "dentro"], filters=[("ano", "==", c.ANO_CENSO)])
    d = base.merge(pd.read_parquet(c.ESTIMATIVA), on=["municipio", "ix", "iy"])
    d = d[(d.cobertura >= .99) & (d.dentro > .999)]
    municipios(base)
    fluxo()
    dispersao(d)
    mapa(d)
    evolucao()
    secoes = k.secoes()
    relatorio(secoes)
    leiame(secoes)
    print("figuras, relatório e README gravados")


fontes()
E = estilos()
if __name__ == "__main__":
    main()
