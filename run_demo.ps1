$venvPath = Join-Path $PSScriptRoot ".venv"
if (-not (Test-Path $venvPath)) {
    python -m venv $venvPath
}
$pythonPath = Join-Path $venvPath "Scripts\python.exe"
& $pythonPath -m pip install --upgrade pip
& $pythonPath -m pip install -r (Join-Path $PSScriptRoot "requirements-streamlit.txt")
& $pythonPath -m streamlit run (Join-Path $PSScriptRoot "streamlit_app.py")
