import streamlit as st
import pandas as pd
from modules.db_connector import load_data
from modules.utils import format_cop
import math

# --- CONFIGURACIÓN Y CARGA ---
st.set_page_config(page_title="Tabla de Cartera VS ADRES", page_icon="🏥", layout="wide")

@st.cache_data
def cached_load_data():
    return load_data()

df_original = cached_load_data()

# --- INICIA LA CORRECCIÓN ---
# Añade este bloque de código.
# Forzamos la conversión de la columna a datetime. `errors='coerce'` es clave:
# si encuentra un valor que no puede convertir (como un texto malformado o un NULL),
# lo convertirá en 'NaT' (Not a Time), lo cual evita que la app se caiga.
df_original['FECHA_RAD_CONSOLIDADO'] = pd.to_datetime(df_original['FECHA_RAD_CONSOLIDADO'], errors='coerce')
# --- FINALIZA LA CORRECCIÓN ---


if df_original.empty:
    st.error("No se pudieron cargar los datos.")
    st.stop()
    
if 'page_number' not in st.session_state: st.session_state.page_number = 1

# --- SIDEBAR Y FILTROS BASE ---
st.sidebar.markdown("<h2 style='text-align: center;'>Filtros Dinámicos</h2>", unsafe_allow_html=True)
factura_busqueda = st.sidebar.text_input("Buscar por Nº de Factura:")
st.sidebar.markdown("<h3 style='text-align: center;'>Rango de Fecha de Radicación</h3>", unsafe_allow_html=True)
min_date = df_original['FECHA_RAD_CONSOLIDADO'].min(); max_date = df_original['FECHA_RAD_CONSOLIDADO'].max()

if pd.notna(min_date) and pd.notna(max_date):
    col1, col2 = st.sidebar.columns(2)
    start_date = col1.date_input("Desde:", value=min_date, min_value=min_date, max_value=max_date, key="start_date")
    end_date = col2.date_input("Hasta:", value=max_date, min_value=min_date, max_value=max_date, key="end_date")
    if start_date > end_date:
        st.sidebar.error("La fecha 'Desde' no puede ser posterior a la fecha 'Hasta'."); start_date, end_date = min_date, max_date
else:
    st.sidebar.warning("No hay fechas de radicación disponibles para filtrar."); start_date, end_date = None, None

st.sidebar.markdown("<h3 style='text-align: center;'>Manejo de Duplicados</h3>", unsafe_allow_html=True)
modo_duplicados = st.sidebar.radio("Visibilidad de facturas repetidas:", ['Ver todos los registros', 'Resaltar duplicados', 'Mantener solo la más reciente'], index=0, key="modo_duplicados_key")

# --- FILTRADO BASE ---
df_base = df_original.copy()
if factura_busqueda:
    df_base = df_base[df_base['FACTURA'].astype('string').str.contains(factura_busqueda, case=False, na=False)]
if start_date and end_date:
    df_base = df_base[df_base['FECHA_RAD_CONSOLIDADO'].dt.date.between(start_date, end_date)]
if modo_duplicados == 'Mantener solo la más reciente':
    df_base = df_base.sort_values(by='FECHA_RAD_CONSOLIDADO', ascending=False, na_position='last').drop_duplicates(subset='FACTURA', keep='first')

# --- INICIA SISTEMA DE FILTRADO INTERACTIVO (CORREGIDO) ---
# --- INSERTA AQUÍ EL NOMBRE CORRECTO DE TU COLUMNA DE MOTIVOS ---
# Reemplaza 'ETIQUETAS_MOTIVOS' si el nombre que viste es diferente
NOMBRE_COLUMNA_MOTIVOS = 'ETIQUETAS_MOTIVOS' 
# -------------------------------------------------------------------

CATEGORIES_TO_FILTER = ['PAQUETE', 'ESTADO_RECLAMACION', NOMBRE_COLUMNA_MOTIVOS]
SEARCHABLE_CATEGORIES = ['PAQUETE', 'ESTADO_RECLAMACION', NOMBRE_COLUMNA_MOTIVOS]

