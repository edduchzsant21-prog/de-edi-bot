# ==================================================
# MÉTODO "DE EDI" - SEÑAL EN VIVO A TELEGRAM
# Canal: trading_SH-Entropy
# ==================================================

import yfinance as yf
import numpy as np
import pandas as pd
import json
from datetime import datetime
import requests

# ---------- CONFIGURACIÓN ----------
ACTIVO = "BTC-USD"
TIMEFRAME = "4h"
CAPITAL = 10000
RIESGO = 0.02
STOP_LOSS = 0.004

# ---------- TUS DATOS DE TELEGRAM ----------
TOKEN = "8912656548:AAGDmQBlsd2Q6tNqvANe1paWpuUlUF7AZV4"
CHAT_ID = "-1003578046864"

# ---------- FUNCIONES DEL MÉTODO ----------
def calcular_theta(precios):
    if isinstance(precios, pd.DataFrame):
        precios = precios.iloc[:, 0]
    log_ret = np.log(precios / precios.shift(1)).dropna()
    if len(log_ret) < 2:
        return 0.0
    pendiente = np.polyfit(range(len(log_ret)), log_ret, 1)[0]
    volatilidad = float(log_ret.std())
    return pendiente / volatilidad if volatilidad != 0 else 0.0

def entropia_shannon(retornos, bins=10):
    if isinstance(retornos, pd.DataFrame):
        retornos = retornos.iloc[:, 0]
    retornos = retornos.dropna()
    retornos = retornos[np.isfinite(retornos)]
    if len(retornos) < 2:
        return 0.0
    hist, _ = np.histogram(retornos, bins=bins, density=True)
    hist = hist[hist > 0]
    if len(hist) == 0:
        return 0.0
    e = -np.sum(hist * np.log(hist))
    return max(0.0, e)

def rentabilidad_geometrica(precios):
    if isinstance(precios, pd.DataFrame):
        precios = precios.iloc[:, 0]
    ret = precios.pct_change().dropna()
    if len(ret) == 0:
        return 0.0
    geom = (1 + ret).prod() ** (1/len(ret)) - 1
    return geom

def triangulo_rectangulo(precios, idx, error_max=0.01):
    if isinstance(precios, pd.DataFrame):
        precios = precios.iloc[:, 0]
    if idx < 3:
        return False
    p1 = (0, precios.iloc[idx-3])
    p2 = (1, precios.iloc[idx-2])
    p3 = (2, precios.iloc[idx-1])
    def angulo(a, b, c):
        ab = (b[0]-a[0], b[1]-a[1])
        cb = (b[0]-c[0], b[1]-c[1])
        dot = ab[0]*cb[0] + ab[1]*cb[1]
        norm = np.hypot(*ab) * np.hypot(*cb)
        if norm == 0:
            return 180.0
        cos = dot / norm
        cos = max(-1, min(1, cos))
        return np.arccos(cos) * 180.0 / np.pi
    ang = angulo(p1, p2, p3)
    return abs(ang - 90.0) < error_max

def senal_de_edi(df):
    if len(df) < 60:
        return "INSUFICIENTE", 0.0, 0.0, 0.0
    precios = df['Close']
    theta = calcular_theta(precios.tail(45))
    theta_hist = calcular_theta(precios.tail(90).head(45))
    theta_estable = abs(theta - theta_hist) < 0.001
    sh = entropia_shannon(precios.pct_change().tail(30))
    r_geom = rentabilidad_geometrica(precios.tail(30))
    tri_ok = triangulo_rectangulo(precios, len(precios)-1)
    if theta_estable and sh < 0.3 and tri_ok:
        if r_geom > 0:
            return "COMPRA", theta, sh, r_geom
        elif r_geom < 0:
            return "VENTA", theta, sh, r_geom
    return "ESPERA", theta, sh, r_geom

def cantidad_a_operar(capital, riesgo, stop_loss, precio):
    return (capital * riesgo) / stop_loss

def enviar_telegram(mensaje):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": CHAT_ID, "text": mensaje, "parse_mode": "Markdown"}, timeout=10)
    except Exception as e:
        print(f"Error al enviar: {e}")

# ---------- EJECUCIÓN ----------
print("📥 Descargando datos...")
df = yf.download(ACTIVO, period="14d", interval=TIMEFRAME, auto_adjust=False, progress=False)

