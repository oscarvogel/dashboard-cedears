import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import ta
import time
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from io import BytesIO
import base64
from datetime import datetime

# Configuración básica
st.set_page_config(
    page_title="Dashboard de CEDEARs y Acciones", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado para diseño moderno
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 10px;
        margin-bottom: 2rem;
        text-align: center;
        color: white;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    
    .metric-card {
        background: white;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        border-left: 4px solid #667eea;
    }
    
    .search-container {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        margin-bottom: 1rem;
        border: 1px solid #e9ecef;
    }
    
    .alert-success {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
        padding: 0.75rem;
        border-radius: 0.375rem;
        margin: 0.5rem 0;
    }
    
    .alert-warning {
        background-color: #fff3cd;
        border: 1px solid #ffeaa7;
        color: #856404;
        padding: 0.75rem;
        border-radius: 0.375rem;
        margin: 0.5rem 0;
    }
    
    .stSelectbox > div > div {
        background-color: white;
        border: 2px solid #e9ecef;
        border-radius: 8px;
    }
    
    .sidebar .sidebar-content {
        background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
    }
</style>
""", unsafe_allow_html=True)

# Header moderno
st.markdown("""
<div class="main-header">
    <h1>� Dashboard Interactivo de CEDEARs y Acciones</h1>
    <p>Análisis técnico avanzado con diseño moderno y búsqueda inteligente</p>
</div>
""", unsafe_allow_html=True)

# Base de datos de compañías populares
COMPANY_DATABASE = {
    # CEDEARs populares
    "Apple Inc.": "AAPL",
    "Microsoft Corporation": "MSFT", 
    "Amazon.com Inc.": "AMZN",
    "Alphabet Inc.": "GOOGL",
    "Tesla Inc.": "TSLA",
    "Meta Platforms Inc.": "META",
    "NVIDIA Corporation": "NVDA",
    "Netflix Inc.": "NFLX",
    "Adobe Inc.": "ADBE",
    "PayPal Holdings Inc.": "PYPL",
    "Visa Inc.": "V",
    "Mastercard Inc.": "MA",
    "JPMorgan Chase & Co.": "JPM",
    "Johnson & Johnson": "JNJ",
    "Procter & Gamble Co.": "PG",
    "Coca-Cola Company": "KO",
    "PepsiCo Inc.": "PEP",
    "Intel Corporation": "INTC",
    "Advanced Micro Devices": "AMD",
    "Walmart Inc.": "WMT",
    "Home Depot Inc.": "HD",
    "Bank of America Corp": "BAC",
    "Wells Fargo & Company": "WFC",
    "Goldman Sachs Group": "GS",
    "Boeing Company": "BA",
    "Caterpillar Inc.": "CAT",
    "3M Company": "MMM",
    "General Electric": "GE",
    "Ford Motor Company": "F",
    "General Motors Company": "GM",
    
    # Acciones argentinas
    "YPF S.A.": "YPFD.BA",
    "Banco Macro S.A.": "BMA",
    "Grupo Financiero Galicia": "GGAL",
    "Telecom Argentina": "TEO",
    "Pampa Energía": "PAM",
    "Banco Francés": "BFRA.BA",
    "Banco Santander Río": "BRIO.BA",
    "Tenaris": "TS",
    "Globant": "GLOB",
    "MercadoLibre": "MELI",
    "Cresud": "CRESY",
    "IRSA Propiedades Comerciales": "IRCP",
    "Central Puerto": "CEPU",
    "Edenor": "EDN",
    "Transportadora de Gas del Sur": "TGS",
    "Loma Negra": "LOMA.BA",
    
    # ETFs populares
    "SPDR S&P 500 ETF": "SPY",
    "iShares Core S&P 500 ETF": "IVV",
    "Vanguard S&P 500 ETF": "VOO",
    "Technology Select Sector": "XLK",
    "Financial Select Sector": "XLF",
    "Energy Select Sector": "XLE",
    "Health Care Select Sector": "XLV",
    "Consumer Discretionary": "XLY",
    "Industrial Select Sector": "XLI",
    "Materials Select Sector": "XLB",
    "Utilities Select Sector": "XLU",
    "Real Estate Select Sector": "XLRE",
    "Consumer Staples Select": "XLP",
    "Communication Services": "XLC"
}

# Inicializar session state para favoritos
if 'favorites' not in st.session_state:
    st.session_state.favorites = []

if 'email_config' not in st.session_state:
    st.session_state.email_config = {
        'email': '',
        'password': '',
        'smtp_server': 'smtp.gmail.com',
        'smtp_port': 587,
        'enabled': False
    }

# Funciones auxiliares
def add_to_favorites(symbol, name):
    """Agregar activo a favoritos"""
    if symbol not in [fav['symbol'] for fav in st.session_state.favorites]:
        st.session_state.favorites.append({'symbol': symbol, 'name': name})
        st.success(f"✅ {name} agregado a favoritos")
    else:
        st.warning(f"⚠️ {name} ya está en favoritos")

def remove_from_favorites(symbol):
    """Remover activo de favoritos"""
    st.session_state.favorites = [fav for fav in st.session_state.favorites if fav['symbol'] != symbol]
    st.success(f"🗑️ {symbol} removido de favoritos")

def send_email_alert(subject, message, recipient_email):
    """Enviar alerta por email"""
    try:
        if not st.session_state.email_config['enabled']:
            return False
            
        msg = MIMEMultipart()
        msg['From'] = st.session_state.email_config['email']
        msg['To'] = recipient_email
        msg['Subject'] = subject
        
        msg.attach(MIMEText(message, 'plain'))
        
        context = ssl.create_default_context()
        with smtplib.SMTP(st.session_state.email_config['smtp_server'], st.session_state.email_config['smtp_port']) as server:
            server.starttls(context=context)
            server.login(st.session_state.email_config['email'], st.session_state.email_config['password'])
            text = msg.as_string()
            server.sendmail(st.session_state.email_config['email'], recipient_email, text)
        return True
    except Exception as e:
        st.error(f"Error enviando email: {e}")
        return False

def create_excel_download(data, symbol, name):
    """Crear archivo Excel para descarga"""
    output = BytesIO()
    
    # Crear Excel con múltiples hojas
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        # Hoja 1: Datos históricos
        historical_data = data[['Open', 'High', 'Low', 'Close', 'Volume', 'Return', 'RSI', 'MACD', 'SMA_20', 'SMA_50']].round(4)
        historical_data.to_excel(writer, sheet_name='Datos_Historicos', index=True)
        
        # Hoja 2: Estadísticas
        stats = {
            'Métrica': ['Precio Actual', 'Precio Máximo', 'Precio Mínimo', 'Retorno Total', 'Volatilidad', 'RSI Actual'],
            'Valor': [
                float(data['Close'].iloc[-1]),
                float(data['High'].max()),
                float(data['Low'].min()),
                data['Return'].sum() * 100,
                data['Return'].std() * np.sqrt(252) * 100,
                float(data['RSI'].iloc[-1])
            ]
        }
        pd.DataFrame(stats).to_excel(writer, sheet_name='Estadisticas', index=False)
    
    output.seek(0)
    return output

def format_large_number(number):
    """Formatear números grandes"""
    if number == 'N/A' or number is None:
        return 'N/A'
    try:
        num = float(number)
        if num >= 1e12:
            return f"${num/1e12:.2f}T"
        elif num >= 1e9:
            return f"${num/1e9:.2f}B"
        elif num >= 1e6:
            return f"${num/1e6:.2f}M"
        elif num >= 1e3:
            return f"${num/1e3:.2f}K"
        else:
            return f"${num:.2f}"
    except:
        return 'N/A'

# Sidebar para configuración
with st.sidebar:
    st.markdown("### ⚙️ Configuración")
    
    # Tabs en el sidebar
    sidebar_tab1, sidebar_tab2, sidebar_tab3 = st.tabs(["🔍 Búsqueda", "⭐ Favoritos", "📧 Alertas"])
    
    with sidebar_tab1:
        # Búsqueda por empresa
        st.markdown("#### 🔍 Búsqueda Inteligente")
        search_option = st.radio(
            "Método de búsqueda:",
            ["🏢 Por nombre de empresa", "📊 Por símbolo directo", "⭐ Desde favoritos"]
        )
        
        if search_option == "🏢 Por nombre de empresa":
            # Crear lista de opciones para el selectbox
            company_options = ["Selecciona una empresa..."] + list(COMPANY_DATABASE.keys())
            selected_company = st.selectbox(
                "Buscar empresa:",
                company_options,
                help="Escribe para filtrar empresas"
            )
            
            if selected_company != "Selecciona una empresa...":
                symbol = COMPANY_DATABASE[selected_company]
                st.success(f"✅ {selected_company} → {symbol}")
            else:
                symbol = "AAPL"  # Default
        elif search_option == "⭐ Desde favoritos":
            if st.session_state.favorites:
                favorite_options = ["Selecciona de favoritos..."] + [f"{fav['name']} ({fav['symbol']})" for fav in st.session_state.favorites]
                selected_favorite = st.selectbox("Tus favoritos:", favorite_options)
                
                if selected_favorite != "Selecciona de favoritos...":
                    symbol = selected_favorite.split('(')[-1].replace(')', '')
                    selected_company = selected_favorite.split(' (')[0]
                    st.success(f"⭐ {selected_company} → {symbol}")
                else:
                    symbol = "AAPL"
            else:
                st.info("No tienes favoritos guardados")
                symbol = "AAPL"
        else:
            symbol = st.text_input(
                "Símbolo:",
                "AAPL",
                help="Ej: AAPL, MSFT, YPFD.BA"
            )
        
        # Configuración de período
        st.markdown("#### 📅 Período de Análisis")
        period = st.selectbox(
            "Seleccionar período:",
            ["1mo", "3mo", "6mo", "1y", "2y", "5y"],
            index=2,
            help="Período para el análisis técnico"
        )
        
        # Configuración de actualización
        st.markdown("#### 🔄 Actualización")
        auto_refresh = st.checkbox("Auto-actualizar cada 5 min")
        
        if st.button("🔄 Actualizar datos", type="primary"):
            st.cache_data.clear()
            st.rerun()
    
    with sidebar_tab2:
        # Gestión de favoritos
        st.markdown("#### ⭐ Gestión de Favoritos")
        
        if st.session_state.favorites:
            st.markdown("**Tus favoritos:**")
            for i, fav in enumerate(st.session_state.favorites):
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.write(f"📈 {fav['name']} ({fav['symbol']})")
                with col2:
                    if st.button("🗑️", key=f"remove_{i}", help="Eliminar"):
                        remove_from_favorites(fav['symbol'])
                        st.rerun()
        else:
            st.info("No tienes favoritos guardados")
        
        # Agregar favorito actual
        if 'symbol' in locals():
            company_name = selected_company if 'selected_company' in locals() and selected_company != "Selecciona una empresa..." else symbol
            if st.button(f"⭐ Agregar {symbol} a favoritos"):
                add_to_favorites(symbol, company_name)
                st.rerun()
    
    with sidebar_tab3:
        # Configuración de email
        st.markdown("#### 📧 Configuración de Alertas")
        
        st.session_state.email_config['enabled'] = st.checkbox("Activar alertas por email", value=st.session_state.email_config['enabled'])
        
        if st.session_state.email_config['enabled']:
            st.session_state.email_config['email'] = st.text_input("Email:", value=st.session_state.email_config['email'])
            st.session_state.email_config['password'] = st.text_input("Contraseña de app:", type="password", 
                                                                      help="Usa contraseña de aplicación, no tu contraseña normal")
            
            # Configurar umbrales de alerta
            st.markdown("**Umbrales de Alerta:**")
            rsi_high = st.slider("RSI Sobrecompra", 70, 90, 80)
            rsi_low = st.slider("RSI Sobreventa", 10, 30, 20)
            price_change = st.slider("Cambio de precio (%)", 1, 20, 5)
            
            if st.button("📧 Probar configuración"):
                if send_email_alert("Test Dashboard CEDEARs", "Esta es una prueba del sistema de alertas.", st.session_state.email_config['email']):
                    st.success("✅ Email de prueba enviado correctamente")
                else:
                    st.error("❌ Error enviando email de prueba")

# Contenedor de búsqueda principal con comparación
st.markdown("""
<div class="search-container">
    <h3>🎯 Instrumento Seleccionado</h3>
</div>
""", unsafe_allow_html=True)

# Opción de comparación
comparison_mode = st.checkbox("🔄 Modo Comparación (dos activos)")

if comparison_mode:
    col_main, col_compare = st.columns(2)
    
    with col_main:
        st.markdown("#### 📈 Activo Principal")
        if search_option == "🏢 Por nombre de empresa" and 'selected_company' in locals() and selected_company != "Selecciona una empresa...":
            st.info(f"📈 Analizando: **{selected_company}** ({symbol})")
        else:
            st.info(f"📈 Analizando: **{symbol}**")
    
    with col_compare:
        st.markdown("#### 📊 Activo para Comparar")
        # Segundo selector para comparación
        compare_search = st.radio("Método:", ["🏢 Empresa", "📊 Símbolo"], key="compare_search")
        
        if compare_search == "🏢 Empresa":
            compare_companies = ["Selecciona para comparar..."] + list(COMPANY_DATABASE.keys())
            selected_compare = st.selectbox("Empresa a comparar:", compare_companies, key="compare_company")
            
            if selected_compare != "Selecciona para comparar...":
                symbol_compare = COMPANY_DATABASE[selected_compare]
                st.success(f"✅ {selected_compare} → {symbol_compare}")
            else:
                symbol_compare = "MSFT"
        else:
            symbol_compare = st.text_input("Símbolo a comparar:", "MSFT", key="compare_symbol")
        
        st.info(f"📊 Comparando: **{symbol_compare}**")
else:
    # Mostrar información del instrumento seleccionado
    col1, col2, col3 = st.columns([3, 1, 1])
    with col1:
        if search_option == "🏢 Por nombre de empresa" and 'selected_company' in locals() and selected_company != "Selecciona una empresa...":
            st.info(f"📈 Analizando: **{selected_company}** ({symbol})")
        else:
            st.info(f"📈 Analizando: **{symbol}**")

    with col2:
        if auto_refresh:
            st.markdown("🟢 Auto-refresh activo")
            time.sleep(0.1)  # Simular actualización

# Descargar datos
@st.cache_data
def get_data(symbol, period):
    try:
        # Lista de posibles tickers a probar
        if "." not in symbol:
            tickers_to_try = [
                f"{symbol}.BA",  # Para CEDEARs y acciones locales
                symbol,          # Para acciones globales (AAPL, XLF)
            ]
            if symbol == "YPF":
                tickers_to_try = ["YPFD.BA"]  # Caso especial
        else:
            tickers_to_try = [symbol]

        data = None
        ticker_used = None
        for ticker in tickers_to_try:
            data_temp = yf.download(ticker, period=period, interval="1d")
            if not data_temp.empty:
                data = data_temp
                ticker_used = ticker
                break

        if data is None or data.empty:
            st.error(f"❌ No se encontraron datos para '{symbol}'. Prueba con otro símbolo.")
            return None

        # Asegurar índice datetime
        data.index = pd.to_datetime(data.index)

        # Extraer Close como serie 1D
        close = data['Close'].squeeze()

        # Calcular retornos
        data['Return'] = close.pct_change()

        # Calcular indicadores técnicos
        data['SMA_20'] = ta.trend.sma_indicator(close, window=20)
        data['SMA_50'] = ta.trend.sma_indicator(close, window=50)
        data['RSI'] = ta.momentum.RSIIndicator(close).rsi()
        
        macd = ta.trend.MACD(close)
        data['MACD'] = macd.macd()
        data['MACD_Signal'] = macd.macd_signal()

        # Información adicional
        stock = yf.Ticker(ticker_used)
        info = stock.info
        name = info.get('longName', symbol)
        sector = info.get('sector', 'N/A')
        country = info.get('country', 'N/A')
        dividend_yield = info.get('dividendYield', 0) * 100 if info.get('dividendYield') else 0
        
        # KPIs adicionales
        beta = info.get('beta', 'N/A')
        pe_ratio = info.get('trailingPE', 'N/A')
        forward_pe = info.get('forwardPE', 'N/A')
        price_to_book = info.get('priceToBook', 'N/A')
        market_cap = info.get('marketCap', 'N/A')
        enterprise_value = info.get('enterpriseValue', 'N/A')
        ebitda = info.get('ebitda', 'N/A')
        free_cash_flow = info.get('freeCashflow', 'N/A')
        debt_to_equity = info.get('debtToEquity', 'N/A')
        return_on_equity = info.get('returnOnEquity', 'N/A')
        profit_margins = info.get('profitMargins', 'N/A')

        return data, name, sector, country, dividend_yield, beta, pe_ratio, forward_pe, price_to_book, market_cap, enterprise_value, ebitda, free_cash_flow, debt_to_equity, return_on_equity, profit_margins

    except Exception as e:
        st.error(f"Error al descargar datos: {e}")
        return None    
    
# Obtener datos
result = get_data(symbol, period)

if result is not None:
    data, name, sector, country, dividend_yield, beta, pe_ratio, forward_pe, price_to_book, market_cap, enterprise_value, ebitda, free_cash_flow, debt_to_equity, return_on_equity, profit_margins = result
    
    # Extraer valores como números (float)
    close_price = float(data['Close'].iloc[-1])
    previous_close = float(data['Close'].iloc[-2])
    price_change = close_price - previous_close
    price_change_pct = (price_change / previous_close) * 100
    high_max = float(data['High'].max())
    low_min = float(data['Low'].min())
    return_total = data['Return'].sum() * 100
    rsi_now = float(data['RSI'].iloc[-1])
    volume_avg = float(data['Volume'].rolling(20).mean().iloc[-1])
    volume_current = float(data['Volume'].iloc[-1])

    # Header con botones de acción
    header_col1, header_col2, header_col3 = st.columns([2, 1, 1])
    
    with header_col1:
        st.markdown(f"### 📊 {name} ({symbol})")
    
    with header_col2:
        # Botón de descarga Excel
        excel_data = create_excel_download(data, symbol, name)
        st.download_button(
            label="📥 Descargar Excel",
            data=excel_data,
            file_name=f"{symbol}_analisis_{datetime.now().strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    
    with header_col3:
        # Enviar alerta por email
        if st.button("📧 Enviar Reporte"):
            if st.session_state.email_config['enabled']:
                email_subject = f"Reporte de {name} ({symbol})"
                email_message = f"""
Reporte de análisis técnico:

Instrumento: {name} ({symbol})
Precio actual: ${close_price:.2f}
Cambio: {price_change_pct:+.2f}%
RSI: {rsi_now:.1f}
Sector: {sector}

Generado el {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                """
                if send_email_alert(email_subject, email_message, st.session_state.email_config['email']):
                    st.success("📧 Reporte enviado por email")
            else:
                st.warning("⚠️ Configura el email en el sidebar")

    # KPIs principales con diseño moderno - Primera fila
    st.markdown("### 📊 Métricas Principales")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        delta_color = "normal" if price_change >= 0 else "inverse"
        col1.metric(
            "💰 Precio Actual", 
            f"${close_price:,.2f}",
            delta=f"{price_change:+.2f} ({price_change_pct:+.2f}%)",
            delta_color=delta_color
        )
    
    with col2:
        col2.metric("📈 Máximo", f"${high_max:,.2f}")
    
    with col3:
        col3.metric("📉 Mínimo", f"${low_min:,.2f}")
    
    with col4:
        return_color = "normal" if return_total >= 0 else "inverse"
        col4.metric(
            "🎯 Retorno Total", 
            f"{return_total:.2f}%",
            delta_color=return_color
        )
    
    with col5:
        col5.metric("💎 Dividend Yield", f"{dividend_yield:.2f}%" if dividend_yield != 'N/A' else "N/A")

    # KPIs Financieros Avanzados - Segunda fila
    st.markdown("### 💼 Métricas Financieras Avanzadas")
    
    col6, col7, col8, col9, col10 = st.columns(5)
    
    with col6:
        beta_display = f"{beta:.2f}" if beta != 'N/A' and beta is not None else "N/A"
        beta_help = "Beta mide la volatilidad relativa al mercado. >1: más volátil que el mercado, <1: menos volátil, =1: igual volatilidad"
        col6.metric("📊 Beta", beta_display, help=beta_help)
    
    with col7:
        pe_display = f"{pe_ratio:.2f}" if pe_ratio != 'N/A' and pe_ratio is not None else "N/A"
        pe_help = "Price-to-Earnings Ratio. Compara el precio de la acción con sus ganancias. Valores bajos pueden indicar subvaloración"
        col7.metric("💹 P/E Ratio", pe_display, help=pe_help)
    
    with col8:
        forward_pe_display = f"{forward_pe:.2f}" if forward_pe != 'N/A' and forward_pe is not None else "N/A"
        forward_pe_help = "P/E basado en ganancias estimadas futuras. Útil para evaluar expectativas de crecimiento"
        col8.metric("🔮 Forward P/E", forward_pe_display, help=forward_pe_help)
    
    with col9:
        pb_display = f"{price_to_book:.2f}" if price_to_book != 'N/A' and price_to_book is not None else "N/A"
        pb_help = "Price-to-Book Ratio. Compara precio con valor contable. <1 puede indicar que cotiza por debajo de su valor en libros"
        col9.metric("📚 P/B Ratio", pb_display, help=pb_help)
    
    with col10:
        market_cap_help = "Capitalización de mercado. Valor total de la empresa en el mercado (precio × acciones en circulación)"
        col10.metric("🏭 Cap. Mercado", format_large_number(market_cap), help=market_cap_help)

    # Tercera fila - Flujo de caja y rentabilidad
    col11, col12, col13, col14, col15 = st.columns(5)
    
    with col11:
        fcf_help = "Free Cash Flow: Efectivo generado por operaciones después de gastos de capital. Indica capacidad de generar efectivo"
        col11.metric("💰 Flujo Libre", format_large_number(free_cash_flow), help=fcf_help)
    
    with col12:
        ev_help = "Enterprise Value: Valor total de la empresa incluyendo deuda. Usado en valoraciones y adquisiciones"
        col12.metric("🏢 Enterprise Value", format_large_number(enterprise_value), help=ev_help)
    
    with col13:
        ebitda_help = "Earnings Before Interest, Taxes, Depreciation & Amortization. Mide rentabilidad operativa"
        col13.metric("📊 EBITDA", format_large_number(ebitda), help=ebitda_help)
    
    with col14:
        debt_eq_display = f"{debt_to_equity:.2f}" if debt_to_equity != 'N/A' and debt_to_equity is not None else "N/A"
        debt_help = "Ratio Deuda/Capital. Mide el apalancamiento financiero. Valores altos indican mayor riesgo financiero"
        col14.metric("⚖️ Deuda/Capital", debt_eq_display, help=debt_help)
    
    with col15:
        roe_display = f"{return_on_equity*100:.1f}%" if return_on_equity != 'N/A' and return_on_equity is not None else "N/A"
        roe_help = "Return on Equity: Rentabilidad sobre el patrimonio. Mide qué tan eficientemente se usan los fondos de accionistas"
        col15.metric("📈 ROE", roe_display, help=roe_help)

    # Cuarta fila - Info general
    col16, col17, col18, col19 = st.columns(4)
    
    with col16:
        sector_help = "Sector económico al que pertenece la empresa. Útil para análisis comparativo sectorial"
        col16.metric("🏢 Sector", sector if sector != "N/A" else "No disponible", help=sector_help)
    
    with col17:
        country_help = "País donde está domiciliada la empresa. Importante para considerar riesgo país y regulaciones"
        col17.metric("🌍 País", country if country != "N/A" else "No disponible", help=country_help)
    
    with col18:
        rsi_status = "🟢 Normal" if 30 <= rsi_now <= 70 else ("🔴 Sobrecompra" if rsi_now > 70 else "🟡 Sobreventa")
        rsi_help = f"Relative Strength Index. Oscilador de momentum. Estado actual: {rsi_status}. >70: sobrecompra, <30: sobreventa"
        col18.metric("📊 RSI", f"{rsi_now:.1f}", help=rsi_help)
    
    with col19:
        volume_ratio = volume_current / volume_avg if volume_avg > 0 else 1
        volume_status = "Alto" if volume_ratio > 1.5 else ("Bajo" if volume_ratio < 0.5 else "Normal")
        volume_help = f"Volumen de negociación actual. Vs promedio 20 días: {volume_status} ({volume_ratio:.1f}x). Alto volumen confirma movimientos de precio"
        col19.metric("📦 Volumen", f"{volume_current:,.0f}", help=volume_help)

    # Tabs para diferentes análisis
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Precio y Tendencias", "📊 Indicadores Técnicos", "🔍 Análisis Avanzado", "📋 Datos Detallados"])
    
    with tab1:
        # Gráfico principal: Precio + Medias Móviles con diseño moderno
        st.markdown("#### 📈 Análisis de Precio y Tendencias")
        
        fig1 = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            subplot_titles=('Precio y Medias Móviles', 'Volumen'),
            row_width=[0.7, 0.3]
        )
        
        # Candlestick chart con colores modernos
        fig1.add_trace(
            go.Candlestick(
                x=data.index,
                open=data['Open'],
                high=data['High'],
                low=data['Low'],
                close=data['Close'],
                name="Precio",
                increasing_line_color='#00D4AA',
                decreasing_line_color='#FF6B6B'
            ),
            row=1, col=1
        )
        
        # Medias móviles con estilos modernos
        fig1.add_trace(
            go.Scatter(
                x=data.index, 
                y=data['SMA_20'], 
                name="SMA 20", 
                line=dict(color='#FFB400', width=2),
                opacity=0.8
            ),
            row=1, col=1
        )
        
        fig1.add_trace(
            go.Scatter(
                x=data.index, 
                y=data['SMA_50'], 
                name="SMA 50", 
                line=dict(color='#0078FF', width=2),
                opacity=0.8
            ),
            row=1, col=1
        )
        
        # Volumen con gradiente
        colors = ['#00D4AA' if close >= open else '#FF6B6B' 
                 for close, open in zip(data['Close'], data['Open'])]
        
        fig1.add_trace(
            go.Bar(
                x=data.index, 
                y=data['Volume'], 
                name="Volumen",
                marker_color=colors,
                opacity=0.7
            ),
            row=2, col=1
        )
        
        fig1.update_layout(
            height=700,
            template='plotly_white',
            showlegend=True,
            title_x=0.5,
            font=dict(family="Arial, sans-serif", size=12),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)'
        )
        
        fig1.update_xaxes(rangeslider_visible=False)
        st.plotly_chart(fig1, use_container_width=True)
    
    with tab2:
        # RSI y MACD con diseño mejorado
        col_rsi, col_macd = st.columns(2)
        
        with col_rsi:
            st.markdown("#### 📉 RSI (Relative Strength Index)")
            fig2 = go.Figure()
            
            # Crear áreas de color para RSI
            fig2.add_hrect(y0=70, y1=100, fillcolor="rgba(255, 107, 107, 0.2)", 
                          annotation_text="Sobrecompra", annotation_position="top left")
            fig2.add_hrect(y0=0, y1=30, fillcolor="rgba(0, 212, 170, 0.2)", 
                          annotation_text="Sobreventa", annotation_position="bottom left")
            fig2.add_hrect(y0=30, y1=70, fillcolor="rgba(128, 128, 128, 0.1)", 
                          annotation_text="Normal", annotation_position="left")
            
            fig2.add_trace(go.Scatter(
                x=data.index, 
                y=data['RSI'], 
                name="RSI", 
                line=dict(color='#8B5CF6', width=3),
                fill='tonexty'
            ))
            
            fig2.update_layout(
                yaxis_range=[0,100], 
                height=400,
                template='plotly_white',
                title=f"RSI Actual: {rsi_now:.1f}",
                font=dict(family="Arial, sans-serif"),
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)'
            )
            st.plotly_chart(fig2, use_container_width=True)
        
        with col_macd:
            st.markdown("#### 🔄 MACD")
            fig3 = go.Figure()
            
            # Histograma MACD con colores dinámicos
            histogram = data['MACD'] - data['MACD_Signal']
            colors = ['#00D4AA' if val >= 0 else '#FF6B6B' for val in histogram]
            
            fig3.add_trace(go.Bar(
                x=data.index, 
                y=histogram, 
                name="Histograma",
                marker_color=colors,
                opacity=0.6
            ))
            
            fig3.add_trace(go.Scatter(
                x=data.index, 
                y=data['MACD'], 
                name="MACD", 
                line=dict(color='#0078FF', width=2)
            ))
            
            fig3.add_trace(go.Scatter(
                x=data.index, 
                y=data['MACD_Signal'], 
                name="Señal", 
                line=dict(color='#FF6B6B', width=2)
            ))
            
            fig3.update_layout(
                height=400,
                template='plotly_white',
                font=dict(family="Arial, sans-serif"),
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)'
            )
            st.plotly_chart(fig3, use_container_width=True)

    
    with tab3:
        # Análisis avanzado
        st.markdown("#### 🔍 Análisis Técnico Avanzado")
        
        col_analysis1, col_analysis2 = st.columns(2)
        
        with col_analysis1:
            # Análisis de tendencia
            st.markdown("##### 📈 Análisis de Tendencia")
            
            # Calcular tendencias
            sma_20_current = data['SMA_20'].iloc[-1]
            sma_50_current = data['SMA_50'].iloc[-1]
            price_vs_sma20 = ((close_price - sma_20_current) / sma_20_current) * 100
            price_vs_sma50 = ((close_price - sma_50_current) / sma_50_current) * 100
            
            if close_price > sma_20_current and sma_20_current > sma_50_current:
                trend_status = "🟢 Tendencia Alcista"
                trend_color = "success"
            elif close_price < sma_20_current and sma_20_current < sma_50_current:
                trend_status = "🔴 Tendencia Bajista"
                trend_color = "error"
            else:
                trend_status = "🟡 Tendencia Lateral"
                trend_color = "warning"
            
            st.markdown(f"**Estado actual:** {trend_status}")
            st.metric("Precio vs SMA20", f"{price_vs_sma20:+.2f}%")
            st.metric("Precio vs SMA50", f"{price_vs_sma50:+.2f}%")
            
            # Análisis de volatilidad
            volatility = data['Return'].std() * np.sqrt(252) * 100
            st.metric("Volatilidad Anualizada", f"{volatility:.2f}%")
        
        with col_analysis2:
            # Señales de trading
            st.markdown("##### ⚡ Señales de Trading")
            
            signals = []
            
            # RSI signals
            if rsi_now > 70:
                signals.append("🔴 RSI: Sobrecompra - Considerar venta")
            elif rsi_now < 30:
                signals.append("🟢 RSI: Sobreventa - Oportunidad de compra")
            else:
                signals.append("🟡 RSI: En rango normal")
            
            # MACD signals
            last_macd = data['MACD'].iloc[-1]
            signal_macd = data['MACD_Signal'].iloc[-1]
            prev_macd = data['MACD'].iloc[-2]
            prev_signal = data['MACD_Signal'].iloc[-2]
            
            if last_macd > signal_macd and prev_macd <= prev_signal:
                signals.append("� MACD: Cruce alcista - Señal de compra")
            elif last_macd < signal_macd and prev_macd >= prev_signal:
                signals.append("🔴 MACD: Cruce bajista - Señal de venta")
            elif last_macd > signal_macd:
                signals.append("🟢 MACD: Por encima de señal - Momentum positivo")
            else:
                signals.append("🔴 MACD: Por debajo de señal - Momentum negativo")
            
            # Volume signals
            if volume_ratio > 1.5:
                signals.append("🟢 Volumen: Alto - Confirma movimiento")
            elif volume_ratio < 0.5:
                signals.append("🟡 Volumen: Bajo - Movimiento sin confirmación")
            
            for signal in signals:
                st.write(signal)
            
            # Score general
            score = 0
            if rsi_now < 30: score += 1
            elif rsi_now > 70: score -= 1
            if last_macd > signal_macd: score += 1
            else: score -= 1
            if close_price > sma_20_current: score += 1
            else: score -= 1
            
            if score >= 2:
                overall_signal = "🟢 Señal Alcista"
            elif score <= -2:
                overall_signal = "🔴 Señal Bajista"
            else:
                overall_signal = "🟡 Señal Neutral"
            
            st.markdown(f"**Señal General:** {overall_signal}")
    
    with tab4:
        # Datos detallados y estadísticas
        st.markdown("#### 📋 Datos Detallados y Estadísticas")
        
        col_stats1, col_stats2 = st.columns(2)
        
        with col_stats1:
            st.markdown("##### 📊 Estadísticas del Período")
            
            # Crear métricas individuales con tooltips explicativos
            metrics_info = [
                ("Precio Máximo", f"${high_max:,.2f}", "Precio más alto alcanzado durante el período seleccionado"),
                ("Precio Mínimo", f"${low_min:,.2f}", "Precio más bajo alcanzado durante el período seleccionado"),
                ("Precio Promedio", f"${float(data['Close'].mean()):,.2f}", "Precio promedio de cierre durante todo el período"),
                ("Retorno Total", f"{return_total:.2f}%", "Ganancia o pérdida total en porcentaje desde el inicio del período"),
                ("Retorno Promedio Diario", f"{float(data['Return'].mean())*100:.3f}%", "Retorno promedio por día de trading"),
                ("Volatilidad Anualizada", f"{volatility:.2f}%", "Medida de qué tan variable es el precio. Mayor volatilidad = mayor riesgo"),
                ("Volumen Promedio", f"{float(data['Volume'].mean()):,.0f}", "Cantidad promedio de acciones/títulos negociados por día"),
                ("Días Positivos", f"{(data['Return'] > 0).sum()} días", "Número de días con retornos positivos (precio subió)"),
                ("Días Negativos", f"{(data['Return'] < 0).sum()} días", "Número de días con retornos negativos (precio bajó)")
            ]
            
            # Mostrar cada métrica con tooltip
            for metric_name, metric_value, tooltip_text in metrics_info:
                col_metric1, col_metric2 = st.columns([2, 1])
                with col_metric1:
                    st.markdown(f"**{metric_name}:**", help=tooltip_text)
                with col_metric2:
                    st.markdown(f"`{metric_value}`")
        
        with col_stats2:
            st.markdown("##### 🎯 Niveles Técnicos")
            
            # Calcular soportes y resistencias
            recent_highs = data['High'].rolling(20).max()
            recent_lows = data['Low'].rolling(20).min()
            
            resistance = float(recent_highs.iloc[-1])
            support = float(recent_lows.iloc[-1])
            
            # Fibonacci levels con tooltips explicativos
            diff = resistance - support
            fib_levels_info = [
                ("Resistencia (Máximo 20d)", f"${resistance:.2f}", "Nivel donde el precio tiende a encontrar dificultades para subir. Basado en máximo de 20 días"),
                ("Fibonacci 61.8%", f"${support + diff * 0.618:.2f}", "Retroceso de Fibonacci del 61.8%. Nivel clave de soporte/resistencia"),
                ("Fibonacci 50%", f"${support + diff * 0.5:.2f}", "Retroceso de Fibonacci del 50%. Punto medio entre soporte y resistencia"),
                ("Fibonacci 38.2%", f"${support + diff * 0.382:.2f}", "Retroceso de Fibonacci del 38.2%. Primer nivel de retroceso importante"),
                ("Soporte (Mínimo 20d)", f"${support:.2f}", "Nivel donde el precio tiende a encontrar apoyo para subir. Basado en mínimo de 20 días")
            ]
            
            # Mostrar cada nivel con tooltip
            for level_name, level_price, tooltip_text in fib_levels_info:
                col_level1, col_level2 = st.columns([2, 1])
                with col_level1:
                    st.markdown(f"**{level_name}:**", help=tooltip_text)
                with col_level2:
                    # Color coding basado en la proximidad al precio actual
                    price_diff = abs(float(level_price.replace('$', '')) - close_price)
                    if price_diff / close_price < 0.02:  # Dentro del 2%
                        st.markdown(f"🎯 `{level_price}`")
                    else:
                        st.markdown(f"`{level_price}`")
        
        # Tabla de datos históricos (opcional)
        if st.checkbox("📜 Mostrar datos históricos completos"):
            st.markdown("##### 📈 Datos Históricos")
            display_data = data[['Open', 'High', 'Low', 'Close', 'Volume', 'Return', 'RSI', 'MACD', 'SMA_20', 'SMA_50']].round(2)
            display_data = display_data.sort_index(ascending=False)  # Más recientes primero
            st.dataframe(display_data, use_container_width=True)

    # Alertas inteligentes modernizadas
    st.markdown("### 🔔 Sistema de Alertas Inteligentes")
    
    alert_cols = st.columns(3)
    
    with alert_cols[0]:
        if rsi_now > 75:
            st.error("🚨 **ALERTA CRÍTICA**: RSI extremadamente alto (>75). Riesgo de corrección fuerte.")
        elif rsi_now > 70:
            st.warning("⚠️ **ATENCIÓN**: RSI en sobrecompra. Considerar tomar ganancias parciales.")
        elif rsi_now < 25:
            st.error("🚨 **OPORTUNIDAD**: RSI extremadamente bajo (<25). Posible rebote técnico.")
        elif rsi_now < 30:
            st.success("✅ **OPORTUNIDAD**: RSI en sobreventa. Posible punto de entrada.")
        else:
            st.info("ℹ️ RSI en rango normal (30-70)")
    
    with alert_cols[1]:
        macd_histogram = last_macd - signal_macd
        prev_histogram = prev_macd - prev_signal
        
        if macd_histogram > 0 and prev_histogram <= 0:
            st.success("� **SEÑAL ALCISTA**: MACD cruzó por encima de su señal")
        elif macd_histogram < 0 and prev_histogram >= 0:
            st.warning("📉 **SEÑAL BAJISTA**: MACD cruzó por debajo de su señal")
        elif macd_histogram > 0:
            st.info("📈 MACD positivo: Momentum alcista")
        else:
            st.info("📉 MACD negativo: Momentum bajista")
    
    with alert_cols[2]:
        if volume_ratio > 2:
            st.warning("� **VOLUMEN ALTO**: Movimiento con fuerte participación")
        elif volume_ratio > 1.5:
            st.info("📊 Volumen por encima del promedio")
        elif volume_ratio < 0.5:
            st.warning("📉 Volumen bajo: Movimiento sin confirmación")
        else:
            st.info("📊 Volumen normal")
    
    # Sistema de alertas por email
    if st.session_state.email_config['enabled']:
        email_alerts = []
        
        # Detectar alertas críticas
        if rsi_now > 80:
            email_alerts.append(f"CRÍTICO: {symbol} RSI en {rsi_now:.1f} - Sobrecompra extrema")
        elif rsi_now < 20:
            email_alerts.append(f"OPORTUNIDAD: {symbol} RSI en {rsi_now:.1f} - Sobreventa extrema")
        
        if macd_histogram > 0 and prev_histogram <= 0:
            email_alerts.append(f"SEÑAL ALCISTA: {symbol} MACD cruce positivo")
        elif macd_histogram < 0 and prev_histogram >= 0:
            email_alerts.append(f"SEÑAL BAJISTA: {symbol} MACD cruce negativo")
        
        if volume_ratio > 2:
            email_alerts.append(f"VOLUMEN ALTO: {symbol} - {volume_ratio:.1f}x promedio")
        
        # Mostrar botón de envío solo si hay alertas críticas
        if email_alerts:
            st.markdown("#### 📧 Alertas Detectadas")
            for alert in email_alerts:
                st.write(f"• {alert}")
            
            if st.button("📧 Enviar Alertas por Email"):
                email_subject = f"🚨 Alertas de Trading - {symbol}"
                email_message = f"""
Alertas detectadas para {name} ({symbol}):

{chr(10).join(['• ' + alert for alert in email_alerts])}

Precio actual: ${close_price:.2f} ({price_change_pct:+.2f}%)
RSI: {rsi_now:.1f}
Volumen ratio: {volume_ratio:.1f}x

Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                """
                
                if send_email_alert(email_subject, email_message, st.session_state.email_config['email']):
                    st.success("📧 Alertas enviadas por email")
                else:
                    st.error("❌ Error enviando alertas")

else:
    st.error("❌ No se pudieron obtener datos para el símbolo especificado.")
    st.info("💡 **Sugerencias:**")
    st.write("- Verifica que el símbolo esté escrito correctamente")
    st.write("- Intenta buscar por nombre de empresa en lugar de símbolo")
    st.write("- Para acciones argentinas, prueba agregar '.BA' al final")
    st.write("- Algunos ejemplos válidos: AAPL, MSFT, YPFD.BA, GGAL")

# Auto-refresh functionality
if auto_refresh:
    time.sleep(300)  # Wait 5 minutes
    st.rerun()

# Footer moderno
st.markdown("---")
st.markdown("""
<div style="text-align: center; padding: 2rem; background: linear-gradient(90deg, #f8f9fa 0%, #e9ecef 100%); border-radius: 10px; margin-top: 2rem;">
    <h4>🚀 Dashboard Interactivo de Trading</h4>
    <p>
        📊 Datos en tiempo real desde <a href="https://finance.yahoo.com" target="_blank">Yahoo Finance</a> | 
        💡 Análisis técnico automatizado | 
        🇦🇷 Especializado en CEDEARs y mercado argentino
    </p>
    <p style="font-size: 0.9em; color: #6c757d;">
        ⚠️ Este dashboard es solo para fines educativos e informativos. No constituye asesoramiento financiero.
        <br>
        🕒 Última actualización: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    </p>
</div>
""", unsafe_allow_html=True)