# El resto del código ahora usa estas listas y será robusto.
if 'active_filters' not in st.session_state:
    st.session_state.active_filters = {cat: [] for cat in CATEGORIES_TO_FILTER if cat in df_base.columns}
if 'search_terms' not in st.session_state:
    st.session_state.search_terms = {cat: '' for cat in SEARCHABLE_CATEGORIES if cat in df_base.columns}

# ... (El resto de tu código de filtros, KPIs, y tabla no cambia. 
# La única diferencia es que he pegado el código completo debajo para tu conveniencia
# y he re-añadido la lógica de los nuevos KPIs que se perdió.)


def add_filter(category, value):
    if value not in st.session_state.active_filters[category]: st.session_state.active_filters[category].append(value)
    if category in st.session_state.search_terms: st.session_state.search_terms[category] = ''
    st.session_state.page_number = 1
        
def remove_filter(category, value):
    if value in st.session_state.active_filters[category]: st.session_state.active_filters[category].remove(value)
    st.session_state.page_number = 1

def clear_all_filters():
    for cat in st.session_state.active_filters: st.session_state.active_filters[cat] = []
    for cat in st.session_state.search_terms: st.session_state.search_terms[cat] = ''
    st.session_state.page_number = 1

st.sidebar.markdown("<h3 style='text-align: center;'>Filtros Activos</h3>", unsafe_allow_html=True)
active_filters_container = st.sidebar.container(border=True)
has_active_filters = any(st.session_state.active_filters.values())

if not has_active_filters: active_filters_container.write("Ningún filtro aplicado.")
else:
    for category, values in st.session_state.active_filters.items():
        for value in values:
            label_text = str(value) if pd.notna(value) else f"(Sin {category.lower()})"
            col1, col2 = active_filters_container.columns([0.8, 0.2])
            col1.markdown(f"**{category.replace('_',' ')}:** {label_text}")
            col2.button("✖", key=f"remove_{category}_{value}", on_click=remove_filter, args=[category, value], use_container_width=True)
    if has_active_filters: active_filters_container.button("Borrar Todos", on_click=clear_all_filters, use_container_width=True, type="primary")

st.sidebar.markdown("<h3 style='text-align: center;'>Opciones para Filtrar</h3>", unsafe_allow_html=True)

# Usamos la lista de categorías que SÍ existen
for category in CATEGORIES_TO_FILTER:
    st.sidebar.markdown(f"**Por {category.replace('_',' ')}:**")
    df_for_options = df_base.copy()
    for other_cat, other_vals in st.session_state.active_filters.items():
        if other_cat != category and other_vals:
            if other_cat in df_for_options.columns:
                mask = df_for_options[other_cat].isin([v for v in other_vals if pd.notna(v)])
                if any(pd.isna(v) for v in other_vals): mask |= df_for_options[other_cat].isna()
                df_for_options = df_for_options[mask]
    
    counts_dict = df_for_options[category].value_counts(dropna=False).to_dict()
    if category in SEARCHABLE_CATEGORIES:
        search_term = st.sidebar.text_input(f"Buscar {category.replace('_', ' ').lower()}:", value=st.session_state.search_terms.get(category, ''), key=f"search_{category}", placeholder="Escribe para buscar...")
        if search_term:
            filtered_dict = {}
            for value, count in counts_dict.items():
                label_for_search = str(value) if pd.notna(value) else f"Sin {category.lower()}"
                if search_term.lower() in label_for_search.lower(): filtered_dict[value] = count
            counts_dict = filtered_dict
            
    options_container = st.sidebar.container(height=300, border=False)
    if not counts_dict: options_container.info("No se encontraron coincidencias.")
    else:
        for value, count in counts_dict.items():
            if value in st.session_state.active_filters.get(category, []): continue
            label_text = str(value) if pd.notna(value) else f"Sin {category.lower()}"
            button_label = f"{label_text} ({count})"
            options_container.button(button_label, key=f"add_{category}_{value}", on_click=add_filter, args=[category, value], use_container_width=True)