if df.empty:
    print("❌ Error de descarga")
    exit()

df = df[['Close']].dropna()
if len(df) < 60:
    print(f"⚠️ Solo {len(df)} velas")
    exit()

senal, theta, sh, r_geom = senal_de_edi(df)
precio = df['Close'].iloc[-1]
if isinstance(precio, pd.Series):
    precio = float(precio.iloc[0])
else:
    precio = float(precio)

mensaje = f"📊 *SEÑAL DE EDI* – {datetime.now().strftime('%d/%m/%Y %H:%M UTC')}\n"
mensaje += f"Activo: {ACTIVO} ({TIMEFRAME})\n"
mensaje += f"*Señal:* {senal}\n"
mensaje += f"θ = {theta:.6f}\n"
mensaje += f"S_H = {sh:.6f}\n"
mensaje += f"Rentabilidad geom = {r_geom*100:.4f}%\n"
mensaje += f"Precio = {precio:.2f} USD\n"

if senal == "COMPRA":
    cant = cantidad_a_operar(CAPITAL, RIESGO, STOP_LOSS, precio)
    mensaje += f"\n💰 *COMPRA* {cant:.6f} unidades (~{cant*precio:.2f} USD)\n"
    mensaje += f"🛑 Stop: {precio*(1-STOP_LOSS):.2f}\n"
    mensaje += f"🎯 Take: {precio*(1+STOP_LOSS*1.5):.2f}"
elif senal == "VENTA":
    cant = cantidad_a_operar(CAPITAL, RIESGO, STOP_LOSS, precio)
    mensaje += f"\n🔻 *VENTA CORTO* {cant:.6f} unidades\n"
    mensaje += f"🛑 Stop: {precio*(1+STOP_LOSS):.2f}\n"
    mensaje += f"🎯 Take: {precio*(1-STOP_LOSS*1.5):.2f}"
else:
    mensaje += "\n⏸️ *No operar.* Esperar siguiente vela."

enviar_telegram(mensaje)
print(mensaje)
print("\n✅ Señal enviada a trading_SH-Entropy.")# ==================================================
# MÉTODO "DE EDI" - SEÑAL EN VIVO A TELEGRAM
# Canal: trading_SH-Entropy
# ==================================================

import yfinance as yf
import numpy as np
import pandas as pd
import json
from datetime import datetime
import requests

# ---------- CONFIGURACIÓN ----------
ACTIVO = "BTC-USD"
TIMEFRAME = "4h"
CAPITAL = 10000
RIESGO = 0.02
STOP_LOSS = 0.004

# ---------- TUS DATOS DE TELEGRAM ----------
TOKEN = "8912656548:AAGDmQBlsd2Q6tNqvANe1paWpuUlUF7AZV4"
CHAT_ID = "-1003578046864"

# ---------- FUNCIONES DEL MÉTODO ----------
def calcular_theta(precios):
    if isinstance(precios, pd.DataFrame):
        precios = precios.iloc[:, 0]
    log_ret = np.log(precios / precios.shift(1)).dropna()
    if len(log_ret) < 2:
        return 0.0
    pendiente = np.polyfit(range(len(log_ret)), log_ret, 1)[0]
    volatilidad = float(log_ret.std())
    return pendiente / volatilidad if volatilidad != 0 else 0.0

def entropia_shannon(retornos, bins=10):
    if isinstance(retornos, pd.DataFrame):
        retornos = retornos.iloc[:, 0]
    retornos = retornos.dropna()
    retornos = retornos[np.isfinite(retornos)]
    if len(retornos) < 2:
        return 0.0
    hist, _ = np.histogram(retornos, bins=bins, density=True)
    hist = hist[hist > 0]
    if len(hist) == 0:
        return 0.0
    e = -np.sum(hist * np.log(hist))
    return max(0.0, e)

def rentabilidad_geometrica(precios):
    if isinstance(precios, pd.DataFrame):
        precios = precios.iloc[:, 0]
    ret = precios.pct_change().dropna()
    if len(ret) == 0:
        return 0.0
    geom = (1 + ret).prod() ** (1/len(ret)) - 1
    return geom

