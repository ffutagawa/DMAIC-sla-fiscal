"""Gera os modelos BPMN 2.0 (AS-IS e TO-BE) e as imagens SVG equivalentes.

Os arquivos .bpmn trazem o diagrama (BPMN DI) e podem ser importados no
Bizagi Modeler ou em qualquer ferramenta compatível com BPMN 2.0.

Uso:
    python scripts/gerar_bpmn.py
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape

RAIZ = Path(__file__).resolve().parents[1]
PASTA_BPMN = RAIZ / "bpmn"

LARGURA_TAREFA, ALTURA_TAREFA = 150, 70
LADO_GATEWAY = 50
RAIO_EVENTO = 18
TOPO_POOL, ALTURA_RAIA, FAIXA_ROTULO = 110, 140, 44
X_POOL = 30

TINTA, TEXTO_2, LINHA = "#142138", "#4e6076", "#516477"
BORDA_RAIA, FUNDO_RAIA = "#b8c9d6", "#f3f7fb"
MENTA_FUNDO, MENTA_BORDA, MENTA_TEXTO = "#dff6ee", "#4fb596", "#0d5e4a"
ALERTA_FUNDO, ALERTA_BORDA, ALERTA_TEXTO = "#fbe8df", "#c24f1d", "#9a3a12"


@dataclass
class No:
    id: str
    tipo: str  # inicio, fim, tarefa, servico, gateway
    raia: int
    x: float  # centro
    nome: str
    marcas: list[str] = field(default_factory=list)
    documentacao: str = ""
    rotulo_abaixo: bool = False  # gateway com fluxo saindo pelo topo
    marca_esquerda: bool = False

    @property
    def y(self) -> float:
        return TOPO_POOL + ALTURA_RAIA * self.raia + ALTURA_RAIA / 2

    def limites(self) -> tuple[float, float, float, float]:
        if self.tipo in ("tarefa", "servico"):
            w, h = LARGURA_TAREFA, ALTURA_TAREFA
        elif self.tipo == "gateway":
            w = h = LADO_GATEWAY
        else:
            w = h = RAIO_EVENTO * 2
        return self.x - w / 2, self.y - h / 2, w, h


@dataclass
class Fluxo:
    id: str
    origem: str
    destino: str
    pontos: list[tuple[float, float]]
    nome: str = ""
    posicao_rotulo: tuple[float, float] | None = None
    marca: str = ""


@dataclass
class Modelo:
    arquivo: str
    titulo: str
    subtitulo: str
    processo: str
    documentacao: str
    raias: list[str]
    nos: list[No]
    fluxos: list[Fluxo]
    largura: float
    legenda_titulo: str
    legenda: list[tuple[str, str]]
    estilo_marca: str  # "solucao" ou "dor"


# ------------------------------------------------------------------ AS-IS
def modelo_as_is() -> Modelo:
    y = lambda raia: TOPO_POOL + ALTURA_RAIA * raia + ALTURA_RAIA / 2  # noqa: E731
    nos = [
        No("inicio", "inicio", 0, 120, "Falha fiscal identificada"),
        No("abrir", "tarefa", 0, 290, "Abrir chamado no formulário genérico", ["1"]),
        No("triar", "tarefa", 1, 290, "Registrar e triar sem roteiro", ["2"]),
        No("analisar", "tarefa", 2, 520, "Analisar o chamado"),
        No("g_dados", "gateway", 2, 700, "Dados suficientes?", rotulo_abaixo=True),
        No("complementar", "tarefa", 0, 700, "Complementar dados pedidos", ["3"]),
        No("g_cenario", "gateway", 2, 860, "Cenário tratado no N2?"),
        No("diag_n2", "tarefa", 2, 1040, "Diagnosticar e restaurar o serviço"),
        No("fim_n2", "fim", 2, 1210, "Serviço restaurado"),
        No("diag_n3", "tarefa", 3, 1040, "Diagnosticar e restaurar o serviço"),
        No("fim_n3", "fim", 3, 1210, "Serviço restaurado"),
    ]
    fluxos = [
        Fluxo("f1", "inicio", "abrir", [(138, y(0)), (215, y(0))]),
        Fluxo("f2", "abrir", "triar", [(290, y(0) + 35), (290, y(1) - 35)]),
        Fluxo("f3", "triar", "analisar", [(365, y(1)), (410, y(1)), (410, y(2)), (445, y(2))], "Fila genérica", (372, y(1) + 50)),
        Fluxo("f4", "analisar", "g_dados", [(595, y(2)), (675, y(2))]),
        Fluxo("f5", "g_dados", "complementar", [(700, y(2) - 25), (700, y(0) + 35)], "Não", (708, y(1) + 8)),
        Fluxo("f6", "complementar", "analisar", [(625, y(0)), (520, y(0)), (520, y(2) - 35)]),
        Fluxo("f7", "g_dados", "g_cenario", [(725, y(2)), (835, y(2))], "Sim", (764, y(2) - 10)),
        Fluxo("f8", "g_cenario", "diag_n2", [(885, y(2)), (965, y(2))], "Sim", (908, y(2) - 10)),
        Fluxo("f9", "diag_n2", "fim_n2", [(1115, y(2)), (1192, y(2))]),
        Fluxo("f10", "g_cenario", "diag_n3", [(860, y(2) + 25), (860, y(3)), (965, y(3))], "Não: reatribuir", (868, y(2) + 62), "4"),
        Fluxo("f11", "diag_n3", "fim_n3", [(1115, y(3)), (1192, y(3))]),
    ]
    return Modelo(
        arquivo="01-triagem-incidente-fiscal-as-is",
        titulo="AS-IS: caminho típico de um incidente de devolução fiscal",
        subtitulo="Fabrício Futagawa · Projeto DMAIC · cenário hipotético da linha de base (mai–out/2026)",
        processo="Triagem de incidente fiscal (AS-IS)",
        documentacao="Estudo demonstrativo AS-IS. Cenário hipotético que resume a linha de base do projeto DMAIC.",
        raias=["Solicitante (área fiscal)", "Service desk (N1)", "Sustentação fiscal (N2)", "Especialista ERP (N3)"],
        nos=nos,
        fluxos=fluxos,
        largura=1290,
        legenda_titulo="Pontos de dor confirmados na análise",
        legenda=[
            ("1", "Formulário genérico: chave da NF-e, tipo de operação e mensagem de erro são opcionais."),
            ("2", "Triagem sem roteiro: o N1 não identifica o cenário da devolução."),
            ("3", "O N2 volta ao solicitante para pedir dados. O relógio do SLA continua correndo."),
            ("4", "Sem regra de roteamento, o chamado é reatribuído entre filas."),
        ],
        estilo_marca="dor",
    )


# ------------------------------------------------------------------ TO-BE
def modelo_to_be() -> Modelo:
    y = lambda raia: TOPO_POOL + ALTURA_RAIA * raia + ALTURA_RAIA / 2  # noqa: E731
    nos = [
        No("inicio", "inicio", 0, 120, "Falha fiscal identificada"),
        No("formulario", "tarefa", 0, 290, "Abrir chamado no formulário fiscal", ["S1", "S2"],
           "S1: campos obrigatórios (chave da NF-e de origem, tipo de operação e print do erro). S2: subcategoria da devolução (venda, compra ou recusa)."),
        No("validar", "servico", 1, 290, "Validar campos obrigatórios e chave da NF-e", ["S1"],
           "Validação automática no portal. A chave da NF-e precisa ter 44 dígitos."),
        No("g_completo", "gateway", 1, 470, "Dados mínimos completos?", rotulo_abaixo=True),
        No("registrar", "servico", 1, 640, "Registrar e priorizar pela matriz"),
        No("g_devolucao", "gateway", 1, 820, "Devolução fiscal?", ["S3"],
           "S3: chamados de devolução com dados completos seguem direto para o N2 Fiscal.", marca_esquerda=True),
        No("triar", "tarefa", 2, 1000, "Triar com roteiro e artigo KCS", ["S4"],
           "S4: roteiro de triagem e artigo de conhecimento para o N1."),
        No("g_n1", "gateway", 2, 1180, "Resolve no N1?"),
        No("encerrar", "tarefa", 2, 1360, "Aplicar solução e encerrar"),
        No("fim_n1", "fim", 2, 1530, "Serviço restaurado"),
        No("diagnosticar", "tarefa", 3, 1360, "Diagnosticar e restaurar o serviço"),
        No("registrar_causa", "tarefa", 3, 1560, "Registrar causa e atualizar o KCS"),
        No("fim_n2", "fim", 3, 1730, "Serviço restaurado"),
    ]
    fluxos = [
        Fluxo("f1", "inicio", "formulario", [(138, y(0)), (215, y(0))]),
        Fluxo("f2", "formulario", "validar", [(290, y(0) + 35), (290, y(1) - 35)]),
        Fluxo("f3", "validar", "g_completo", [(365, y(1)), (445, y(1))]),
        Fluxo("f4", "g_completo", "formulario", [(470, y(1) - 25), (470, y(0)), (365, y(0))], "Não: portal aponta o campo", (478, y(0) + 40)),
        Fluxo("f5", "g_completo", "registrar", [(495, y(1)), (565, y(1))], "Sim", (512, y(1) - 10)),
        Fluxo("f6", "registrar", "g_devolucao", [(715, y(1)), (795, y(1))]),
        Fluxo("f7", "g_devolucao", "triar", [(845, y(1)), (1000, y(1)), (1000, y(2) - 35)], "Não", (870, y(1) - 10)),
        Fluxo("f8", "g_devolucao", "diagnosticar", [(820, y(1) + 25), (820, y(3)), (1285, y(3))], "Sim: direto ao N2 Fiscal", (840, y(3) - 10)),
        Fluxo("f9", "triar", "g_n1", [(1075, y(2)), (1155, y(2))]),
        Fluxo("f10", "g_n1", "encerrar", [(1205, y(2)), (1285, y(2))], "Sim", (1222, y(2) - 10)),
        Fluxo("f11", "g_n1", "diagnosticar", [(1180, y(2) + 25), (1180, y(3) - 52), (1360, y(3) - 52), (1360, y(3) - 35)], "Não", (1188, y(2) + 50)),
        Fluxo("f12", "encerrar", "fim_n1", [(1435, y(2)), (1512, y(2))]),
        Fluxo("f13", "diagnosticar", "registrar_causa", [(1435, y(3)), (1485, y(3))]),
        Fluxo("f14", "registrar_causa", "fim_n2", [(1635, y(3)), (1712, y(3))]),
    ]
    return Modelo(
        arquivo="02-triagem-incidente-fiscal-to-be",
        titulo="TO-BE: triagem de incidente fiscal com as soluções do piloto",
        subtitulo="Fabrício Futagawa · Projeto DMAIC · proposta para o piloto (dez/2026 a fev/2027), ainda não implantada",
        processo="Triagem de incidente fiscal (TO-BE)",
        documentacao="Estudo demonstrativo TO-BE. Proposta para o piloto do projeto DMAIC. Não representa processo implantado.",
        raias=["Solicitante (área fiscal)", "Portal ITSM (automático)", "Service desk (N1)", "Sustentação fiscal (N2)"],
        nos=nos,
        fluxos=fluxos,
        largura=1800,
        legenda_titulo="Soluções selecionadas para o piloto",
        legenda=[
            ("S1", "Formulário com campos obrigatórios e validação da chave da NF-e (poka-yoke)."),
            ("S2", "Subcategorias de devolução: venda, compra e recusa de recebimento."),
            ("S3", "Regra de roteamento: devolução completa vai direto ao N2 Fiscal."),
            ("S4", "Roteiro de triagem e artigo de conhecimento (KCS) para o N1."),
        ],
        estilo_marca="solucao",
    )


# ------------------------------------------------------------------ BPMN XML
TAG = {"inicio": "startEvent", "fim": "endEvent", "tarefa": "task", "servico": "serviceTask", "gateway": "exclusiveGateway"}


def gerar_bpmn(m: Modelo) -> str:
    altura_pool = ALTURA_RAIA * len(m.raias)
    entradas: dict[str, list[str]] = {n.id: [] for n in m.nos}
    saidas: dict[str, list[str]] = {n.id: [] for n in m.nos}
    for f in m.fluxos:
        saidas[f.origem].append(f.id)
        entradas[f.destino].append(f.id)

    linhas = [
        "<?xml version='1.0' encoding='utf-8'?>",
        '<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" '
        'xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" '
        'xmlns:di="http://www.omg.org/spec/DD/20100524/DI" id="Definitions_1" '
        'targetNamespace="https://example.org/dmaic-sla-fiscal" exporter="Projeto DMAIC demonstrativo" exporterVersion="1.0">',
        '  <bpmn:collaboration id="Collaboration_1">',
        f'    <bpmn:participant id="Pool_1" name="{escape(m.processo)}" processRef="Process_1" />',
        "  </bpmn:collaboration>",
        f'  <bpmn:process id="Process_1" name="{escape(m.processo)}" isExecutable="false">',
        f"    <bpmn:documentation>{escape(m.documentacao)}</bpmn:documentation>",
        '    <bpmn:laneSet id="LaneSet_1">',
    ]
    for i, raia in enumerate(m.raias):
        linhas.append(f'      <bpmn:lane id="Lane_{i}" name="{escape(raia)}">')
        linhas += [f"        <bpmn:flowNodeRef>{n.id}</bpmn:flowNodeRef>" for n in m.nos if n.raia == i]
        linhas.append("      </bpmn:lane>")
    linhas.append("    </bpmn:laneSet>")
    for n in m.nos:
        linhas.append(f'    <bpmn:{TAG[n.tipo]} id="{n.id}" name="{escape(n.nome)}">')
        if n.documentacao:
            linhas.append(f"      <bpmn:documentation>{escape(n.documentacao)}</bpmn:documentation>")
        linhas += [f"      <bpmn:incoming>{f}</bpmn:incoming>" for f in entradas[n.id]]
        linhas += [f"      <bpmn:outgoing>{f}</bpmn:outgoing>" for f in saidas[n.id]]
        linhas.append(f"    </bpmn:{TAG[n.tipo]}>")
    for f in m.fluxos:
        nome = f' name="{escape(f.nome)}"' if f.nome else ""
        linhas.append(f'    <bpmn:sequenceFlow id="{f.id}"{nome} sourceRef="{f.origem}" targetRef="{f.destino}" />')
    linhas += [
        "  </bpmn:process>",
        '  <bpmndi:BPMNDiagram id="Diagram_1">',
        '    <bpmndi:BPMNPlane id="Plane_1" bpmnElement="Collaboration_1">',
        '      <bpmndi:BPMNShape id="Pool_1_di" bpmnElement="Pool_1" isHorizontal="true">',
        f'        <dc:Bounds x="{X_POOL}" y="{TOPO_POOL}" width="{m.largura - X_POOL}" height="{altura_pool}" />',
        "      </bpmndi:BPMNShape>",
    ]
    for i in range(len(m.raias)):
        linhas += [
            f'      <bpmndi:BPMNShape id="Lane_{i}_di" bpmnElement="Lane_{i}" isHorizontal="true">',
            f'        <dc:Bounds x="{X_POOL + 30}" y="{TOPO_POOL + ALTURA_RAIA * i}" width="{m.largura - X_POOL - 30}" height="{ALTURA_RAIA}" />',
            "      </bpmndi:BPMNShape>",
        ]
    for n in m.nos:
        x, y, w, h = n.limites()
        marcador = ' isMarkerVisible="true"' if n.tipo == "gateway" else ""
        linhas += [
            f'      <bpmndi:BPMNShape id="{n.id}_di" bpmnElement="{n.id}"{marcador}>',
            f'        <dc:Bounds x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" />',
            "      </bpmndi:BPMNShape>",
        ]
    for f in m.fluxos:
        linhas.append(f'      <bpmndi:BPMNEdge id="{f.id}_di" bpmnElement="{f.id}">')
        linhas += [f'        <di:waypoint x="{px:.0f}" y="{py:.0f}" />' for px, py in f.pontos]
        if f.nome and f.posicao_rotulo:
            lx, ly = f.posicao_rotulo
            linhas += ["        <bpmndi:BPMNLabel>", f'          <dc:Bounds x="{lx:.0f}" y="{ly - 14:.0f}" width="{8 * len(f.nome):.0f}" height="18" />', "        </bpmndi:BPMNLabel>"]
        linhas.append("      </bpmndi:BPMNEdge>")
    linhas += ["    </bpmndi:BPMNPlane>", "  </bpmndi:BPMNDiagram>", "</bpmn:definitions>", ""]
    return "\n".join(linhas)


# ------------------------------------------------------------------ SVG
def texto_multilinha(x: float, y: float, linhas: list[str], tamanho: int, peso: str = "normal", cor: str = TINTA, ancora: str = "middle") -> str:
    altura = tamanho * 1.25
    y0 = y - altura * (len(linhas) - 1) / 2
    partes = [f'<text x="{x:.1f}" y="{y0:.1f}" font-size="{tamanho}" font-weight="{peso}" fill="{cor}" text-anchor="{ancora}" dominant-baseline="central">']
    for i, linha in enumerate(linhas):
        dy = 0 if i == 0 else altura
        partes.append(f'<tspan x="{x:.1f}" dy="{dy:.1f}">{escape(linha)}</tspan>')
    partes.append("</text>")
    return "".join(partes)


def marca(x: float, y: float, rotulo: str, estilo: str) -> str:
    fundo, borda, cor = (MENTA_FUNDO, MENTA_BORDA, MENTA_TEXTO) if estilo == "solucao" else (ALERTA_FUNDO, ALERTA_BORDA, ALERTA_TEXTO)
    largura = 14 + 8.5 * len(rotulo)
    return (f'<rect x="{x:.1f}" y="{y - 11:.1f}" width="{largura:.1f}" height="22" rx="11" fill="{fundo}" stroke="{borda}" stroke-width="1.5"/>'
            f'<text x="{x + largura / 2:.1f}" y="{y:.1f}" font-size="12.5" font-weight="700" fill="{cor}" text-anchor="middle" dominant-baseline="central">{escape(rotulo)}</text>')


def gerar_svg(m: Modelo) -> str:
    altura_pool = ALTURA_RAIA * len(m.raias)
    y_legenda = TOPO_POOL + altura_pool + 40
    altura_total = y_legenda + 34 + 30 * len(m.legenda) + 20
    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{m.largura + 30}" height="{altura_total}" viewBox="0 0 {m.largura + 30} {altura_total}" '
        f'role="img" aria-label="{escape(m.titulo)}">',
        f"<title>{escape(m.titulo)}</title>",
        f'<defs><marker id="seta" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto"><path d="M0 0 L10 4 L0 8Z" fill="{LINHA}"/></marker></defs>',
        '<style>text{font-family:Inter,"Segoe UI",Arial,sans-serif}</style>',
        f'<rect width="100%" height="100%" fill="#fff"/>',
        f'<text x="{X_POOL}" y="44" font-size="24" font-weight="700" fill="{TINTA}">{escape(m.titulo)}</text>',
        f'<text x="{X_POOL}" y="76" font-size="15" fill="{TEXTO_2}">{escape(m.subtitulo)}</text>',
    ]
    for i, raia in enumerate(m.raias):
        y0 = TOPO_POOL + ALTURA_RAIA * i
        fundo = FUNDO_RAIA if i % 2 == 0 else "#ffffff"
        s.append(f'<rect x="{X_POOL}" y="{y0}" width="{m.largura - X_POOL}" height="{ALTURA_RAIA}" fill="{fundo}" stroke="{BORDA_RAIA}"/>')
        s.append(f'<rect x="{X_POOL}" y="{y0}" width="{FAIXA_ROTULO}" height="{ALTURA_RAIA}" fill="#e6eef6" stroke="{BORDA_RAIA}"/>')
        linhas = textwrap.wrap(raia, 16)
        cx, cy = X_POOL + FAIXA_ROTULO / 2, y0 + ALTURA_RAIA / 2
        partes = [f'<text transform="translate({cx:.1f} {cy:.1f}) rotate(-90)" font-size="13" font-weight="700" fill="{TINTA}" text-anchor="middle" dominant-baseline="central">']
        for j, linha in enumerate(linhas):
            dy = -7.5 * (len(linhas) - 1) if j == 0 else 15
            partes.append(f'<tspan x="0" dy="{dy:.1f}">{escape(linha)}</tspan>')
        partes.append("</text>")
        s.append("".join(partes))

    for f in m.fluxos:
        pontos = " ".join(f"{x:.1f},{y:.1f}" for x, y in f.pontos)
        s.append(f'<polyline points="{pontos}" fill="none" stroke="{LINHA}" stroke-width="2" stroke-linejoin="round" marker-end="url(#seta)"/>')
    for f in m.fluxos:
        if f.nome and f.posicao_rotulo:
            lx, ly = f.posicao_rotulo
            largura = 6.8 * len(f.nome) + 8
            s.append(f'<rect x="{lx - 4:.1f}" y="{ly - 14:.1f}" width="{largura:.1f}" height="19" fill="#fff" opacity="0.92"/>')
            s.append(f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="13" font-weight="600" fill="{TEXTO_2}">{escape(f.nome)}</text>')
            if f.marca:
                s.append(marca(lx + largura + 2, ly - 4.5, f.marca, m.estilo_marca))

    for n in m.nos:
        x, y, w, h = n.limites()
        if n.tipo in ("tarefa", "servico"):
            s.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" rx="10" fill="#fff" stroke="{LINHA}" stroke-width="2"/>')
            if n.tipo == "servico":
                s.append(texto_multilinha(n.x + 7, n.y, textwrap.wrap(n.nome, 17), 13.5))
            else:
                s.append(texto_multilinha(n.x, n.y, textwrap.wrap(n.nome, 19), 13.5))
            if n.tipo == "servico":  # engrenagem simplificada: tarefa automática
                gx, gy = x + 13, y + 13
                s.append(f'<circle cx="{gx}" cy="{gy}" r="6" fill="none" stroke="{LINHA}" stroke-width="2" stroke-dasharray="2.4 1.6"/>'
                         f'<circle cx="{gx}" cy="{gy}" r="2.2" fill="{LINHA}"/>')
        elif n.tipo == "gateway":
            cx, cy, r = n.x, n.y, LADO_GATEWAY / 2
            s.append(f'<path d="M{cx} {cy - r} L{cx + r} {cy} L{cx} {cy + r} L{cx - r} {cy}Z" fill="#fff" stroke="{LINHA}" stroke-width="2"/>')
            s.append(f'<path d="M{cx - 8} {cy - 8} L{cx + 8} {cy + 8} M{cx + 8} {cy - 8} L{cx - 8} {cy + 8}" stroke="{TINTA}" stroke-width="3" stroke-linecap="round"/>')
            linhas_rotulo = textwrap.wrap(n.nome, 22)
            if n.rotulo_abaixo:
                s.append(texto_multilinha(cx, cy + r + 10 + 8 * len(linhas_rotulo), linhas_rotulo, 12.5, "600"))
            else:
                s.append(texto_multilinha(cx, cy - r - 22, linhas_rotulo, 12.5, "600"))
        else:
            espessura = 2 if n.tipo == "inicio" else 4.5
            s.append(f'<circle cx="{n.x}" cy="{n.y}" r="{RAIO_EVENTO}" fill="#fff" stroke="{LINHA}" stroke-width="{espessura}"/>')
            s.append(texto_multilinha(n.x, n.y + RAIO_EVENTO + 22, textwrap.wrap(n.nome, 14), 12.5, cor=TEXTO_2))
        if n.marcas:
            mx = x + w - 6 if n.tipo != "gateway" else n.x + 16
            my = y - 2 if n.tipo != "gateway" else n.y - 26
            if n.marca_esquerda:
                mx = n.x - 16 - sum(14 + 8.5 * len(r) + 5 for r in n.marcas)
            for rotulo in n.marcas:
                s.append(marca(mx, my, rotulo, m.estilo_marca))
                mx += 14 + 8.5 * len(rotulo) + 5

    s.append(f'<text x="{X_POOL}" y="{y_legenda}" font-size="15" font-weight="700" fill="{TINTA}">{escape(m.legenda_titulo)}</text>')
    for i, (rotulo, descricao) in enumerate(m.legenda):
        ly = y_legenda + 32 + 30 * i
        s.append(marca(X_POOL, ly - 5, rotulo, m.estilo_marca))
        s.append(f'<text x="{X_POOL + 48}" y="{ly}" font-size="14" fill="{TINTA}">{escape(descricao)}</text>')
    s.append("</svg>")
    return "\n".join(s)


def main() -> None:
    PASTA_BPMN.mkdir(exist_ok=True)
    for modelo in (modelo_as_is(), modelo_to_be()):
        (PASTA_BPMN / f"{modelo.arquivo}.bpmn").write_text(gerar_bpmn(modelo), encoding="utf-8")
        (PASTA_BPMN / f"{modelo.arquivo}.svg").write_text(gerar_svg(modelo), encoding="utf-8")
        print("gerado:", modelo.arquivo)


if __name__ == "__main__":
    main()
