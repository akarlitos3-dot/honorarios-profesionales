import streamlit as st
import urllib.request
import json

st.set_page_config(
    page_title="Honorarios Profesionales",
    page_icon="💼",
    layout="centered",
)

st.markdown("""
<style>
    .block-container { padding-top: 2rem; }
    .metric-card {
        background: #f8f9fa;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.5rem;
    }
    .metric-card.highlight {
        background: #e8f4fd;
        border-left: 4px solid #1a73e8;
    }
    .metric-card.danger {
        background: #fdecea;
        border-left: 4px solid #d93025;
    }
    .card-label { font-size: 0.78rem; color: #555; margin-bottom: 2px; }
    .card-value { font-size: 1.3rem; font-weight: 600; color: #111; }
    .card-sub   { font-size: 0.72rem; color: #888; margin-top: 2px; }
    .section-title {
        font-size: 1rem; font-weight: 600;
        border-bottom: 2px solid #eee;
        padding-bottom: 4px; margin-bottom: 1rem;
        color: #222;
    }
    hr { border: none; border-top: 1px solid #eee; margin: 1rem 0; }
</style>
""", unsafe_allow_html=True)


# ── Helpers ──────────────────────────────────────────────────────
def fmt_bs(n):
    return f"Bs. {n:,.2f}"

def fmt_usd(n):
    return f"$ {n:,.2f}"

def card(label, value, cls="", sub=""):
    sub_html = f'<div class="card-sub">{sub}</div>' if sub else ""
    st.markdown(f"""
    <div class="metric-card {cls}">
        <div class="card-label">{label}</div>
        <div class="card-value">{value}</div>
        {sub_html}
    </div>""", unsafe_allow_html=True)

def calcular(monto_usd, tc, sustraendo):
    base     = monto_usd * tc
    iva      = base * 0.16
    total    = base + iva
    ret_islr = base * 0.03
    ret_iva  = iva
    imp_mun  = base * 0.0125
    neto     = total - ret_islr - ret_iva - sustraendo - imp_mun
    return dict(base=base, iva=iva, total=total,
                ret_islr=ret_islr, ret_iva=ret_iva,
                imp_mun=imp_mun, neto=neto, neto_usd=neto/tc)

def render_bloque(r, extras=None):
    if extras:
        for label, val, sub in extras:
            card(label, val, sub=sub)
        st.markdown("<hr>", unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        card("Base imponible", fmt_bs(r["base"]))
        card("IVA 16%", fmt_bs(r["iva"]))
    with col2:
        card("Total factura", fmt_bs(r["total"]))
    st.markdown("<hr>", unsafe_allow_html=True)
    col3, col4, col5 = st.columns(3)
    with col3:
        card("Ret. ISLR 3%", fmt_bs(r["ret_islr"]), cls="danger")
    with col4:
        card("Ret. IVA 100%", fmt_bs(r["ret_iva"]), cls="danger")
    with col5:
        card("Imp. Municipal 1.25%", fmt_bs(r["imp_mun"]), cls="danger")
    st.markdown("<hr>", unsafe_allow_html=True)
    col6, col7 = st.columns(2)
    with col6:
        card("Neto a recibir (Bs)", fmt_bs(r["neto"]), cls="highlight")
    with col7:
        card("Neto a recibir ($)", fmt_usd(r["neto_usd"]), cls="highlight")


# ── Obtener tasa BCV ─────────────────────────────────────────────
def obtener_tasa_bcv():
    try:
        url = "https://ve.dolarapi.com/v1/dolares/oficial"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6) as r:
            data = json.loads(r.read().decode())
        return float(data["promedio"]), data.get("fechaActualizacion", "")[:10]
    except Exception:
        return None, None


# ── Inicializar estado ────────────────────────────────────────────
if "tc" not in st.session_state:
    st.session_state.tc = None
if "tc_fecha" not in st.session_state:
    st.session_state.tc_fecha = ""


