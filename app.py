import os
import math
import pandas as pd
import numpy as np
from scipy import stats
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PATH_MUESTRA = os.path.join(BASE_DIR, "data", "datosproba.xlsx")
PATH_MEXICO = os.path.join(BASE_DIR, "data", "Datos_Proyecto_COVID19_Mexico_ESCOM.xlsx")

def cargar_datos():
    xls_m = pd.ExcelFile(PATH_MUESTRA)
    df_m = pd.read_excel(PATH_MUESTRA, sheet_name=xls_m.sheet_names[0])
    df_m["Duracion_Horas"] = df_m["Duracion_Dias"] * 24.0

    # Leer hoja 01 de México (32 entidades federativas, filas 3 a 34 con header en fila 2)
    df_raw_mx = pd.read_excel(PATH_MEXICO, sheet_name="01_Mexico_ESAVI_32_Estados", header=2)
    df_estados = df_raw_mx.iloc[:32].copy()
    df_estados.columns = [
        "Clave", "Entidad", "NG_Hombres", "NG_Mujeres", "NG_Total",
        "Tasa_NG", "G_Hombres", "G_Mujeres", "G_Total",
        "Tasa_G", "Total_ESAVI", "Tasa_Total", "Pct_Graves"
    ]
    for col in ["NG_Hombres", "NG_Mujeres", "Tasa_NG", "G_Hombres", "G_Mujeres", "Tasa_G"]:
        df_estados[col] = pd.to_numeric(df_estados[col], errors="coerce")
    df_estados["NG_Total"] = df_estados["NG_Hombres"] + df_estados["NG_Mujeres"]
    df_estados["G_Total"] = df_estados["G_Hombres"] + df_estados["G_Mujeres"]
    df_estados["Total_ESAVI"] = df_estados["NG_Total"] + df_estados["G_Total"]
    return df_m, df_estados

DF_MUESTRA, DF_ESTADOS = cargar_datos()

def calcular_estadisticos(series):
    s = series.dropna().astype(float)
    n = int(len(s))
    if n == 0:
        return {}
    media = float(s.mean())
    mediana = float(s.median())
    modas = [float(m) if float(m) % 1 != 0 else int(m) for m in s.mode().tolist()]
    moda_str = ", ".join(map(str, modas)) + (" (multimodal)" if len(modas) > 1 else "")
    var_s = float(s.var(ddof=1)) if n > 1 else 0.0
    std_s = float(s.std(ddof=1)) if n > 1 else 0.0
    min_v = float(s.min())
    max_v = float(s.max())

    # Histograma / Frecuencias para grafica
    counts = s.value_counts().sort_index()
    labels = [str(int(k)) if float(k).is_integer() else str(round(float(k), 2)) for k in counts.index]
    values = [int(v) for v in counts.values]

    return {
        "n": n,
        "media": round(media, 4),
        "mediana": round(mediana, 4),
        "moda": moda_str,
        "varianza": round(var_s, 4),
        "desv_est": round(std_s, 4),
        "min": round(min_v, 2),
        "max": round(max_v, 2),
        "chart_labels": labels,
        "chart_values": values,
    }

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/mtc", methods=["GET"])
def api_mtc():
    grupo = request.args.get("grupo", "Todos")
    variable = request.args.get("variable", "Duracion_Horas")

    columnas_validas = {
        "Edad": "Edad (años)",
        "Dosis_Recibidas": "Dosis Recibidas",
        "Num_Sintomas": "No. de Síntomas",
        "Duracion_Dias": "Duración (días)",
        "Duracion_Horas": "Duración (horas)",
    }
    if variable not in columnas_validas:
        variable = "Duracion_Horas"

    if grupo == "Estudiante ISC":
        df_sub = DF_MUESTRA[DF_MUESTRA["Grupo"] == "Estudiante ISC"]
    elif grupo == "Familiar":
        df_sub = DF_MUESTRA[DF_MUESTRA["Grupo"] == "Familiar"]
    else:
        df_sub = DF_MUESTRA

    stats_res = calcular_estadisticos(df_sub[variable])
    stats_res["grupo"] = grupo
    stats_res["variable_label"] = columnas_validas[variable]

    # También calcular las 5 variables en tabla resumen para el grupo elegido
    tabla = []
    for col_key, col_lbl in columnas_validas.items():
        st = calcular_estadisticos(df_sub[col_key])
        st["variable"] = col_lbl
        tabla.append(st)

    stats_res["tabla"] = tabla
    return jsonify(stats_res)

