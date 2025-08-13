# app.py (Versión Final con Mejoras de Estilo y Centrado)
import streamlit as st
import pandas as pd
from modules.db_connector import load_data
from modules.utils import format_cop
import math
from datetime import date, timedelta

# --- 1. CONFIGURACIÓN ---
st.set_page_config(page_title="Dashboard Cartera ADRES", page_icon="🏥", layout="wide")

# --- 2. CARGA DE DATOS ---
df_original = load_data()
if df_original.empty:
    st.error("No se pudieron cargar los datos. Revisa la conexión y la tabla 'cartera_adres'.")
    st.stop()
    
if 'page_number' not in st.session_state:
    st.session_state.page_number = 1

# --- 3. SIDEBAR DE FILTROS ---
# --- [MODIFICADO] Usamos Markdown para centrar los títulos ---
st.sidebar.markdown("<h2 style='text-align: center;'>Filtros Dinámicos</h2>", unsafe_allow_html=True)

# --- Sección de Búsqueda ---
factura_busqueda = st.sidebar.text_input("Buscar por Nº de Factura:")

# --- Filtro de Fechas ---
st.sidebar.markdown("<h3 style='text-align: center;'>Rango de Fecha de Radicación</h3>", unsafe_allow_html=True)
min_date_available = df_original['FECHA_RAD_CONSOLIDADO'].min()
max_date_available = df_original['FECHA_RAD_CONSOLIDADO'].max()

if pd.notna(min_date_available) and pd.notna(max_date_available):
    col1, col2 = st.sidebar.columns(2)
    start_date_input = col1.date_input("Desde:", value=min_date_available, min_value=min_date_available, max_value=max_date_available, key="start_date")
    end_date_input = col2.date_input("Hasta:", value=max_date_available, min_value=min_date_available, max_value=max_date_available, key="end_date")
    
    if start_date_input > end_date_input:
        st.sidebar.error("La fecha 'Desde' no puede ser posterior a la fecha 'Hasta'.")
        start_date, end_date = min_date_available, max_date_available
    else:
        start_date, end_date = start_date_input, end_date_input
else:
    st.sidebar.warning("No hay fechas de radicación disponibles para filtrar.")
    start_date, end_date = None, None

# --- Sección de Categorías ---
st.sidebar.markdown("<h3 style='text-align: center;'>Filtros de Categoría</h3>", unsafe_allow_html=True)
estados_disponibles = sorted(df_original['ESTADO_RECLAMACION'].dropna().unique())
estados_seleccionados = st.sidebar.multiselect("Estado de Reclamación:", options=estados_disponibles, placeholder="Choose options")
incluir_sin_paquete = st.sidebar.checkbox("Incluir Facturas Sin Paquete", value=False)
paquetes_disponibles = sorted(df_original['PAQUETE'].dropna().unique())
paquetes_seleccionados = st.sidebar.multiselect("Paquete:", options=paquetes_disponibles, placeholder="Choose options")

# --- Sección de Manejo de Duplicados ---
st.sidebar.markdown("<h3 style='text-align: center;'>Manejo de Duplicados</h3>", unsafe_allow_html=True)
modo_duplicados = st.sidebar.radio(
    "Visibilidad de facturas repetidas:",
    options=['Ver todos los registros', 'Resaltar duplicados', 'Mantener solo la más reciente'],
    index=0, key="modo_duplicados_key"
)


# --- 4. LÓGICA DE FILTRADO ---
# ... (La lógica de filtrado no cambia) ...
df_filtrado_base = df_original.copy()
if factura_busqueda:
    df_filtrado_base = df_filtrado_base[df_filtrado_base['FACTURA'].astype('string').str.contains(factura_busqueda, case=False, na=False)]
if start_date and end_date:
    df_filtrado_base = df_filtrado_base[df_filtrado_base['FECHA_RAD_CONSOLIDADO'].dt.date.between(start_date, end_date)]
if estados_seleccionados:
    df_filtrado_base = df_filtrado_base[df_filtrado_base['ESTADO_RECLAMACION'].isin(estados_seleccionados)]
if paquetes_seleccionados or incluir_sin_paquete:
    filtro_paquete = pd.Series([False] * len(df_filtrado_base), index=df_filtrado_base.index, dtype='boolean')
    if paquetes_seleccionados:
        filtro_paquete |= df_filtrado_base['PAQUETE'].isin(paquetes_seleccionados)
    if incluir_sin_paquete:
        filtro_paquete |= df_filtrado_base['PAQUETE'].isna()
    df_filtrado_base = df_filtrado_base[filtro_paquete]
df_filtrado_final = df_filtrado_base.copy()
if modo_duplicados == 'Mantener solo la más reciente':
    df_filtrado_final = df_filtrado_final.sort_values(by='FECHA_RAD_CONSOLIDADO', ascending=False, na_position='last').drop_duplicates(subset='FACTURA', keep='first')


# --- 5. VISUALIZACIÓN DE KPIS ---
# --- [MODIFICADO] Usamos Markdown para centrar el título ---
st.markdown("<h1 style='text-align: center;'>KPIs Principales</h1>", unsafe_allow_html=True)
df_kpis = df_filtrado_final
total_filas_mostradas = len(df_kpis)
total_facturas_mostradas = df_kpis['FACTURA'].nunique()
num_paquetes_unicos = df_kpis['PAQUETE'].nunique()
facturas_sin_paquete = df_kpis['PAQUETE'].isna().sum()

kpi_cols1 = st.columns(4)
kpi_cols1[0].metric("Total Facturas (Únicas)", f"{total_facturas_mostradas:,}")
kpi_cols1[1].metric("Total Filas Mostradas", f"{total_filas_mostradas:,}")
kpi_cols1[2].metric("Paquetes Únicos", f"{num_paquetes_unicos:,}")
kpi_cols1[3].metric("Facturas sin Paquete", f"{facturas_sin_paquete:,}")