def triangulo_rectangulo(precios, idx, error_max=0.01):
    if isinstance(precios, pd.DataFrame):
        precios = precios.iloc[:, 0]
    if idx < 3:
        return False
    p1 = (0, precios.iloc[idx-3])
    p2 = (1, precios.iloc[idx-2])
    p3 = (2, precios.iloc[idx-1])
    def angulo(a, b, c):
        ab = (b[0]-a[0], b[1]-a[1])
        cb = (b[0]-c[0], b[1]-c[1])
        dot = ab[0]*cb[0] + ab[1]*cb[1]
        norm = np.hypot(*ab) * np.hypot(*cb)
        if norm == 0:
            return 180.0
        cos = dot / norm
        cos = max(-1, min(1, cos))
        return np.arccos(cos) * 180.0 / np.pi
    ang = angulo(p1, p2, p3)
    return abs(ang - 90.0) < error_max

def senal_de_edi(df):
    if len(df) < 60:
        return "INSUFICIENTE", 0.0, 0.0, 0.0
    precios = df['Close']
    theta = calcular_theta(precios.tail(45))
    theta_hist = calcular_theta(precios.tail(90).head(45))
    theta_estable = abs(theta - theta_hist) < 0.001
    sh = entropia_shannon(precios.pct_change().tail(30))
    r_geom = rentabilidad_geometrica(precios.tail(30))
    tri_ok = triangulo_rectangulo(precios, len(precios)-1)
    if theta_estable and sh < 0.3 and tri_ok:
        if r_geom > 0:
            return "COMPRA", theta, sh, r_geom
        elif r_geom < 0:
            return "VENTA", theta, sh, r_geom
    return "ESPERA", theta, sh, r_geom

def cantidad_a_operar(capital, riesgo, stop_loss, precio):
    return (capital * riesgo) / stop_loss

def enviar_telegram(mensaje):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": CHAT_ID, "text": mensaje, "parse_mode": "Markdown"}, timeout=10)
    except Exception as e:
        print(f"Error al enviar: {e}")

# ---------- EJECUCIÓN ----------
print("📥 Descargando datos...")
df = yf.download(ACTIVO, period="14d", interval=TIMEFRAME, auto_adjust=False, progress=False)

if df.empty:
    print("❌ Error de descarga")
    exit()

df = df[['Close']].dropna()
if len(df) < 60:
    print(f"⚠️ Solo {len(df)} velas")
    exit()

senal, theta, sh, r_geom = senal_de_edi(df)
precio = df['Close'].iloc[-1]
if isinstance(precio, pd.Series):
    precio = float(precio.iloc[0])
else:
    precio = float(precio)

mensaje = f"📊 *SEÑAL DE EDI* – {datetime.now().strftime('%d/%m/%Y %H:%M UTC')}\n"
mensaje += f"Activo: {ACTIVO} ({TIMEFRAME})\n"
mensaje += f"*Señal:* {senal}\n"
mensaje += f"θ = {theta:.6f}\n"
mensaje += f"S_H = {sh:.6f}\n"
mensaje += f"Rentabilidad geom = {r_geom*100:.4f}%\n"
mensaje += f"Precio = {precio:.2f} USD\n"

if senal == "COMPRA":
    cant = cantidad_a_operar(CAPITAL, RIESGO, STOP_LOSS, precio)
    mensaje += f"\n💰 *COMPRA* {cant:.6f} unidades (~{cant*precio:.2f} USD)\n"
    mensaje += f"🛑 Stop: {precio*(1-STOP_LOSS):.2f}\n"
    mensaje += f"🎯 Take: {precio*(1+STOP_LOSS*1.5):.2f}"
elif senal == "VENTA":
    cant = cantidad_a_operar(CAPITAL, RIESGO, STOP_LOSS, precio)
    mensaje += f"\n🔻 *VENTA CORTO* {cant:.6f} unidades\n"
    mensaje += f"🛑 Stop: {precio*(1+STOP_LOSS):.2f}\n"
    mensaje += f"🎯 Take: {precio*(1-STOP_LOSS*1.5):.2f}"
else:
    mensaje += "\n⏸️ *No operar.* Esperar siguiente vela."

enviar_telegram(mensaje)
print(mensaje)
print("\n✅ Señal enviada a trading_SH-Entropy.")
  
