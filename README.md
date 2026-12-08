# Proyecto Probabilidad y Estadística — ESCOM (IPN) | Grupo 4CM5
Aplicación web interactiva desarrollada en **Python (Flask)** + **Bootstrap 5** + **Chart.js** para analizar los efectos adversos (ESAVI) de la vacuna contra COVID-19 en estudiantes de Ingeniería en Sistemas Computacionales (ESCOM) y sus familiares ($n = 100$), contrastados con los datos poblacionales oficiales de México ($N = 32$ entidades federativas).

## Estructura del Proyecto
- `app.py`: Backend en Flask que carga los archivos Excel, calcula MTC, varianza muestral/poblacional, intervalos de confianza ($t$-Student) y distribuciones (Binomial, Poisson y Normal).
- `templates/index.html`: Interfaz web interactiva con gráficas dinámicas y simulador en vivo.
- `data/datosproba.xlsx`: Muestra de 100 encuestados (55 Estudiantes ISC y 45 Familiares).
- `data/Datos_Proyecto_COVID19_Mexico_ESCOM.xlsx`: Datos nacionales oficiales (SSA / DGE / CNE).

## Ejecución Local
```bash
pip install -r requirements.txt
python app.py
```
Abre `http://127.0.0.1:5000` en tu navegador.

## Despliegue en Render
1. Sube esta carpeta a un repositorio en GitHub.
2. En Render, crea un **New Web Service** conectado a tu repositorio.
3. Configura:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
