@echo off
setlocal
cd /d "%~dp0"
if not exist test-results mkdir test-results
if not defined TEST_PYTHON set "TEST_PYTHON=%~dp0backend\.venv\Scripts\python.exe"
if not exist "%TEST_PYTHON%" set "TEST_PYTHON=%USERPROFILE%\OneDrive\Belgeler\Bitirme\backend\.venv\Scripts\python.exe"
if not exist "%TEST_PYTHON%" (
  echo Set TEST_PYTHON to a Python executable with the backend test dependencies.
  exit /b 1
)
call :run > "%~dp0test-results\docker-check.log" 2>&1
set "CHECK_RESULT=%errorlevel%"
type "%~dp0test-results\docker-check.log"
exit /b %CHECK_RESULT%

:run
set "POSTGRES_PASSWORD=local-test-only"
set "API_PORT=18241"
set "FRONTEND_PORT=15241"
set "TEST_DATABASE_URL=postgresql://sales_forecasting_test:local-test-only@127.0.0.1:55432/sales_forecasting_test"
set "PLAYWRIGHT_BASE_URL=http://127.0.0.1:15241"
set "PLAYWRIGHT_CHANNEL=chrome"
set "PYTHONUTF8=1"
set "PYTHONUNBUFFERED=1"
docker compose -f compose.test.yaml up -d --wait --wait-timeout 60
if errorlevel 1 exit /b 1
pushd backend
"%TEST_PYTHON%" -m pytest -q --tb=short
set "BACKEND_RESULT=%errorlevel%"
popd
docker compose -p bitirme-sunum-check -f compose.yaml -f compose.check.yaml --profile web up -d --build --wait --wait-timeout 150
if errorlevel 1 exit /b 1
curl.exe -fsS http://127.0.0.1:15241/api/v1/health/ready
if errorlevel 1 exit /b 1
pushd frontend
call node_modules\.bin\playwright.cmd test --config=check.config.ts --reporter=line
set "WEB_RESULT=%errorlevel%"
popd
echo backend=%BACKEND_RESULT% browser=%WEB_RESULT%
if not "%BACKEND_RESULT%"=="0" exit /b %BACKEND_RESULT%
exit /b %WEB_RESULT%
