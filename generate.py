#!/usr/bin/env python3
"""Genera tiempo.png (758x1024, escala de grises) para un Kindle Paperwhite 2.

Datos: Open-Meteo (sin clave). Uso:
    python3 generate.py            # datos reales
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
W, H = 758, 1024          # pantalla del Paperwhite 2
S = 2                      # se dibuja al doble y se reduce (suaviza bordes)

NEGRO, GRIS_OSC, GRIS, GRIS_CLARO, BLANCO = 0, 70, 140, 210, 255

FUENTE_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FUENTE_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

# Códigos WMO -> (texto, tipo de icono)
WMO = {
    0: ("Despejado", "sol"),
    1: ("Casi despejado", "sol"),
    2: ("Parcialmente nublado", "solnube"),
    3: ("Nublado", "nube"),
    45: ("Niebla", "niebla"),
    48: ("Niebla helada", "niebla"),
    51: ("Llovizna ligera", "lluvia"),
    53: ("Llovizna", "lluvia"),
    55: ("Llovizna intensa", "lluvia"),
    56: ("Llovizna helada", "lluvia"),
    57: ("Llovizna helada", "lluvia"),
    61: ("Lluvia ligera", "lluvia"),
    63: ("Lluvia", "lluvia"),
    65: ("Lluvia fuerte", "lluvia"),
    66: ("Lluvia helada", "lluvia"),
    67: ("Lluvia helada", "lluvia"),
    71: ("Nieve ligera", "nieve"),
    73: ("Nieve", "nieve"),
    75: ("Nieve fuerte", "nieve"),
    77: ("Granizo fino", "nieve"),
    80: ("Chubascos", "lluvia"),
    81: ("Chubascos", "lluvia"),
    82: ("Chubascos fuertes", "lluvia"),
    85: ("Chubascos de nieve", "nieve"),
    86: ("Chubascos de nieve", "nieve"),
    95: ("Tormenta", "tormenta"),
    96: ("Tormenta con granizo", "tormenta"),
    99: ("Tormenta con granizo", "tormenta"),
}


def wmo(code):
    return WMO.get(int(code), ("Sin datos", "nube"))


# ------------------------------------------------------------------ datos
def datos_reales():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LAT}&longitude={LON}"
        "&current=temperature_2m,weather_code,wind_speed_10m"
        "&hourly=temperature_2m,weather_code,precipitation_probability"
        "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max"
        f"&forecast_days=2&timezone={TZ.replace('/', '%2F')}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "kindle-tiempo"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def datos_demo():
    base = datetime(2026, 12, 19, 17, 0)
    horas = [f"2026-12-{19 + (h // 24):02d}T{h % 24:02d}:00" for h in range(48)]
    return {
        "current": {"time": base.strftime("%Y-%m-%dT%H:%M"), "temperature_2m": 18.4,
                    "weather_code": 2, "wind_speed_10m": 21.3},
        "hourly": {"time": horas,
                   "temperature_2m": [14 + 5 * math.sin((h - 9) / 24 * 2 * math.pi) for h in range(48)],
                   "weather_code": [2, 2, 3, 3, 61, 61, 3, 2] * 6,
                   "precipitation_probability": [10 * (h % 7) for h in range(48)]},
        "daily": {"temperature_2m_max": [19.6, 18.0], "temperature_2m_min": [11.8, 12.4],
                  "precipitation_probability_max": [35, 60]},
    }


# ------------------------------------------------------------------ dibujo
def fuente(ruta, tam):
    return ImageFont.truetype(ruta, int(tam * S))


def texto(d, xy, t, f, relleno=NEGRO, ancla="la", espaciado=0):
    """Texto con coordenadas en px 1x. espaciado = tracking en px 1x."""
    x, y = xy[0] * S, xy[1] * S
    if espaciado:
        total = sum(d.textlength(c, font=f) + espaciado * S for c in t) - espaciado * S
        if ancla[0] == "m":
            x -= total / 2
        elif ancla[0] == "r":
            x -= total
        for c in t:
            d.text((x, y), c, font=f, fill=relleno, anchor="l" + ancla[1])
            x += d.textlength(c, font=f) + espaciado * S
    else:
        d.text((x, y), t, font=f, fill=relleno, anchor=ancla)


def linea(d, x1, y1, x2, y2, grosor=2, color=NEGRO):
    d.line([x1 * S, y1 * S, x2 * S, y2 * S], fill=color, width=int(grosor * S))


def nube(d, cx, cy, r, color=NEGRO, relleno=BLANCO, halo=False):
    """Nube hecha con círculos y una base plana. (cx, cy) = centro; r = escala."""
    def circ(x, y, rad):
        d.ellipse([(x - rad) * S, (y - rad) * S, (x + rad) * S, (y + rad) * S], fill=color)
    partes = [(-0.45, 0.10, 0.38), (0.0, -0.18, 0.50), (0.48, 0.12, 0.36)]
    if halo:
        h = 0.14 * r
        for ox, oy, rr in partes:
            x, y, rad = cx + ox * r, cy + oy * r, rr * r + h
            d.ellipse([(x - rad) * S, (y - rad) * S, (x + rad) * S, (y + rad) * S], fill=BLANCO)
        d.rectangle([(cx - 0.45 * r) * S, (cy + 0.10 * r) * S, (cx + 0.48 * r) * S, (cy + 0.48 * r + h) * S], fill=BLANCO)
    for ox, oy, rr in partes:
        circ(cx + ox * r, cy + oy * r, rr * r)
    d.rectangle([(cx - 0.45 * r) * S, (cy + 0.10 * r) * S, (cx + 0.48 * r) * S, (cy + 0.48 * r) * S], fill=color)
    circ(cx - 0.45 * r, cy + 0.10 * r + 0.0, 0.38 * r)
    # interior blanco para dar efecto de línea
    g = 0.12 * r
    for ox, oy, rr in partes:
        x, y, rad = cx + ox * r, cy + oy * r, rr * r - g
        d.ellipse([(x - rad) * S, (y - rad) * S, (x + rad) * S, (y + rad) * S], fill=relleno)
    d.rectangle([(cx - 0.45 * r) * S, (cy + 0.10 * r) * S, (cx + 0.48 * r) * S, (cy + 0.48 * r - g) * S], fill=relleno)


def sol(d, cx, cy, r, color=NEGRO):
    rad = r * 0.42
    d.ellipse([(cx - rad) * S, (cy - rad) * S, (cx + rad) * S, (cy + rad) * S], fill=color)
    for i in range(8):
        a = i * math.pi / 4
        linea(d, cx + math.cos(a) * r * 0.62, cy + math.sin(a) * r * 0.62,
              cx + math.cos(a) * r * 0.92, cy + math.sin(a) * r * 0.92, grosor=max(2, r * 0.07), color=color)


def icono(d, tipo, cx, cy, r):
    if tipo == "sol":
        sol(d, cx, cy, r)
    elif tipo == "solnube":
        sol(d, cx - r * 0.28, cy - r * 0.30, r * 0.78)
        nube(d, cx + r * 0.12, cy + r * 0.18, r * 0.78, halo=True)
    elif tipo == "nube":
        nube(d, cx, cy, r * 0.95)
    elif tipo == "niebla":
        for i in range(4):
            y = cy - r * 0.45 + i * r * 0.30
            linea(d, cx - r * 0.8, y, cx + r * 0.8, y, grosor=max(2, r * 0.09))
    elif tipo == "lluvia":
        nube(d, cx, cy - r * 0.15, r * 0.9)
        for i in range(3):
            x = cx - r * 0.45 + i * r * 0.45
            linea(d, x, cy + r * 0.50, x - r * 0.14, cy + r * 0.88, grosor=max(2, r * 0.09))
    elif tipo == "nieve":
        nube(d, cx, cy - r * 0.15, r * 0.9)
        for i in range(3):
            x = cx - r * 0.45 + i * r * 0.45
            rad = r * 0.07
            d.ellipse([(x - rad) * S, (cy + r * 0.68 - rad) * S, (x + rad) * S, (cy + r * 0.68 + rad) * S], fill=NEGRO)
    elif tipo == "tormenta":
        nube(d, cx, cy - r * 0.2, r * 0.9)
        pts = [(cx + r * 0.05, cy + r * 0.30), (cx - r * 0.20, cy + r * 0.62),
               (cx, cy + r * 0.62), (cx - r * 0.15, cy + r * 0.95)]
        d.line([(x * S, y * S) for x, y in pts], fill=NEGRO, width=int(max(3, r * 0.11) * S), joint="curve")


def construir(datos):
    img = Image.new("L", (W * S, H * S), BLANCO)
    d = ImageDraw.Draw(img)

    actual = datos["current"]
    ahora = datetime.strptime(actual["time"], "%Y-%m-%dT%H:%M")
    temp = round(actual["temperature_2m"])
    desc, tipo = wmo(actual["weather_code"])
    viento = round(actual["wind_speed_10m"])
    tmax = round(datos["daily"]["temperature_2m_max"][0])
    tmin = round(datos["daily"]["temperature_2m_min"][0])
    lluvia = datos["daily"]["precipitation_probability_max"][0]

    # --- cabecera
    texto(d, (48, 70), CIUDAD, fuente(FUENTE_B, 30), ancla="lm", espaciado=7)
    fecha = f"{DIAS[ahora.weekday()]} {ahora.day} {MESES[ahora.month - 1]}"
    texto(d, (W - 48, 70), fecha.upper(), fuente(FUENTE_R, 24), GRIS_OSC, ancla="rm", espaciado=3)
    linea(d, 48, 104, W - 48, 104, grosor=4)

    # --- bloque central: temperatura + icono
    texto(d, (36, 360), f"{temp}", fuente(FUENTE_B, 330), ancla="ls")
    ancho_num = d.textlength(f"{temp}", font=fuente(FUENTE_B, 330)) / S
    texto(d, (36 + ancho_num + 4, 175), "°", fuente(FUENTE_B, 130), ancla="lm")
    icono(d, tipo, W - 112, 300, 92)

    texto(d, (48, 425), desc, fuente(FUENTE_B, 44), ancla="lm")

    # --- datos secundarios
    y0 = 500
    linea(d, 48, y0 - 28, W - 48, y0 - 28, grosor=2, color=GRIS)
    columnas = [("MÁX / MÍN", f"{tmax}° / {tmin}°"), ("VIENTO", f"{viento} km/h"), ("LLUVIA", f"{int(lluvia)} %")]
    ancho_col = (W - 96) / 3
    for i, (etq, val) in enumerate(columnas):
        x = 48 + i * ancho_col
        texto(d, (x, y0 + 4), etq, fuente(FUENTE_R, 19), GRIS_OSC, ancla="lm", espaciado=2)
        texto(d, (x, y0 + 46), val, fuente(FUENTE_B, 34), ancla="lm")
    linea(d, 48, y0 + 92, W - 48, y0 + 92, grosor=2, color=GRIS)

    # --- próximas horas (cada 3 h)
    horas = datos["hourly"]["time"]
    idx = horas.index(ahora.strftime("%Y-%m-%dT%H:00")) if ahora.strftime("%Y-%m-%dT%H:00") in horas else 0
    texto(d, (48, 640), "PRÓXIMAS HORAS", fuente(FUENTE_R, 19), GRIS_OSC, ancla="lm", espaciado=3)
    n = 5
    ancho = (W - 96) / n
    for k in range(n):
        j = idx + 3 * (k + 1)
        if j >= len(horas):
            break
        cx = 48 + ancho * k + ancho / 2
        hh = horas[j][11:13]
        t = round(datos["hourly"]["temperature_2m"][j])
        _, tp = wmo(datos["hourly"]["weather_code"][j])
        pp = datos["hourly"]["precipitation_probability"][j]
        texto(d, (cx, 700), f"{hh}h", fuente(FUENTE_B, 28), ancla="mm")
        icono(d, tp, cx, 790, 46)
        texto(d, (cx, 868), f"{t}°", fuente(FUENTE_B, 40), ancla="mm")
        texto(d, (cx, 910), f"{int(pp)}%", fuente(FUENTE_R, 22), GRIS_OSC, ancla="mm")

    # --- pie
    linea(d, 48, 950, W - 48, 950, grosor=2, color=GRIS)
    texto(d, (48, 984), f"Actualizado {ahora.strftime('%H:%M')}", fuente(FUENTE_R, 22), GRIS_OSC, ancla="lm")
    texto(d, (W - 48, 984), "open-meteo.com", fuente(FUENTE_R, 22), GRIS, ancla="rm")

    return img.resize((W, H), Image.LANCZOS)


def main():
    demo = "--demo" in sys.argv
    datos = datos_demo() if demo else datos_reales()
    img = construir(datos).convert("L")
    salida = os.path.join("public", "tiempo.png")
    os.makedirs("public", exist_ok=True)
    img.save(salida)            # PNG de 8 bits, escala de grises, sin transparencia
    print(f"OK: {salida} {img.size} modo {img.mode}")


if __name__ == "__main__":
    main()