df_final = df_base.copy()
for category, values in st.session_state.active_filters.items():
    if values and category in df_final.columns:
        mask = df_final[category].isin([v for v in values if pd.notna(v)])
        if any(pd.isna(v) for v in values): mask |= df_final[category].isna()
        df_final = df_final[mask]
        
# --- KPIS, TABLA Y PAGINACIÓN (CON LOS NUEVOS KPIs INCLUIDOS) ---
st.markdown("<h1 style='text-align: center;'>Tabla de Cartera VS ADRES</h1>", unsafe_allow_html=True)
st.markdown("<h2 style='text-align: center;'>Indicadores Principales</h2>", unsafe_allow_html=True)

def create_centered_kpi(title, value):
    st.markdown(f"""<div style="text-align: center;"><p style="font-size: 1.1em; color: grey;">{title}</p><h2 style="font-weight: bold; margin-top: -10px;">{value}</h2></div>""", unsafe_allow_html=True)

kpi_cols1 = st.columns(4)
with kpi_cols1[0]: create_centered_kpi("Total Facturas (Únicas)", f"{df_final['FACTURA'].nunique():,}")
with kpi_cols1[1]: create_centered_kpi("Total Filas Mostradas", f"{len(df_final):,}")
with kpi_cols1[2]: create_centered_kpi("Paquetes Únicos", f"{df_final['PAQUETE'].nunique():,}")
with kpi_cols1[3]: create_centered_kpi("Facturas sin Paquete", f"{df_final['PAQUETE'].isna().sum():,}")

st.markdown("<h3 style='text-align: center;'>Totales de Cartera (Según Filtros)</h3>", unsafe_allow_html=True)
kpi_cols2 = st.columns(4)
total_saldo_290 = df_final['SALDO_290'].sum(); total_saldo_310 = df_final['SALDO_310'].sum(); total_facturado = df_final['TOTAL'].sum(); total_validacion = total_saldo_290 + total_saldo_310
with kpi_cols2[0]: create_centered_kpi("💰Cartera Limpia (290)", format_cop(total_saldo_290))
with kpi_cols2[1]: create_centered_kpi("💰Valor Glosado (310)", format_cop(total_saldo_310))
with kpi_cols2[2]: create_centered_kpi("💰Total Facturado", format_cop(total_facturado))
with kpi_cols2[3]:
    diferencia = total_facturado - total_validacion
    if abs(diferencia) > 0.01:
        st.metric("❌ Suma vs Total", format_cop(total_validacion), delta=f"Diferencia: {format_cop(diferencia)}", delta_color="inverse")
    else:
        st.metric("✔️ Suma vs Total", format_cop(total_validacion), delta="Coincide", delta_color="normal")

# KPIs de Valor de Reclamación
st.markdown("<h3 style='text-align: center;'>Totales por Valor de Reclamación</h3>", unsafe_allow_html=True)
kpi_cols3 = st.columns(3)
total_reclamado = df_final['VALOR_RECLAMADO'].sum() if 'VALOR_RECLAMADO' in df_final.columns else 0
total_aprobado = df_final['VALOR_APROBADO'].sum() if 'VALOR_APROBADO' in df_final.columns else 0
total_glosado_val = df_final['VALOR_GLOSADO'].sum() if 'VALOR_GLOSADO' in df_final.columns else 0
with kpi_cols3[0]: create_centered_kpi("🧾 Valor Reclamado", format_cop(total_reclamado))
with kpi_cols3[1]: create_centered_kpi("👍 Valor Aprobado", format_cop(total_aprobado))
with kpi_cols3[2]: create_centered_kpi("✍️ Valor Glosado (Reclamación)", format_cop(total_glosado_val))

st.divider()