@app.route("/api/agregar", methods=["POST"])
def api_agregar():
    global DF_MUESTRA
    data = request.get_json(force=True)
    grupo = data.get("grupo", "Estudiante ISC")
    edad = int(data.get("edad", 20))
    sexo = data.get("sexo", "H")
    vacuna = data.get("vacuna", "Pfizer-BioNTech")
    dosis = int(data.get("dosis", 2))
    num_sintomas = int(data.get("num_sintomas", 2))
    duracion_dias = float(data.get("duracion_dias", 2.0))

    nuevo_id = int(DF_MUESTRA["ID"].max()) + 1
    presento = "Si" if num_sintomas > 0 else "No"
    intensidad = "Ninguna" if num_sintomas == 0 else ("Leve" if num_sintomas <= 2 else ("Moderada" if num_sintomas <= 4 else "Intensa"))

    nueva_fila = pd.DataFrame([{
        "ID": nuevo_id,
        "Grupo": grupo,
        "Edad": edad,
        "Sexo": sexo,
        "Vacuna_Principal": vacuna,
        "Dosis_Recibidas": dosis,
        "Presento_Sintomas_11d": presento,
        "Num_Sintomas": num_sintomas,
        "Sintomas_Reportados": "Registro en vivo",
        "Inicio_Sintomas": "No aplica" if num_sintomas == 0 else "Dias 1-3",
        "Intensidad": intensidad,
        "Duracion_Dias": duracion_dias,
        "Atencion_Medica": "Ninguna",
        "Duracion_Horas": duracion_dias * 24.0
    }])

    DF_MUESTRA = pd.concat([DF_MUESTRA, nueva_fila], ignore_index=True)
    return jsonify({"ok": True, "nuevo_total": int(len(DF_MUESTRA)), "id": nuevo_id})

@app.route("/api/reset", methods=["POST"])
def api_reset():
    global DF_MUESTRA, DF_ESTADOS
    DF_MUESTRA, DF_ESTADOS = cargar_datos()
    return jsonify({"ok": True, "total": int(len(DF_MUESTRA))})

@app.route("/api/ic", methods=["GET"])
def api_ic():
    grupo = request.args.get("grupo", "Todos")
    variable = request.args.get("variable", "Duracion_Horas")
    confianza = float(request.args.get("confianza", 0.95))

    if grupo == "Estudiante ISC":
        df_sub = DF_MUESTRA[DF_MUESTRA["Grupo"] == "Estudiante ISC"]
    elif grupo == "Familiar":
        df_sub = DF_MUESTRA[DF_MUESTRA["Grupo"] == "Familiar"]
    else:
        df_sub = DF_MUESTRA

    s = df_sub[variable].dropna().astype(float)
    n = len(s)
    x_bar = float(s.mean())
    std_s = float(s.std(ddof=1))
    alpha = 1.0 - confianza
    t_crit = float(stats.t.ppf(1.0 - alpha / 2.0, df=n - 1))
    margen_error = t_crit * (std_s / math.sqrt(n))

    return jsonify({
        "n": n,
        "media": round(x_bar, 4),
        "desv_est": round(std_s, 4),
        "confianza_pct": int(round(confianza * 100)),
        "gl": n - 1,
        "t_crit": round(t_crit, 4),
        "margen_error": round(margen_error, 4),
        "lim_inf": round(x_bar - margen_error, 4),
        "lim_sup": round(x_bar + margen_error, 4),
    })

