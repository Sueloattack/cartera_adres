# modules/db_connector.py (Versión 100% Pandas, 100% Fiable)
import streamlit as st
import pandas as pd
import mysql.connector
from config.db_config import DB_CONFIG

@st.cache_resource
def get_db_connection():
    """Establece y retorna una conexión a la base de datos."""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        print("Conexión a la base de datos creada exitosamente.")
        return connection
    except mysql.connector.Error as err:
        st.error(f"Error conectando a la base de datos: {err}")
        return None

@st.cache_data(ttl=3600)
def load_data():
    """Carga datos usando Pandas, la forma más robusta y tolerante."""
    connection = get_db_connection()
    if not connection:
        return pd.DataFrame()

    try:
        needed_columns = [
            'FACTURA', 'PAQUETE', 'FEC_NOTIFICACION', 'SALDO_290', 'SALDO_310',
            'TOTAL', 'FECHA_RADICACION', 'FECHA_RAD_CONSOLIDADO', 'VALOR_RECLAMADO',
            'VALOR_APROBADO', 'VALOR_GLOSADO', 'ESTADO_RECLAMACION','ETIQUETAS_MOTIVOS','MOTIVOS_NU',
            'MOTIVOS_C1', 'FECHAS_C1', 'MOTIVOS_R2', 'MOTIVOS_C2', 'FECHAS_C2',
            'MOTIVOS_R3', 'MOTIVOS_C3', 'FECHAS_C3'
        ]

        query = f"SELECT {', '.join(f'`{col}`' for col in needed_columns)} FROM cartera_adres"
        
        # Paso 1: Usar Pandas para leer. Es el rey de la tolerancia.
        df = pd.read_sql(query, connection)

        if df.empty:
            st.warning("La consulta no devolvió resultados.")
            return pd.DataFrame()

        # Paso 2: Limpieza y conversión de tipos DENTRO de Pandas
        date_columns = [col for col in needed_columns if 'FEC' in col or 'FECHA' in col]
        for col in date_columns:
            df[col] = pd.to_datetime(df[col], errors='coerce') # 'coerce' convierte errores en NaT (nulo)

        numeric_columns = [
            'SALDO_290', 'SALDO_310', 'TOTAL', 'VALOR_RECLAMADO',
            'VALOR_APROBADO', 'VALOR_GLOSADO'
        ]
        for col in numeric_columns:
            df[col] = pd.to_numeric(df[col], errors='coerce') # 'coerce' convierte errores en NaN (nulo)

        print("Datos cargados y limpiados exitosamente con Pandas.")
        return df

    except Exception as e:
        st.error(f"Error al cargar los datos con Pandas: {e}")
        return pd.DataFrame()