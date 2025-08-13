# modules/db_connector.py

import streamlit as st
import mysql.connector # Se usa la nueva librería
import pandas as pd
import sys

# La anotación @st.cache_resource asegura que la conexión solo se abra una vez
# y se mantenga viva, lo cual es muy eficiente.
@st.cache_resource
def get_db_connection():
    """Establece y devuelve una conexión a la base de datos MySQL en la nube."""
    try:
        conn = mysql.connector.connect(
            # Streamlit lee estos valores desde los Secrets que configuraremos
            host=st.secrets["db_credentials"]["host"],
            user=st.secrets["db_credentials"]["user"],
            password=st.secrets["db_credentials"]["password"],
            database=st.secrets["db_credentials"]["database"]
            # El puerto para MySQL es usualmente 3306. Si tu proveedor usa uno
            # diferente, añade aquí la línea: port=st.secrets["db_credentials"]["port"]
        )
        return conn
    except mysql.connector.Error as err:
        st.error(f"Error de conexión con la base de datos: {err}")
        # Detiene la ejecución si no se puede conectar a la BD, es lo mejor.
        st.stop()
    except Exception as e:
        st.error(f"Ha ocurrido un error inesperado al conectar: {e}")
        st.stop()


def load_data():
    """Carga los datos desde la base de datos MySQL en la nube."""
    try:
        conn = get_db_connection()
        # Ajusta el nombre de tu tabla aquí si es diferente
        query = "SELECT * FROM cartera_adres;" 
        df = pd.read_sql(query, conn)
        return df
    except Exception as e:
        st.error(f"Error al cargar los datos desde la tabla: {e}")
        return pd.DataFrame() # Devuelve un DataFrame vacío para prevenir otros errores