st.subheader("Totales de Cartera (Según Filtros)")
kpi_cols2 = st.columns(4)
total_saldo_290 = df_kpis['SALDO_290'].sum()
total_saldo_310 = df_kpis['SALDO_310'].sum()
total_facturado = df_kpis['TOTAL'].sum()
total_validacion = total_saldo_290 + total_saldo_310
kpi_cols2[0].metric("💰 Cartera Limpia (290)", format_cop(total_saldo_290))
kpi_cols2[1].metric("💰 Valor Glosado (310)", format_cop(total_saldo_310))
kpi_cols2[2].metric("💰 Total Facturado", format_cop(total_facturado))
if pd.isna(total_facturado) or pd.isna(total_validacion) or total_facturado != total_validacion:
    kpi_cols2[3].metric("❌ Suma vs Total", format_cop(total_validacion), delta=f"Diferencia: {format_cop(total_facturado - total_validacion)}", delta_color="inverse")
else:
    kpi_cols2[3].metric("✔️ Suma vs Total", format_cop(total_validacion), delta="Coincide", delta_color="normal")


# --- 6. TABLA DE DATOS DETALLADA ---
st.header("Detalle Completo de Facturas")
columnas_visibles = st.multiselect(
    "Selecciona las columnas a mostrar:",
    options=df_original.columns.tolist(),
    default=['FACTURA', 'PAQUETE', 'ESTADO_RECLAMACION', 'FECHA_RAD_CONSOLIDADO', 'SALDO_290', 'SALDO_310', 'TOTAL']
)
rows_per_page = 1000
start_idx = (st.session_state.page_number - 1) * rows_per_page
df_paginado = df_filtrado_final.iloc[start_idx : start_idx + rows_per_page]

def highlight_duplicates_styler(df_to_style):
    is_duplicate = df_to_style.duplicated(subset='FACTURA', keep=False)
    style_df = pd.DataFrame('', index=df_to_style.index, columns=df_to_style.columns)
    style_df.loc[is_duplicate, :] = 'background-color: #555577; color: #ffffff;'
    return style_df

def apply_table_styles(df):
    # Confirmado: esta función ya centra el contenido. La incluimos de nuevo para asegurar.
    date_cols = [col for col in df.columns if pd.api.types.is_datetime64_any_dtype(df[col]) or 'pyarrow' in str(df[col].dtype)]
    currency_cols = ['SALDO_290', 'SALDO_310', 'TOTAL', 'VALOR_RECLAMADO', 'VALOR_APROBADO', 'VALOR_GLOSADO']
    currency_cols_exist = [c for c in currency_cols if c in df.columns]
    
    styler = df.style.set_properties(**{'text-align': 'center'}) # <-- AQUÍ SE CENTRA TODO
    format_dict = {
        **{col: lambda val: format_cop(val) if pd.notna(val) else 'None' for col in currency_cols_exist},
        **{col: lambda date: pd.to_datetime(date).strftime('%d/%m/%Y') if pd.notna(date) else 'None' for col in date_cols}
    }
    styler = styler.format(format_dict)
    if modo_duplicados == 'Resaltar duplicados':
        styler = styler.apply(lambda x: highlight_duplicates_styler(x), axis=None)
    return styler

if not df_paginado.empty:
    styled_df = apply_table_styles(df_paginado[columnas_visibles])
    st.dataframe(styled_df, use_container_width=True, hide_index=True)
else:
    st.info("No hay datos que coincidan con los filtros seleccionados.")

# --- CONTROL DE PAGINACIÓN ---
# ... (La lógica de paginación no cambia) ...
total_filas = len(df_filtrado_final)
total_pages = max(1, math.ceil(total_filas / rows_per_page))
if st.session_state.page_number > total_pages: st.session_state.page_number = 1
start_idx_display = min(start_idx + 1, total_filas)
end_idx_display = min(start_idx + rows_per_page, total_filas)
st.caption(f"Mostrando filas {start_idx_display} a {end_idx_display} de {total_filas} resultados.")
def first_page(): st.session_state.page_number = 1
def prev_page(): st.session_state.page_number = max(1, st.session_state.page_number - 1)
def next_page(): st.session_state.page_number = min(total_pages, st.session_state.page_number + 1)
def last_page(): st.session_state.page_number = total_pages
p_cols = st.columns([0.15, 0.15, 0.4, 0.15, 0.15])
p_cols[0].button("⏮️ Primera", on_click=first_page, use_container_width=True)
p_cols[1].button("⬅️ Anterior", on_click=prev_page, use_container_width=True)
p_cols[2].markdown(f"<p style='text-align: center; font-weight: bold;'>Página {st.session_state.page_number} de {total_pages}</p>", unsafe_allow_html=True)
p_cols[3].button("Siguiente ➡️", on_click=next_page, use_container_width=True)
p_cols[4].button("Última ⏭️", on_click=last_page, use_container_width=True)


# --- 7. TABLA RESUMEN ---
st.header("Tabla Resumen (Agregado)")
summary_data = {
    'Concepto': ['Total Cartera Limpia (290)', 'Total Valor Glosado (310)', 'Total Facturado (TOTAL)', 'Total Conteo de Filas', 'Total Facturas Únicas'],
    'Valor': [format_cop(total_saldo_290), format_cop(total_saldo_310), format_cop(total_facturado), f"{total_filas_mostradas:,}", f"{total_facturas_mostradas:,}"]
}
st.table(pd.DataFrame(summary_data).set_index('Concepto'))