# ── UI ────────────────────────────────────────────────────────────
st.title("💼 Honorarios Profesionales")
st.caption("Cálculo de ISLR, Mes Completo y Días Hábiles")

# Tasa BCV
with st.container(border=True):
    col_a, col_b = st.columns([3, 1])
    with col_a:
        if st.session_state.tc:
            st.metric(
                "Tasa BCV (Bs/$)",
                f"{st.session_state.tc:,.4f}",
                delta=f"Actualizado: {st.session_state.tc_fecha}" if st.session_state.tc_fecha else None,
                delta_color="off",
            )
        else:
            st.info("Presiona **Actualizar tasa BCV** o introdúcela manualmente.")
    with col_b:
        st.write("")
        st.write("")
        if st.button("🔄 Actualizar tasa BCV", use_container_width=True):
            with st.spinner("Consultando BCV..."):
                tc, fecha = obtener_tasa_bcv()
            if tc:
                st.session_state.tc = tc
                st.session_state.tc_fecha = fecha
                st.success(f"Tasa obtenida: {tc:,.4f} Bs/$")
                st.rerun()
            else:
                st.error("No se pudo obtener la tasa. Introdúcela manualmente.")

    tc_manual = st.number_input(
        "Tasa BCV manual (Bs/$)",
        min_value=0.0, step=0.01, format="%.4f",
        value=float(st.session_state.tc) if st.session_state.tc else 0.0,
        help="Si el botón falla, escribe la tasa aquí.",
    )
    if tc_manual > 0:
        st.session_state.tc = tc_manual

st.divider()

# Entradas principales
col1, col2, col3 = st.columns(3)
with col1:
    monto = st.number_input("Monto en divisas ($)", min_value=0.0, step=0.01, format="%.2f")
with col2:
    dias = st.number_input("Días trabajados", min_value=1, max_value=31, step=1, value=15)
with col3:
    sustraendo = st.number_input("Sustraendo ISLR (Bs)", min_value=0.0, value=107.50, step=0.01, format="%.2f")

st.divider()

# Resultados
tc = st.session_state.tc
if not tc or tc <= 0:
    st.warning("Obtén o introduce la tasa BCV para calcular.")
elif monto <= 0:
    st.warning("Introduce un monto en divisas mayor a cero.")
else:
    tab1, tab2, tab3 = st.tabs(["📋 ISLR", "📅 Mes completo", "🗓️ Días hábiles"])

    with tab1:
        st.markdown('<div class="section-title">ISLR — Honorarios Profesionales</div>', unsafe_allow_html=True)
        ri = calcular(monto, tc, sustraendo)
        render_bloque(ri)

    with tab2:
        st.markdown('<div class="section-title">Mes Completo</div>', unsafe_allow_html=True)
        ri_base = calcular(monto, tc, sustraendo)
        F7  = ri_base["neto"] / tc
        H9  = 1 - (F7 / monto)
        H10 = monto * (1 + H9)
        rm  = calcular(H10, tc, sustraendo)
        render_bloque(rm, extras=[
            ("Monto ajustado mes completo ($)", fmt_usd(H10),
             f"${monto:,.2f} × (1 + {H9*100:.2f}%)")
        ])

    with tab3:
        st.markdown(f'<div class="section-title">Días Hábiles — {dias} días</div>', unsafe_allow_html=True)
        sal_diario  = monto / 30
        monto_habil = sal_diario * dias
        rd = calcular(monto_habil, tc, sustraendo)
        render_bloque(rd, extras=[
            ("Salario diario ($)", fmt_usd(sal_diario), ""),
            (f"Monto {dias} días ($)", fmt_usd(monto_habil),
             f"{dias} días × ${sal_diario:,.2f}"),
        ])

st.divider()
st.caption("Tasas: ISLR 3% · IVA 16% · Ret. IVA 100% · Imp. Municipal 1.25%")