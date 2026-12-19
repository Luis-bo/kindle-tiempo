#!/usr/bin/env python3
"""Genera public/tiempo.png (758 x 1024, grises) para el Kindle Paperwhite 2.

    python3 generate.py            # datos reales de Open-Meteo
    python3 generate.py --demo     # datos de ejemplo (sin red)
"""
import json
import math
import os
import sys
import urllib.request
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont

# ------------------------------------------------------------------ ajustes
CIUDAD = "ESTEPONA"
LAT, LON = 36.4256, -5.1459
TZ = "Europe/Madrid"
W, H = 758, 1024
S = 2                       # se dibuja al doble y se reduce
NEGRO, GRIS_OSC, GRIS, GRIS_CLARO, BLANCO = 0, 70, 140, 170, 255
AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTE = os.path.join(AQUI, "fonts", "Jost.ttf")
DIAS_CORTO = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
PUNTOS = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"]

WMO = {
    0: ("Despejado", "sol"), 1: ("Casi despejado", "sol"),
    2: ("Parcialmente nublado", "solnube"), 3: ("Nublado", "nube"),
    45: ("Niebla", "niebla"), 48: ("Niebla helada", "niebla"),
    51: ("Llovizna ligera", "lluvia"), 53: ("Llovizna", "lluvia"), 55: ("Llovizna intensa", "lluvia"),
    56: ("Llovizna helada", "lluvia"), 57: ("Llovizna helada", "lluvia"),
    61: ("Lluvia ligera", "lluvia"), 63: ("Lluvia", "lluvia"), 65: ("Lluvia fuerte", "lluvia"),
    66: ("Lluvia helada", "lluvia"), 67: ("Lluvia helada", "lluvia"),
    71: ("Nieve ligera", "nieve"), 73: ("Nieve", "nieve"), 75: ("Nieve fuerte", "nieve"),
    77: ("Granizo fino", "nieve"), 80: ("Chubascos", "lluvia"), 81: ("Chubascos", "lluvia"),
    82: ("Chubascos fuertes", "lluvia"), 85: ("Chubascos de nieve", "nieve"),
    86: ("Chubascos de nieve", "nieve"), 95: ("Tormenta", "tormenta"),
    96: ("Tormenta con granizo", "tormenta"), 99: ("Tormenta con granizo", "tormenta"),
}


def wmo(code):
    return WMO.get(int(code), ("Sin datos", "nube"))


def datos_reales():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LAT}&longitude={LON}"
        "&current=temperature_2m,apparent_temperature,relative_humidity_2m,"
        "weather_code,wind_speed_10m,wind_direction_10m"
        "&hourly=temperature_2m,weather_code,precipitation_probability"
        "&daily=weather_code,temperature_2m_max,temperature_2m_min,"
        "precipitation_probability_max,sunrise,sunset"
        f"&forecast_days=8&timezone={TZ.replace('/', '%2F')}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "kindle-tiempo"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def datos_demo():
    horas = []
    for dia in range(8):
        for h in range(24):
            horas.append(f"2026-12-{19 + dia:02d}T{h:02d}:00")
    return {
        "current": {"time": "2026-12-19T18:00", "temperature_2m": 18.4, "apparent_temperature": 17.1,
                    "relative_humidity_2m": 68, "weather_code": 2, "wind_speed_10m": 21.3,
                    "wind_direction_10m": 250},
        "hourly": {"time": horas,
                   "temperature_2m": [14.5 + 4.5 * math.sin((i % 24 - 9) / 24 * 2 * math.pi) for i in range(len(horas))],
                   "weather_code": [2, 2, 3, 3, 61, 61, 3, 2] * 24,
                   "precipitation_probability": [max(0, (i * 13) % 90 - 25) for i in range(len(horas))]},
        "daily": {"time": [f"2026-12-{19 + d:02d}" for d in range(8)],
                  "weather_code": [2, 61, 3, 0, 1, 63, 3, 95],
                  "temperature_2m_max": [19.6, 18.0, 17.4, 20.1, 21.0, 16.2, 15.8, 14.9],
                  "temperature_2m_min": [11.8, 12.4, 10.9, 9.8, 10.2, 11.5, 9.1, 8.7],
                  "precipitation_probability_max": [35, 80, 20, 0, 5, 90, 40, 70],
                  "sunrise": [f"2026-12-{19 + d:02d}T08:18" for d in range(8)],
                  "sunset": [f"2026-12-{19 + d:02d}T18:04" for d in range(8)]},
    }


_cache = {}


