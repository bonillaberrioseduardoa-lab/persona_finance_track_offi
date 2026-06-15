# Personal Finance Tracker Pro

Sistema profesional de gastos personales en Streamlit + Google Sheets.

## Incluye

- Dashboard mensual
- Registro de ingresos y gastos diarios
- Gastos fijos
- Presupuesto mensual por categoría
- Metas de ahorro
- Gráficas automáticas
- Historial con filtros
- Descarga CSV
- Google Sheets como almacenamiento permanente

## Google Sheet requerido

Crea un Google Sheet llamado exactamente:

Personal Finance Tracker

La app puede crear pestañas automáticamente:

1. Transactions
2. Fixed Expenses
3. Categories
4. Budgets
5. Savings Goals

## Conectar Google Sheets

1. En Google Cloud, habilita Google Sheets API y Google Drive API.
2. Crea una Service Account.
3. Crea una key JSON.
4. Copia el `client_email`.
5. Comparte el Google Sheet con ese email como Editor.
6. Convierte el JSON a TOML usando `.streamlit/secrets.example.toml` como guía.

## Correr local

```bash
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

## Subir a GitHub

```bash
git init
git add .
git commit -m "Personal finance tracker pro"
git branch -M main
git remote add origin TU_URL_DE_GITHUB
git push -u origin main
```

## Deploy en Streamlit Cloud

1. Entra a share.streamlit.io.
2. New app.
3. Selecciona repo, branch main, archivo app.py.
4. Advanced settings > Secrets.
5. Pega el TOML de la service account.
6. Deploy.

IMPORTANTE: no subas JSON ni `.streamlit/secrets.toml` a GitHub.