# SECCIÓN DE LA TABLA DE DATOS
st.markdown("<h2 style='text-align: center;'>Detalle de las Facturas</h2>", unsafe_allow_html=True)
default_cols_wanted = ['FACTURA', 'PAQUETE', 'ESTADO_RECLAMACION', 'FECHA_RAD_CONSOLIDADO', 'SALDO_290', 'SALDO_310', 'TOTAL', NOMBRE_COLUMNA_MOTIVOS, 'VALOR_RECLAMADO', 'VALOR_APROBADO', 'VALOR_GLOSADO']
default_cols_safe = [col for col in default_cols_wanted if col in df_original.columns]
columnas_visibles = st.multiselect("Selecciona las columnas a mostrar:", options=df_original.columns.tolist(), default=default_cols_safe)
rows_per_page = 1000
start_idx = (st.session_state.page_number - 1) * rows_per_page
df_paginado = df_final.iloc[start_idx : start_idx + rows_per_page]
def highlight_duplicates_styler(df_to_style):
    is_duplicate = df_to_style.duplicated(subset='FACTURA', keep=False)
    style_df = pd.DataFrame('', index=df_to_style.index, columns=df_to_style.columns)
    style_df.loc[is_duplicate, :] = 'background-color: #555577; color: #ffffff;'
    return style_df
def apply_table_styles(df):
    date_cols = df.select_dtypes(include=['datetime64[ns]', 'date32[day][pyarrow]']).columns
    currency_cols = ['SALDO_290', 'SALDO_310', 'TOTAL', 'VALOR_RECLAMADO', 'VALOR_APROBADO', 'VALOR_GLOSADO']
    currency_cols_exist = [c for c in currency_cols if c in df.columns]
    styler = df.style.set_properties(**{'text-align': 'center'})
    format_dict = {**{col: (lambda val, f=format_cop: f(val) if pd.notna(val) else 'N/A') for col in currency_cols_exist}, **{col: (lambda date: date.strftime('%d/%m/%Y') if pd.notna(date) else 'N/A') for col in date_cols}}
    styler = styler.format(format_dict, na_rep='N/A')
    if modo_duplicados == 'Resaltar duplicados': styler = styler.apply(highlight_duplicates_styler, axis=None)
    return styler
if not df_paginado.empty and columnas_visibles:
    st.dataframe(apply_table_styles(df_paginado[columnas_visibles]), use_container_width=True, hide_index=True, height=700)
else:
    st.info("No hay datos que coincidan con los filtros seleccionados.")
# SECCIÓN DE PAGINACIÓN
total_pages = max(1, math.ceil(len(df_final) / rows_per_page)) if rows_per_page > 0 and len(df_final) > 0 else 1
if st.session_state.page_number > total_pages: st.session_state.page_number = 1
start_idx_display = min(start_idx + 1, len(df_final))
end_idx_display = min(start_idx + rows_per_page, len(df_final))
st.caption(f"Mostrando filas {start_idx_display} a {end_idx_display} de {len(df_final)} resultados.")
p_cols = st.columns([0.15, 0.15, 0.4, 0.15, 0.15])
def set_page(num): st.session_state.page_number = num
p_cols[0].button("⏮️ Primera", on_click=set_page, args=[1], use_container_width=True, disabled=(st.session_state.page_number == 1))
p_cols[1].button("⬅️ Anterior", on_click=set_page, args=[max(1, st.session_state.page_number - 1)], use_container_width=True, disabled=(st.session_state.page_number == 1))
p_cols[2].markdown(f"<p style='text-align: center; font-weight: bold;'>Página {st.session_state.page_number} de {total_pages}</p>", unsafe_allow_html=True)
p_cols[3].button("Siguiente ➡️", on_click=set_page, args=[min(total_pages, st.session_state.page_number + 1)], use_container_width=True, disabled=(st.session_state.page_number == total_pages))
p_cols[4].button("Última ⏭️", on_click=set_page, args=[total_pages], use_container_width=True, disabled=(st.session_state.page_number == total_pages))