def fuente(tam, peso=500):
    clave = (round(tam * S), peso)
    if clave not in _cache:
        f = ImageFont.truetype(FUENTE, clave[0])
        f.set_variation_by_axes([peso])
        _cache[clave] = f
    return _cache[clave]


def texto(d, x, y, t, tam, peso=500, relleno=NEGRO, ancla="la", tracking=0):
    f = fuente(tam, peso)
    x, y = x * S, y * S
    if tracking:
        total = sum(d.textlength(c, font=f) + tracking * S for c in t) - tracking * S
        if ancla[0] == "m":
            x -= total / 2
        elif ancla[0] == "r":
            x -= total
        for c in t:
            d.text((x, y), c, font=f, fill=relleno, anchor="l" + ancla[1])
            x += d.textlength(c, font=f) + tracking * S
    else:
        d.text((x, y), t, font=f, fill=relleno, anchor=ancla)


def ancho(t, tam, peso=500):
    return fuente(tam, peso).getlength(t) / S


def linea(d, x1, y1, x2, y2, g=2, c=NEGRO):
    d.line([x1 * S, y1 * S, x2 * S, y2 * S], fill=c, width=int(g * S))


def circulo(d, cx, cy, r, c=NEGRO):
    d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=c)


def circ_borde(d, cx, cy, r, t):
    d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], outline=NEGRO, width=max(1, int(t * S)))


def nube_fina(d, cx, cy, r, t=3, halo=False):
    partes = [(-0.45, 0.10, 0.38), (0.0, -0.18, 0.50), (0.48, 0.12, 0.36)]
    def disco(x, y, rad, c):
        d.ellipse([(x - rad) * S, (y - rad) * S, (x + rad) * S, (y + rad) * S], fill=c)
    if halo:
        h = t * 2.4
        for ox, oy, rr in partes:
            disco(cx + ox * r, cy + oy * r, rr * r + h, BLANCO)
        d.rectangle([(cx - 0.45 * r) * S, (cy + 0.10 * r) * S, (cx + 0.48 * r) * S, (cy + 0.48 * r + h) * S], fill=BLANCO)
    for ox, oy, rr in partes:
        disco(cx + ox * r, cy + oy * r, rr * r, NEGRO)
    d.rectangle([(cx - 0.45 * r) * S, (cy + 0.10 * r) * S, (cx + 0.48 * r) * S, (cy + 0.48 * r) * S], fill=NEGRO)
    for ox, oy, rr in partes:
        disco(cx + ox * r, cy + oy * r, rr * r - t, BLANCO)
    d.rectangle([(cx - 0.45 * r) * S, (cy + 0.10 * r) * S, (cx + 0.48 * r) * S, (cy + 0.48 * r - t) * S], fill=BLANCO)


def sol_fino(d, cx, cy, r, t=3):
    circ_borde(d, cx, cy, r * 0.40, t)
    for i in range(8):
        a = i * math.pi / 4
        linea(d, cx + math.cos(a) * r * 0.62, cy + math.sin(a) * r * 0.62,
                 cx + math.cos(a) * r * 0.90, cy + math.sin(a) * r * 0.90, g=t)


def icono_fino(d, tipo, cx, cy, r, t=3):
    if tipo == "sol":
        sol_fino(d, cx, cy, r, t)
    elif tipo == "solnube":
        sol_fino(d, cx - r * 0.30, cy - r * 0.32, r * 0.80, t)
        nube_fina(d, cx + r * 0.12, cy + r * 0.20, r * 0.80, t, halo=True)
    elif tipo == "nube":
        nube_fina(d, cx, cy, r * 0.98, t)
    elif tipo == "niebla":
        for i in range(4):
            y = cy - r * 0.45 + i * r * 0.30
            linea(d, cx - r * 0.8, y, cx + r * 0.8, y, g=t)
    elif tipo == "lluvia":
        nube_fina(d, cx, cy - r * 0.15, r * 0.92, t)
        for i in range(3):
            x = cx - r * 0.45 + i * r * 0.45
            linea(d, x, cy + r * 0.52, x - r * 0.14, cy + r * 0.90, g=t)
    elif tipo == "nieve":
        nube_fina(d, cx, cy - r * 0.15, r * 0.92, t)
        for i in range(3):
            circulo(d, cx - r * 0.45 + i * r * 0.45, cy + r * 0.70, t * 0.9)
    elif tipo == "tormenta":
        nube_fina(d, cx, cy - r * 0.2, r * 0.92, t)
        pts = [(cx + r * 0.05, cy + r * 0.30), (cx - r * 0.20, cy + r * 0.62), (cx, cy + r * 0.62), (cx - r * 0.15, cy + r * 0.95)]
        d.line([(x * S, y * S) for x, y in pts], fill=NEGRO, width=int(t * S), joint="curve")