@app.route("/api/distribuciones", methods=["GET"])
def api_distribuciones():
    # 1. Binomial (Muestra ESCOM: tasa empírica p de presentar >=1 síntoma por vacuna o general)
    vacuna = request.args.get("vacuna", "Todas")
    n_ensayos = int(request.args.get("n_ensayos", 20))
    k_exitos = int(request.args.get("k_exitos", 15))

    if vacuna != "Todas" and vacuna in DF_MUESTRA["Vacuna_Principal"].values:
        sub_v = DF_MUESTRA[DF_MUESTRA["Vacuna_Principal"] == vacuna]
    else:
        sub_v = DF_MUESTRA
        vacuna = "Todas"

    p_emp = float((sub_v["Presento_Sintomas_11d"] == "Si").mean())
    k_exitos = max(0, min(k_exitos, n_ensayos))
    prob_binom_exacta = float(stats.binom.pmf(k_exitos, n_ensayos, p_emp))
    prob_binom_acum = float(stats.binom.cdf(k_exitos, n_ensayos, p_emp))
    esp_binom = n_ensayos * p_emp
    var_binom = n_ensayos * p_emp * (1.0 - p_emp)

    binom_labels = list(range(0, n_ensayos + 1))
    binom_probs = [round(float(stats.binom.pmf(i, n_ensayos, p_emp)), 5) for i in binom_labels]

    # 2. Poisson (Datos México: tasa ESAVI graves por cada 100,000 dosis aplicadas)
    # En 211,743,750 dosis: 1,293 notificados (lambda = 0.6106 por 100k) y 209 confirmados A1 (lambda = 0.0987 por 100k)
    tipo_poisson = request.args.get("tipo_poisson", "notificados")
    lotes_100k = float(request.args.get("lotes_100k", 5.0))  # ej. 500,000 dosis = 5 lotes de 100k
    k_pois = int(request.args.get("k_pois", 3))

    tasa_base = 0.6106 if tipo_poisson == "notificados" else 0.0987
    lam = tasa_base * lotes_100k
    prob_pois_exacta = float(stats.poisson.pmf(k_pois, lam))
    prob_pois_acum = float(stats.poisson.cdf(k_pois, lam))

    max_k_p = max(12, int(lam + 4 * math.sqrt(max(lam, 1))))
    pois_labels = list(range(0, max_k_p + 1))
    pois_probs = [round(float(stats.poisson.pmf(i, lam)), 5) for i in pois_labels]

    # 3. Normal / Poblacional México (N = 32 estados, Tasa ESAVI No Grave por 1,000 dosis)
    x_eval = float(request.args.get("x_eval", 0.384))  # default CDMX = 0.384
    mu_mx = float(DF_ESTADOS["Tasa_NG"].mean())
    sigma_mx = float(DF_ESTADOS["Tasa_NG"].std(ddof=0))
    var_pob_mx = float(DF_ESTADOS["Tasa_NG"].var(ddof=0))
    z_score = (x_eval - mu_mx) / sigma_mx
    prob_menor_z = float(stats.norm.cdf(z_score))

    return jsonify({
        "binomial": {
            "vacuna": vacuna,
            "p": round(p_emp, 4),
            "n": n_ensayos,
            "k": k_exitos,
            "prob_exacta": round(prob_binom_exacta, 5),
            "prob_acum": round(prob_binom_acum, 5),
            "esperanza": round(esp_binom, 2),
            "varianza": round(var_binom, 4),
            "labels": binom_labels,
            "probs": binom_probs,
        },
        "poisson": {
            "tipo": tipo_poisson,
            "lambda": round(lam, 4),
            "k": k_pois,
            "prob_exacta": round(prob_pois_exacta, 5),
            "prob_acum": round(prob_pois_acum, 5),
            "labels": pois_labels,
            "probs": pois_probs,
        },
        "normal_mexico": {
            "mu": round(mu_mx, 4),
            "sigma": round(sigma_mx, 4),
            "varianza_pob": round(var_pob_mx, 6),
            "x_eval": round(x_eval, 4),
            "z": round(z_score, 4),
            "prob_menor": round(prob_menor_z, 4),
            "prob_mayor": round(1.0 - prob_menor_z, 4),
        }
    })

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