def construir(datos):
    img = Image.new("L", (W * S, H * S), BLANCO)
    d = ImageDraw.Draw(img)

    actual = datos["current"]
    ahora = datetime.strptime(actual["time"], "%Y-%m-%dT%H:%M")
    temp = round(actual["temperature_2m"])
    desc, _ = wmo(actual["weather_code"])
    dia = datos["daily"]

    cx = W / 2
    sens = round(actual["apparent_temperature"])
    hum = round(actual["relative_humidity_2m"])
    viento = round(actual["wind_speed_10m"])
    punto = PUNTOS[int((actual["wind_direction_10m"] + 22.5) % 360 // 45)]
    amanecer = dia["sunrise"][0][11:16]
    atardecer = dia["sunset"][0][11:16]

    # ciudad y filete
    texto(d, cx, 120, CIUDAD, 34, 400, GRIS_OSC, ancla="mm", tracking=9)
    linea(d, cx - 62, 190, cx + 62, 190, g=2, c=195)

    # temperatura enorme y fina, con el circulito de grados
    tam = 290
    ancho_n = ancho(f"{temp}", tam, 300)
    x0 = cx - ancho_n / 2 - 8
    texto(d, x0, 458, f"{temp}", tam, 300, NEGRO, ancla="ls")
    circ_borde(d, x0 + ancho_n + 24, 270, 12, 2.5)

    # descripcion, sensacion termica y filete
    texto(d, cx, 520, desc.upper(), 27, 400, GRIS_OSC, ancla="mm", tracking=6)
    texto(d, cx, 560, f"sensación térmica {sens}°", 22, 300, NEGRO, ancla="mm", tracking=1)
    linea(d, cx - 62, 623, cx + 62, 623, g=2, c=195)

    # fila de datos: amanecer, atardecer, viento, humedad
    ancho_c = (W - 80) / 4
    lluvia = int(dia["precipitation_probability_max"][0] or 0)
    stats = [("LLUVIA", f"{lluvia} %"), (f"VIENTO {punto}", f"{viento} km/h"),
             ("HUMEDAD", f"{hum} %"), ("ATARDECER", atardecer)]
    ancho_c = (W - 80) / 4
    ajuste_sep = [-12, 0, 0]        # desplazamiento (px) de cada separador; el 1o un poco a la izquierda
    for i, (etq, val) in enumerate(stats):
        x = 40 + ancho_c * (i + 0.5)
        texto(d, x, 674, etq, 16, 400, GRIS_OSC, ancla="mm", tracking=3)
        texto(d, x, 712, val, 29, 400, NEGRO, ancla="mm")
        if i:
            xs = 40 + ancho_c * i + ajuste_sep[i - 1]
            linea(d, xs, 660, xs, 726, g=1.5, c=GRIS_CLARO)
    linea(d, 40, 766, W - 40, 766, g=1.5, c=GRIS_CLARO)

    # cinco columnas: hoy y los cuatro dias siguientes
    n = 5
    ancho_d = (W - 80) / n
    for k in range(n):
        x = 40 + ancho_d * (k + 0.5)
        if k == 0:
            etiqueta = "HOY"
        else:
            f = datetime.strptime(dia["time"][k], "%Y-%m-%d")
            etiqueta = DIAS_CORTO[f.weekday()].upper()
        texto(d, x, 815, etiqueta, 20, 400, GRIS_OSC, ancla="mm", tracking=4)
        _, tp = wmo(dia["weather_code"][k])
        icono_fino(d, tp, x, 890, 38, t=3)
        tmax = round(dia["temperature_2m_max"][k])
        tmin = round(dia["temperature_2m_min"][k])
        texto(d, x - 10, 972, f"{tmax}°", 28, 300, NEGRO, ancla="rm")
        linea(d, x, 956, x, 988, g=1.5, c=GRIS_CLARO)
        texto(d, x + 10, 972, f"{tmin}°", 28, 300, GRIS_OSC, ancla="lm")

    # hora de actualizacion
    texto(d, cx, 38, f"actualizado {ahora.strftime('%H:%M')}", 16, 400, GRIS, ancla="mm", tracking=1)

    return img.resize((W, H), Image.LANCZOS)


def main():
    datos = datos_demo() if "--demo" in sys.argv else datos_reales()
    img = construir(datos).convert("L")
    os.makedirs("public", exist_ok=True)
    img.save("public/tiempo.png")
    print(f"OK: public/tiempo.png {img.size} {img.mode}")


if __name__ == "__main__":
    main()
